"""Launch isolated observer runs. Python 3.9+, standard library only."""
import argparse
import configparser
import gzip
import hashlib
import json
import os
from pathlib import Path
import secrets
import shutil
import subprocess
import time
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import NamedTuple

from observer_startup import SetupConfirmation
from observer_crashes import CrashCapture, collect_windows_dump, capture_hang, native_dump_writer
from observer_safety import BatchSafety

TESTING = Path(__file__).resolve().parent
ROOT = TESTING.parent
DEFAULT_EXE = Path("C:/Program Files (x86)/Steam/steamapps/common/Sid Meier's Civilization IV Beyond the Sword/Beyond the Sword/Civ4BeyondSword.exe")
SCENARIO = 'Start 1 XL - 3000BC.CivBeyondSwordWBSave'
SCENARIOS = {'3000bc': SCENARIO,
             '800bc': 'Start 2 XL - 800BC.CivBeyondSwordWBSave'}


class Checkpoint(NamedTuple):
    path: Path
    turn: int
    seed: int
    digest: str


def load_checkpoint(path, scenario):
    path = path.resolve()
    try:
        label, number = path.stem.rsplit('-', 1)
        turn = int(number)
    except ValueError:
        raise ValueError('--resume requires a named observer checkpoint') from None
    if (label not in ('initial', 'periodic', 'final', 'autosave') or turn < 0
            or path.suffix.lower() != '.civbeyondswordsave' or not path.is_file()):
        raise ValueError('--resume requires a named observer checkpoint')
    source = read_status(path.parent.parent / 'launch.json')
    if (not source or not source.get('autoplay') or not source.get('xl')
            or source.get('scenario') != scenario or not isinstance(source.get('seed'), int)):
        raise ValueError('--resume requires the original observer checkpoint and matching --start')
    return Checkpoint(path, turn, source['seed'], hashlib.sha256(path.read_bytes()).hexdigest())


def fingerprint(mod):
    dll = mod / 'Assets/CvGameCoreDLL.dll'
    if not dll.is_file() or b'AWAKENED_RFC_REPORTING=1' not in dll.read_bytes():
        raise ValueError('Observer runs require a development DLL built with ARFC_ENABLE_REPORTING=1: ' + str(mod))
    for name in ('GameObserver.py', 'ObserverStartup.py'):
        if not (mod / 'Assets/Python' / name).is_file():
            raise ValueError('Missing development reporting module: ' + name)
    digest = hashlib.sha256()
    manifest = {}
    files = [mod / 'Awakened RFC.ini']
    for folder in ('Assets', 'PublicMaps'):
        files += [p for p in (mod / folder).rglob('*') if p.is_file()
                  and '__pycache__' not in p.parts and not any(s.startswith('.') for s in p.relative_to(mod).parts)
                  # Machine-local backups (such as CvGameCoreDLL.dll.previous.local) are not runtime assets.
                  and p.suffix.lower() not in ('.pyc', '.pyo', '.log', '.tmp', '.bak', '.local')]
    if not (mod / 'Assets/CvGameCoreDLL.dll').is_file() or not (mod / 'PublicMaps' / SCENARIO).is_file():
        raise ValueError('Missing mod DLL or 3000 BC scenario in ' + str(mod))
    for path in sorted(files):
        relative = path.relative_to(mod).as_posix()
        file_hash = hashlib.sha256(path.read_bytes()).digest()
        manifest[relative] = file_hash
        digest.update(relative.encode('utf-8') + b'\0')
        digest.update(file_hash)
    return digest.hexdigest(), manifest


def read_status(path):
    try:
        return json.loads(path.read_text(encoding='ascii'))
    except (OSError, ValueError):
        return None


def compress_recording(run):
    """Compress outside Civ4, whose bundled Python has no gzip module."""
    source = run / 'turns.jsonl'
    if not source.is_file():
        return
    destination = run / 'turns.jsonl.gz'
    temporary = run / 'turns.jsonl.gz.tmp'
    try:
        with source.open('rb') as reader, gzip.open(temporary, 'wb', compresslevel=3) as writer:
            shutil.copyfileobj(reader, writer)
        temporary.replace(destination)
        source.unlink()
    finally:
        temporary.unlink(missing_ok=True)


def game_running():
    result = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Civ4BeyondSword.exe', '/FO', 'CSV', '/NH'],
                            capture_output=True, text=True, check=True,
                            creationflags=subprocess.CREATE_NO_WINDOW)
    return 'civ4beyondsword.exe' in result.stdout.lower()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode', choices=('balance', 'diagnostics', 'performance'))
    start = parser.add_mutually_exclusive_group()
    start.add_argument('--scenario', choices=tuple(SCENARIOS))
    start.add_argument('--start', type=int, choices=range(2),
                       help='0: XL 3000 BC, 1: XL 800 BC')
    parser.add_argument('--xl', action='store_true', help='Compatibility flag; all supported scenarios are XL')
    parser.add_argument('--games', '--runs', dest='games', type=int)
    parser.add_argument('--jobs', type=int, default=1, help='Concurrent games; setup is serialized (default: 1)')
    parser.add_argument('--turns', type=int)
    parser.add_argument('--seed', type=int, default=1, help='First seed; incremented for each game')
    parser.add_argument('--observe-only', action='store_true', help='Record a human-controlled game; do not enable AI control')
    parser.add_argument('--reveal-map', action='store_true', help='Show the fully revealed map and normal HUD from directly above, with twice the default view span and normal map detail')
    parser.add_argument('--capture-worker-paths', action='store_true',
                        help='Performance only: capture busy worker search graphs and compare both pathfinders; sampled turns include substantial extra overhead')
    parser.add_argument('--manual-start', action='store_true', help='Leave scenario setup to the user instead of confirming it automatically')
    parser.add_argument('--resume', type=Path, action='append',
                        help='Replay a named observer checkpoint with its saved RNG state. Repeat to batch checkpoints.')
    parser.add_argument('--naval-trace', action='store_true',
                        help='Record Rome and Carthage naval decisions, Roman production and battles')
    parser.add_argument('--exe', type=Path, default=DEFAULT_EXE)
    parser.add_argument('--output-dir', type=Path, default=TESTING / 'runs')
    parser.add_argument('--checkpoint-interval', type=int, help='Turns between saves; 0 disables saves')
    parser.add_argument('--autosave', type=int, default=0, metavar='X',
                        help='Save every X simulated turns, including performance mode (default: 0, disabled); files go in each run\'s saves folder')
    parser.add_argument('--record-interval', type=int, default=1, help='Turns between state snapshots (events are collected every turn)')
    parser.add_argument('--startup-timeout', type=int, default=300)
    parser.add_argument('--stall-timeout', type=int, default=90,
                        help='Seconds without recorded progress before capturing stacks and stopping (default: 60)')
    args = parser.parse_args()
    args.scenario = args.scenario or tuple(SCENARIOS)[args.start if args.start is not None else 0]
    if args.reveal_map and args.observe_only:
        parser.error('--reveal-map requires AI control; omit --observe-only')
    unattended = not args.observe_only and not args.manual_start
    scenario = SCENARIOS[args.scenario]
    if os.name != 'nt':
        parser.error('The launcher currently supports Windows only')
    config = configparser.ConfigParser()
    config.read(TESTING / 'observer.local.ini', encoding='utf-8')
    mode = args.mode or config.get('Observer', 'Mode', fallback='balance')
    checkpoints = []
    if args.resume:
        if not unattended or mode == 'performance':
            parser.error('--resume requires unattended balance or diagnostics mode')
        try:
            checkpoints = [load_checkpoint(path, args.scenario) for path in args.resume]
        except (OSError, ValueError) as error:
            parser.error(str(error))
        if args.games is not None and args.games != len(checkpoints):
            parser.error('--games must match the number of --resume checkpoints')
    if args.games is None:
        args.games = len(checkpoints) or 1
    seeds = [checkpoint.seed for checkpoint in checkpoints] if checkpoints else range(args.seed, args.seed + args.games)
    if args.naval_trace and (mode == 'performance' or not unattended):
        parser.error('--naval-trace requires unattended balance or diagnostics mode')
    if args.capture_worker_paths and mode != 'performance':
        parser.error('--capture-worker-paths requires --mode performance')
    if args.autosave < 0:
        parser.error('--autosave must be zero or positive')
    turns = args.turns if args.turns is not None else config.getint('Observer', 'Turns', fallback=500)
    interval = args.checkpoint_interval
    if interval is None:
        interval = config.getint('Observer', 'CheckpointInterval', fallback=25 if mode == 'diagnostics' else 100)
    if args.jobs < 1:
        parser.error('--jobs must be positive')
    if args.jobs > 1 and (mode == 'performance' or not unattended):
        parser.error('--jobs > 1 requires unattended balance or diagnostics mode')
    if mode == 'performance':
        interval = 0
        if args.observe_only:
            parser.error('Performance mode requires AI control')
    if mode not in ('balance', 'diagnostics', 'performance') or args.games < 1 or turns < 1 or interval < 0 or args.record_interval < 1:
        parser.error('Invalid mode, game count, turn count or checkpoint interval')
    if min(seeds) < 0 or max(seeds) >= 2**32 or min(args.startup_timeout, args.stall_timeout) < 1:
        parser.error('Seeds must fit unsigned 32-bit values; timeouts must be positive')
    if not args.exe.is_file():
        parser.error('Game executable not found: ' + str(args.exe))
    if not native_dump_writer().is_file():
        parser.error('Missing x86 dump writer. Build observer_dump_writer with the legacy Makefile before running tests.')
    if game_running():
        parser.error('Close Civ4 before starting a batch; existing games are never terminated')
    installed = args.exe.resolve().parent / 'Mods/Awakened RFC'
    using_xl = True
    if not (installed / 'PublicMaps' / scenario).is_file():
        parser.error('Scenario not found: ' + scenario)
    print('Scenario: ' + scenario, flush=True)
    output_root = args.output_dir.resolve()
    if output_root.is_relative_to(installed.resolve()) or output_root.is_relative_to((ROOT / 'Awakened RFC').resolve()):
        parser.error('--output-dir must be outside both mod folders')
    try:
        runtime_hash, installed_files = fingerprint(installed)
        workspace_hash, workspace_files = fingerprint(ROOT / 'Awakened RFC')
        if runtime_hash != workspace_hash:
            differences = []
            for relative in sorted(installed_files.keys() | workspace_files.keys()):
                if relative not in workspace_files:
                    differences.append('Only installed: ' + relative)
                elif relative not in installed_files:
                    differences.append('Missing from installed mod: ' + relative)
                elif installed_files[relative] != workspace_files[relative]:
                    differences.append('Changed: ' + relative)
            detail = '\n'.join(differences[:20])
            if len(differences) > 20:
                detail += '\n... and %d more differences' % (len(differences) - 20)
            parser.error('Installed mod differs from workspace. Sync runtime files before recording.\n' + detail)
    except (OSError, ValueError) as error:
        parser.error(str(error))
    version = subprocess.run(['git', 'describe', '--always', '--dirty', '--tags'], cwd=ROOT,
                             capture_output=True, text=True).stdout.strip() or 'unknown'
    control = 'human' if args.observe_only else 'ai'
    batch_name = '%s-%s-%s-%dgames-%dturns-seeds-%d-%d-%s-%s' % (
        mode, control, args.scenario + ('-xl' if using_xl else ''), args.games, turns, min(seeds), max(seeds),
        time.strftime('%Y%m%d-%H%M%S'), secrets.token_hex(3))
    batch = output_root / batch_name
    batch.mkdir(parents=True)
    # Keep the exact native image and matching symbols even after later rebuilds.
    evidence = batch / 'crash-build'
    evidence.mkdir()
    shutil.copy2(installed / 'Assets/CvGameCoreDLL.dll', evidence / 'CvGameCoreDLL.dll')
    native = ROOT / 'Awakened RFC/CvGameCoreDLL'
    symbol_dir = native / 'temp_files/reporting/Release'
    built = symbol_dir / 'CvGameCoreDLL.dll'
    if built.is_file() and hashlib.sha256(built.read_bytes()).digest() == installed_files['Assets/CvGameCoreDLL.dll']:
        for name in ('CvGameCoreDLL.pdb', 'CvGameCoreDLL.map'):
            if (symbol_dir / name).is_file():
                shutil.copy2(symbol_dir / name, evidence / name)
    if not (evidence / 'CvGameCoreDLL.pdb').is_file():
        print('Crash capture: matching DLL symbols are unavailable; rebuild the reporting DLL for source-level stacks.', flush=True)
    source_diff = subprocess.run(['git', 'diff', 'HEAD', '--', 'Awakened RFC/CvGameCoreDLL'],
                                 cwd=ROOT, capture_output=True, check=True).stdout
    (evidence / 'native-source.patch').write_bytes(source_diff)
    # Git's tracked diff omits newly introduced native sources.
    untracked = subprocess.run(['git', 'ls-files', '--others', '--exclude-standard', '-z', '--',
                                'Awakened RFC/CvGameCoreDLL'], cwd=ROOT, capture_output=True, check=True).stdout
    for relative in untracked.decode('utf-8').split('\0'):
        if not relative:
            continue
        source = (ROOT / relative).resolve()
        if source.is_relative_to(native.resolve()) and source.suffix.lower() in ('.cpp', '.h'):
            target = evidence / 'native-source-extra' / source.relative_to(native.resolve())
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, target)
    print('Batch: ' + str(batch), flush=True)
    results = []
    results_lock = threading.Lock()
    setup_lock = threading.Lock()
    stopping = threading.Event()
    safety = BatchSafety(batch)
    print('Emergency stop: Ctrl+Alt+Shift+F10 (works without game or console focus).', flush=True)

    def run_one(index, release_setup):
        checkpoint = checkpoints[index] if checkpoints else None
        seed = seeds[index]
        run = batch / ('game-%03d-%s-%s-%dturns-seed-%d' % (index+1, mode, control, turns, seed))
        run.mkdir()
        token = secrets.token_hex(24)
        activation = run / 'observer.ini'
        env = os.environ.copy()
        env.pop('AWAKENED_RFC_PERFORMANCE_OUTPUT', None)
        env.pop('AWAKENED_RFC_CAPTURE_WORKER_PATHS', None)
        env.pop('AWAKENED_RFC_NAVAL_TRACE', None)
        if args.naval_trace:
            env['AWAKENED_RFC_NAVAL_TRACE'] = '1'
        if mode == 'performance':
            env['AWAKENED_RFC_PERFORMANCE_OUTPUT'] = str(run / 'performance-native.csv')
            if args.capture_worker_paths:
                env['AWAKENED_RFC_CAPTURE_WORKER_PATHS'] = '1'
        env['AWAKENED_RFC_OBSERVER_CONFIG'] = str(activation)
        env['AWAKENED_RFC_OBSERVER_TOKEN'] = token
        settings = configparser.RawConfigParser()
        settings['Observer'] = {'Mode': mode, 'Autoplay': str(not args.observe_only),
                                'RevealMap': str(int(args.reveal_map)), 'Scenario': args.scenario,
                                'XL': str(using_xl),
                                'Turns': str(turns), 'Seed': str(seed), 'CheckpointInterval': str(interval),
                                'AutosaveInterval': str(args.autosave),
                                'RecordInterval': str(args.record_interval), 'Unattended': str(unattended),
                                'OutputDirectory': str(run), 'Token': token, 'ProcessId': '0',
                                'ModVersion': version, 'RuntimeFingerprint': runtime_hash, 'RunId': run.name}
        settings['Observer']['NavalTrace'] = str(args.naval_trace)
        if checkpoint:
            settings['Observer']['ResumeTurn'] = str(checkpoint.turn)
            settings['Observer']['ResumeSHA256'] = checkpoint.digest
        # Write once before launch, then bind to the exact child PID before
        # Civ4 imports Python. Token and environment exist only for this child.
        def write_activation():
            temporary = activation.with_suffix('.ini.tmp')
            with temporary.open('w', encoding='ascii') as handle:
                settings.write(handle)
            temporary.replace(activation)
        write_activation()
        load_path = checkpoint.path if checkpoint else installed / 'PublicMaps' / scenario
        command = ('"' + str(args.exe.resolve()) + '" mod="Mods\\Awakened RFC" /fxsload="'
                   + str(load_path) + '"')
        if args.jobs > 1:
            # Civ4 otherwise rejects additional instances before observer setup.
            # Apply to the first child too so the entire batch opts in.
            command += ' multiple'
        (run / 'launch.json').write_text(json.dumps({'seed': seed, 'mode': mode, 'turns': turns,
                                                   'scenario': args.scenario,
                                                   'xl': using_xl, 'scenario_file': scenario,
                                                   'autoplay': not args.observe_only, 'version': version,
                                                   'unattended': unattended, 'reveal_map': args.reveal_map,
                                                   'jobs': args.jobs,
                                                   'capture_worker_paths': args.capture_worker_paths,
                                                   'autosave_interval': args.autosave,
                                                   'crash_capture': mode != 'performance',
                                                   'record_interval': args.record_interval,
                                                   'runtime_fingerprint': runtime_hash, 'command': command,
                                                   'resume_sha256': checkpoint.digest if checkpoint else None, 'naval_trace': args.naval_trace}, indent=2))
        # Debug-event handling adds overhead; keep performance measurements untouched.
        capture = None
        process = subprocess.Popen(command, cwd=args.exe.parent, env=env)
        safety.assign(process)
        started = False
        last_progress = time.monotonic()
        heartbeat = None
        outcome = {'run': run.name, 'seed': seed, 'status': 'interrupted'}
        try:
            settings['Observer']['ProcessId'] = str(process.pid)
            write_activation()
            startup = SetupConfirmation(process.pid, run) if unattended and not checkpoint else None
            instruction = 'Scenario setup will be confirmed automatically.' if unattended else 'Confirm scenario setup if Civ4 displays it.'
            if checkpoint:
                instruction = 'Replaying checkpoint turn %d with its saved RNG state.' % checkpoint.turn
            print('Game %d/%d, seed %d. %s' % (index+1, args.games, seed, instruction), flush=True)
            while process.poll() is None:
                if capture:
                    capture.pump(timeout=20)
                if (batch / 'emergency-stop.json').exists():
                    stopping.set()
                if safety.helper.poll() is not None:
                    raise RuntimeError('Emergency stop helper exited; stopping the batch')
                if stopping.is_set():
                    outcome.update(status='cancelled')
                    break
                complete = read_status(run / 'complete.json')
                failed = read_status(run / 'failed.json')
                if complete is not None:
                    outcome.update(status='complete', **complete)
                    break
                if failed is not None:
                    outcome.update(status='failed', details=failed)
                    print('Observer failed during: ' + failed.get('phase', 'unknown'), flush=True)
                    print(failed.get('traceback', 'No traceback recorded.'), flush=True)
                    break
                if startup is not None and not started:
                    try:
                        startup.tick(read_status(run / 'setup-ready.json'))
                    except (OSError, RuntimeError) as error:
                        outcome.update(status='startup_failed', details=str(error))
                        print('Automatic setup failed: ' + str(error), flush=True)
                        break
                if not started and (run / 'started.json').is_file():
                    started = True
                    if mode != 'performance':
                        try:
                            candidate = CrashCapture(run)
                            candidate.attach(process.pid)
                            capture = candidate
                            capture_status = {'attached': True, 'pid': process.pid}
                        except OSError as error:
                            capture_status = {'attached': False, 'pid': process.pid, 'error': str(error)}
                            print('Crash capture unavailable; continuing test: ' + str(error), flush=True)
                        (run / 'crash-capture.json').write_text(json.dumps(capture_status, indent=2), encoding='utf-8')
                    release_setup()
                    last_progress = time.monotonic()
                current = read_status(run / 'heartbeat.json')
                if current != heartbeat:
                    heartbeat = current
                    last_progress = time.monotonic()
                timeout = args.stall_timeout if started else args.startup_timeout
                if time.monotonic() - last_progress > timeout:
                    outcome.update(status='stalled' if started else 'startup_timeout', last_heartbeat=heartbeat)
                    safety.arm_cleanup_timeout(process)
                    # A hung game raises no exception. Save two live thread-stack
                    # samples before termination so loops and waits can be located.
                    if started:
                        capture_hang(run, process.pid, 'hang-1')
                        sample_at = time.monotonic() + 2
                        while process.poll() is None and time.monotonic() < sample_at:
                            if capture:
                                capture.pump(timeout=20)
                            else:
                                time.sleep(0.05)
                        if process.poll() is None:
                            capture_hang(run, process.pid, 'hang-2')
                    break
                # Respond promptly between setup screens; retain the normal
                # polling interval once the simulation is running.
                # Pumping debug events also provides a bounded wait. Sleeping here
                # would suspend the game for each loader/debug-output event.
                if not capture:
                    time.sleep(0.05 if startup is not None and not started else 1)
            else:
                complete = read_status(run / 'complete.json')
                if complete is not None:
                    outcome.update(status='complete', **complete)
                else:
                    outcome.update(status='exited', exit_code=process.returncode)
                    print('%s: Civ4 exited before completion (code %s / 0x%08X).' %
                          (run.name, process.returncode, process.returncode & 0xffffffff), flush=True)
        finally:
            if mode == 'performance' and outcome['status'] != 'complete':
                stopping.set()
            # Only terminate the child created for this run, never other games.
            # Recorded turns/checkpoints have already been flushed to disk.
            if process.poll() is None:
                process.terminate()
                deadline = time.monotonic() + 30
                while process.poll() is None and time.monotonic() < deadline:
                    if capture:
                        capture.pump(timeout=20)
                    else:
                        time.sleep(0.05)
                if process.poll() is None:
                    raise RuntimeError('Launcher-owned Civ4 did not exit after termination: %d' % process.pid)
            safety.disarm_cleanup_timeout(process)
            if capture:
                (run / 'crash-capture.json').write_text(json.dumps({
                    'attached': True, 'pid': process.pid, 'debug_events': capture.event_counts,
                    'saw_process_event': 3 in capture.event_counts,
                    'saw_exit_event': capture.exited}, indent=2), encoding='utf-8')
            if outcome['status'] == 'exited' and outcome.get('exit_code', 0) != 0 and not any(run.glob('crash-*.dmp')):
                collect_windows_dump(run, process.pid, args.exe)
            outcome['crash_reports'] = [p.name for p in sorted(run.glob('crash-*.json'))
                                        if p.name != 'crash-capture.json']
            outcome['hang_reports'] = [p.name for p in sorted(run.glob('hang-*.json'))]
            activation.unlink(missing_ok=True)
            try:
                compress_recording(run)
            except OSError as error:
                # Preserve the plain recording and original run outcome.
                print('Could not compress recording; plain JSONL retained: ' + str(error), flush=True)
            with results_lock:
                results.append(outcome)
                results.sort(key=lambda item: item['seed'])
                (batch / 'batch.json').write_text(json.dumps(results, indent=2), encoding='utf-8')
            if mode == 'performance' and ((run / 'turns.jsonl.gz').exists() or (run / 'turns.jsonl').exists()):
                from analyze_performance import summarize
                try:
                    summarize(run)
                    print('Performance report: ' + str(run / 'performance-report.md'), flush=True)
                    if args.capture_worker_paths:
                        from analyze_worker_paths import summarize as summarize_worker_paths
                        print('Worker path report: ' + str(summarize_worker_paths(run)), flush=True)
                except (OSError, ValueError, KeyError) as error:
                    print('Could not summarize performance; raw timings retained: ' + str(error), flush=True)
        print(run.name + ': ' + outcome['status'], flush=True)
        if mode == 'performance' and outcome['status'] != 'complete':
            raise RuntimeError('Batch stopped; inspect ' + str(run))
        if args.capture_worker_paths and not (run / 'worker-path-summary.json').exists():
            raise RuntimeError('Game completed, but worker path capture/reporting failed. '
                               'Ordinary performance timings remain valid; inspect ' + str(run))

    def worker(index):
        # Hold foreground setup ownership until started.json confirms that
        # RFC initialization, initial recording and checkpoint have finished.
        held = False
        def release_setup():
            nonlocal held
            if held:
                held = False
                setup_lock.release()
        try:
            while not setup_lock.acquire(timeout=0.25):
                if stopping.is_set():
                    return
            held = True
            if stopping.is_set():
                return
            run_one(index, release_setup)
        except BaseException:
            stopping.set()
            raise
        finally:
            release_setup()

    print('Concurrency: %d; scenario setup runs one game at a time.' % min(args.jobs, args.games), flush=True)
    executor = ThreadPoolExecutor(max_workers=min(args.jobs, args.games))
    try:
        futures = [executor.submit(worker, index) for index in range(args.games)]
        for future in as_completed(futures):
            future.result()
    except BaseException:
        stopping.set()
        raise
    finally:
        # Stop children before waiting for possibly blocked worker cleanup.
        safety.close()
        executor.shutdown(wait=True, cancel_futures=True)
    analyzer = 'analyze_performance.py' if mode == 'performance' else 'analyze_observer.py'
    print('Finished. Analyse with: python testing/' + analyzer + ' "' + str(batch) + '"')
    incomplete = sum(item['status'] != 'complete' for item in results)
    if incomplete:
        raise RuntimeError('%d game(s) did not complete; outcomes and recordings retained in %s' % (incomplete, batch))


if __name__ == '__main__':
    try:
        main()
    except RuntimeError as error:
        raise SystemExit(str(error))
    except KeyboardInterrupt:
        raise SystemExit('Batch interrupted; launcher-owned games stopped.')

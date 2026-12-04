"""Run the matched AI-only tributary batch through AD 1000 and summarize it."""

from collections import Counter
import gzip
import json
from pathlib import Path
import subprocess
import sys
import tempfile


TESTING = Path(__file__).resolve().parent
STOP_YEAR = 1000
SEED = 71
GAMES = 6
# The XL calendar reaches AD 1000 on turn 516. The 800 BC start opens on turn 174.
STARTS = ((0, '3000 BC', 516), (1, '800 BC', 342))


def read_run(run):
    result = json.loads((run / 'complete.json').read_text(encoding='ascii'))
    launch = json.loads((run / 'launch.json').read_text(encoding='utf-8'))
    if result.get('errors') or result['turns'] != launch['turns']:
        return None
    path = run / 'turns.jsonl'
    stream = path.open(encoding='utf-8') if path.is_file() else gzip.open(
        run / 'turns.jsonl.gz', 'rt', encoding='utf-8')
    events = []
    with stream:
        for line in stream:
            record = json.loads(line)
            for event in record.get('events', ()):
                if event['event'] in ('tribute_signed', 'tribute_collected') and event['year'] <= STOP_YEAR:
                    events.append(event)
    return {'seed': launch['seed'], 'events': events}


def summarize(output, label):
    runs = []
    for path in sorted(output.glob('*/**/complete.json')):
        run = read_run(path.parent)
        if run is not None:
            runs.append(run)

    signed, games_with_treaty, collections = Counter(), Counter(), Counter()
    pairs = Counter()
    for run in runs:
        seen = set()
        for event in run['events']:
            if event['event'] == 'tribute_signed':
                route = 'peace deal' if event['was_at_war'] else 'voluntary diplomacy'
                signed[route] += 1
                pairs[event['player'], event['hegemon'], route] += 1
                seen.add(route)
            else:
                result = 'paid in full' if event['paid'] == event['due'] else 'shortfall'
                collections[result] += 1
        games_with_treaty.update(seen)

    lines = [f'{label} | {len(runs)}/{GAMES} complete games with no observer errors']
    for route in ('peace deal', 'voluntary diplomacy'):
        lines.append(f'{route}: {signed[route]} treaties in {games_with_treaty[route]}/{len(runs)} games')
    lines.append(f'Collections: {collections["paid in full"]} paid in full, {collections["shortfall"]} shortfalls')
    lines.append(f'Korea to China: {pairs[30, 2, "voluntary diplomacy"]} voluntary, {pairs[30, 2, "peace deal"]} peace deals')
    report = '\n'.join(lines) + '\n'
    print(report, flush=True)
    (output / 'tributary-summary.txt').write_text(report, encoding='utf-8')
    (output / 'tributary-events.json').write_text(json.dumps(runs, indent=2), encoding='utf-8')


def main():
    root = TESTING / 'runs'
    root.mkdir(exist_ok=True)
    batch = Path(tempfile.mkdtemp(prefix='tributaries-to-ad1000-', dir=root))
    print(f'Recordings and summaries: {batch}', flush=True)
    failed = False
    for start, label, turns in STARTS:
        output = batch / f'start-{start}'
        output.mkdir()
        result = subprocess.run([sys.executable, '-B', str(TESTING / 'run_observer.py'),
                                 '--mode', 'balance', '--start', str(start), '--games', str(GAMES),
                                 '--jobs', '2', '--seed', str(SEED), '--turns', str(turns),
                                 '--record-interval', '1', '--checkpoint-interval', '0',
                                 '--output-dir', str(output)], cwd=TESTING.parent, check=False)
        summarize(output, label)
        failed |= result.returncode != 0
    return int(failed)


if __name__ == '__main__':
    raise SystemExit(main())

"""Standalone, resumable passive-search experiments. No model or network calls."""

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import asdict
from functools import partial
import hashlib
from itertools import product
import json
import math
import os
from pathlib import Path
import random
import signal
import statistics
import subprocess
import sys
from threading import Event, Lock
from time import perf_counter
from types import SimpleNamespace
from unittest.mock import patch

from .pob_build import DEFAULT_CHECKOUT
from .pob_edit import DEFAULT_DB
from .pob_passive_optimizer import MAX_WORKERS, SEARCH_PRESETS, SearchTuning, optimize_passives
from .run_pob import PROJECT


SEARCH_KEYS = {"rounds", "beam_width"}
MAX_HITS = ("PhysicalMaximumHitTaken", "FireMaximumHitTaken", "ColdMaximumHitTaken",
            "LightningMaximumHitTaken", "ChaosMaximumHitTaken")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def write_json(path, value):
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf8")
    temporary.replace(path)


def positive_int(value, name):
    if type(value) is not int or value < 1:
        raise ValueError(f"{name} must be a positive integer")
    return value


def worker_count(value):
    if value == "auto":
        return value
    try:
        count = int(value)
    except ValueError:
        raise argparse.ArgumentTypeError(f"workers must be auto or 1..{MAX_WORKERS}")
    if not 1 <= count <= MAX_WORKERS:
        raise argparse.ArgumentTypeError(f"workers must be auto or 1..{MAX_WORKERS}")
    return count


def variant_options(options, search_defaults=None):
    tuning, search = {}, dict(search_defaults or {})
    for key, value in options.items():
        if key.startswith("tuning."):
            tuning[key[7:]] = value
        elif key.startswith("search.") and key[7:] in SEARCH_KEYS:
            search[key[7:]] = positive_int(value, key)
        else:
            raise ValueError(f"Unknown experiment parameter: {key}")
    return {"tuning": asdict(SearchTuning(**tuning)), "search": search}


def expand_variants(groups, search_defaults=None):
    variants = [{"id": "baseline", **variant_options({}, search_defaults)}]
    seen = set()
    seen.add(canonical({key: variants[0][key] for key in ("tuning", "search")}))
    names = {"baseline"}
    for group in groups:
        name = group["id"]
        if not name or name in names or any(c not in "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_" for c in name):
            raise ValueError(f"Invalid or duplicate experiment ID: {name}")
        names.add(name)
        fixed, grid = group.get("parameters", {}), group.get("grid", {})
        if set(fixed) & set(grid):
            raise ValueError(f"{name}: parameter appears in both parameters and grid")
        if any(not isinstance(values, list) or not values for values in grid.values()):
            raise ValueError(f"{name}: every grid dimension must be a nonempty list")
        keys = sorted(grid)
        for number, values in enumerate(product(*(grid[key] for key in keys)), 1):
            options = variant_options({**fixed, **dict(zip(keys, values))}, search_defaults)
            identity = canonical(options)
            if identity in seen:
                continue
            seen.add(identity)
            variants.append({"id": f"{name}-{number}" if grid else name, **options})
    if len({v["id"] for v in variants}) != len(variants):
        raise ValueError("Expanded experiment IDs collide; use different group names")
    return variants


def load_suite(path):
    suite = json.loads(path.read_text(encoding="utf-8-sig"))
    if suite.get("version") != 1 or not suite.get("builds"):
        raise ValueError("Suite must have version 1 and at least one build")
    seeds = suite.get("seeds", [0, 1, 2])
    if not seeds or any(type(seed) is not int or seed < 0 for seed in seeds) or len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be unique nonnegative integers")
    budgets = suite.get("budgets", [48])
    for budget in budgets:
        positive_int(budget, "budget")
    if not budgets or len(set(budgets)) != len(budgets):
        raise ValueError("budgets must be unique and nonempty")
    common = {"metric": "TotalEHP", "preset": "deep", **suite.get("optimizer", {})}
    allowed = {"metric", "order", "preset", "workers", "rounds", "beam_width"}
    if set(common) - allowed:
        raise ValueError(f"Unsupported shared optimizer arguments: {set(common) - allowed}")
    if common["preset"] not in {"quick", "standard", "deep"} or common.get("order", "highest") not in {"highest", "lowest"}:
        raise ValueError("Invalid optimizer preset or order")
    if common.get("workers", "auto") != "auto" and not 1 <= positive_int(common["workers"], "workers") <= 8:
        raise ValueError("workers must be auto or 1..8")
    for key in SEARCH_KEYS & common.keys():
        positive_int(common[key], key)
    builds, names = [], set()
    for build in suite["builds"]:
        name = build["id"]
        if not isinstance(name, str) or not name or name in names:
            raise ValueError(f"Invalid or duplicate build ID: {name}")
        names.add(name)
        source = (path.parent / build["file"]).resolve()
        rules = build.get("constraints", {})
        allowed_rules = {"minimum_metrics", "strict_minimum_metrics", "require_mana_for_skill",
                         "require_flask_sustain", "max_points", "quest_passive_points", "keep_nodes"}
        if set(rules) - allowed_rules:
            raise ValueError(f"{name}: unsupported constraints {set(rules) - allowed_rules}")
        retention = build.get("retain", {"dps": 0.9, "max_hit": 0.95, "mana_if_affordable": True})
        if set(retention) - {"dps", "max_hit", "mana_if_affordable"}:
            raise ValueError(f"{name}: unknown retention rule")
        for key in ("dps", "max_hit"):
            value = retention.get(key, 0)
            if type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError(f"{name}: retention ratios must be between 0 and 1")
        role = build.get("role", "calibration")
        if role not in {"calibration", "holdout"}:
            raise ValueError(f"{name}: role must be calibration or holdout")
        builds.append({"id": name, "source": str(source), "sha256": digest(source.read_bytes()),
                       "role": role, "scenario": build.get("scenario", {}), "constraints": rules, "retain": retention})
    _, rounds, width = SEARCH_PRESETS[common["preset"]]
    search_defaults = {"rounds": common.get("rounds", rounds), "beam_width": common.get("beam_width", width)}
    return {"version": 1, "builds": builds, "variants": expand_variants(suite.get("experiments", []), search_defaults),
            "seeds": seeds, "budgets": budgets, "optimizer": common,
            "schedule_seed": suite.get("schedule_seed", 0)}


def provenance(checkout, db):
    files = sorted((PROJECT / "tools").glob("*.py")) + sorted((PROJECT / "tools").glob("*.lua"))
    code = {str(p.relative_to(PROJECT)): digest(p.read_bytes()) for p in files}
    git = ["git", "-c", f"safe.directory={checkout.as_posix()}", "-C", str(checkout)]
    revision = subprocess.check_output([*git, "rev-parse", "HEAD"], text=True).strip()
    diff = subprocess.check_output([*git, "diff", "--no-ext-diff", "HEAD"])
    return {"code": code, "engine_revision": revision, "engine_diff_sha256": digest(diff),
            "db_sha256": digest(db.read_bytes()), "python": sys.version, "platform": sys.platform,
            "pob": str(checkout), "db": str(db)}


def make_jobs(suite):
    jobs = []
    for build, budget, seed, variant in product(suite["builds"], suite["budgets"], suite["seeds"], suite["variants"]):
        job = {"build": build, "budget": budget, "seed": seed, "variant": variant, "optimizer": suite["optimizer"]}
        job["id"] = digest(canonical(job).encode())[:20]
        jobs.append(job)
    random.Random(suite["schedule_seed"]).shuffle(jobs)
    return jobs


def retention_constraints(build, metrics):
    rules, retain = build["constraints"], build["retain"]
    floors = {}
    if retain.get("max_hit", 0):
        floors.update({k: metrics[k] * retain["max_hit"] for k in MAX_HITS
                       if metrics.get(k) is not None and math.isfinite(metrics[k])})
    if retain.get("dps", 0):
        dps = next((k for k in ("FullDPS", "MinionTotalDPS", "CombinedDPS", "TotalDPS")
                    if metrics.get(k) is not None and math.isfinite(metrics[k]) and metrics[k] > 0), None)
        if dps is None:
            raise ValueError("Requested DPS retention but baseline has no positive DPS metric; set retain.dps=0 explicitly")
        floors[dps] = metrics[dps] * retain["dps"]
    for key, value in rules.get("minimum_metrics", {}).items():
        floors[key] = max(value, floors.get(key, value))
    mana = False
    if retain.get("mana_if_affordable", False):
        available, cost = metrics.get("ManaUnreserved"), metrics.get("ManaCost")
        mana = (available is not None and cost is not None and math.isfinite(available)
                and math.isfinite(cost) and available >= cost)
    return {**rules, "minimum_metrics": floors,
            "require_mana_for_skill": rules.get("require_mana_for_skill", mana)}


def run_worker(job_path, result_path):
    from .pob_mcp import BuildTools
    job = json.loads(job_path.read_text(encoding="utf8"))
    build = job["build"]
    start = perf_counter()
    result = {"job_id": job["id"], "build": build["id"], "role": build["role"],
              "variant": job["variant"]["id"], "seed": job["seed"], "budget": job["budget"]}
    tools = None
    try:
        if provenance(Path(job["pob"]), Path(job["db"])) != job["provenance"]:
            raise ValueError("Code, engine or database changed after the run was planned")
        if digest(Path(build["source"]).read_bytes()) != build["sha256"]:
            raise ValueError("Input build changed after the run was planned")
        tools = BuildTools(SimpleNamespace(pob=Path(job["pob"]), db=Path(job["db"]), prices=None,
            import_dir=job_path.parent, export_dir=result_path.parent, desktop=None))
        h = tools.call("import_build", {"build": Path(build["source"]).read_text(encoding="utf-8-sig").strip()})["handle"]
        metrics = tools.call("evaluate_build", {"handle": h, "scenario": build["scenario"]})["metrics"]
        constraints = retention_constraints(build, metrics)
        args = {**job["optimizer"], **job["variant"]["search"], **constraints, "handle": h,
                "seed": job["seed"], "max_evaluations": job["budget"], "scenario": build["scenario"]}
        optimize_start = perf_counter()
        # Scoped to this isolated worker. Public MCP behavior and defaults stay unchanged.
        with patch("tools.pob_mcp.optimize_passives", partial(optimize_passives,
                tuning=SearchTuning(**job["variant"]["tuning"]))):
            report = tools.call("optimize_passives", args)
        result.update(outcome="ok", optimization_seconds=perf_counter() - optimize_start,
                      constraints=constraints, baseline_metrics=metrics, report=report)
        if report.get("candidate_handle"):
            exported = tools.call("export_build", {"handle": report["candidate_handle"], "format": "xml"})["build"]
            winner = result_path.with_suffix(".xml")
            winner.write_text(exported, encoding="utf8")
            result["winner"] = winner.name
    except Exception as error:
        result.update(outcome="error", error={"type": type(error).__name__, "code": getattr(error, "code", None),
                                              "message": str(error)})
    finally:
        if tools is not None:
            tools.close()
    result["seconds"] = perf_counter() - start
    write_json(result_path, result)


def terminate_tree(process):
    if os.name == "nt":
        subprocess.run(["taskkill", "/PID", str(process.pid), "/T", "/F"], capture_output=True)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
    process.wait()


def execute_job(job, output, run, args, active, active_lock, stopping):
    result_path = output / "results" / f"{job['id']}.json"
    job_path = output / "jobs" / f"{job['id']}.json"
    write_json(job_path, {**job, "pob": str(args.pob.resolve()), "db": str(args.db.resolve()),
                          "provenance": run["provenance"]})
    print(f"Starting {job['build']['id']} / {job['variant']['id']} / seed {job['seed']} / budget {job['budget']}", flush=True)
    command = [sys.executable, "-m", "tools.pob_calibrate", "--out", str(output),
               "--worker", str(job_path), "--result", str(result_path)]
    options = {"creationflags": subprocess.CREATE_NO_WINDOW} if os.name == "nt" else {"start_new_session": True}
    start = perf_counter()
    failure = None
    try:
        with result_path.with_suffix(".log").open("w", encoding="utf8") as log:
            # Register under the same lock used for shutdown so Ctrl+C cannot
            # miss a process launched concurrently with the interrupt.
            with active_lock:
                if stopping.is_set():
                    return None
                process = subprocess.Popen(command, cwd=PROJECT, stdout=log, stderr=subprocess.STDOUT, **options)
                active[job["id"]] = process
            try:
                process.wait(timeout=args.timeout)
                if process.returncode or not result_path.exists():
                    failure = f"Worker exited {process.returncode}; see {result_path.with_suffix('.log').name}"
            except subprocess.TimeoutExpired:
                terminate_tree(process)
                failure = f"Timed out after {args.timeout}s"
            finally:
                with active_lock:
                    active.pop(job["id"], None)
    except OSError as error:
        failure = str(error)
    if stopping.is_set():
        return None
    if failure:
        write_json(result_path, {"job_id": job["id"], "build": job["build"]["id"], "role": job["build"]["role"],
            "variant": job["variant"]["id"], "seed": job["seed"], "budget": job["budget"],
            "outcome": "error", "error": {"message": failure}, "seconds": perf_counter() - start})
    return json.loads(result_path.read_text(encoding="utf8"))


def summarize(output, run):
    rows = [json.loads(p.read_text(encoding="utf8")) for p in sorted((output / "results").glob("*.json"))]
    write_json(output / "results.json", rows)
    lines = ["# Passive optimizer calibration", "", f"Completed: {len(rows)} / {len(run['jobs'])} runs.", "",
             f"Concurrency: {run.get('jobs_in_parallel', 1)} tests; workers per test: {run['suite']['optimizer'].get('workers', 'auto')}.", "",
             "eHP/objective summaries use feasible results only. Failed and infeasible runs remain visible.",
             "Paired changes compare the same build, budget and seed with baseline; missing pairs are omitted and counted.",
             "No experiment is automatically promoted. Holdout builds are reported separately.", ""]
    baseline = {(r["build"], r["budget"], r["seed"]): r for r in rows if r["variant"] == "baseline"}
    groups = sorted({(j["build"]["role"], j["build"]["id"], j["budget"], j["variant"]["id"]) for j in run["jobs"]})
    lines += ["| Role | Build | Budget | Variant | Done | Errors | Infeasible | Objective min / median / max | Median seconds | Paired median change | Pairs |",
              "| --- | --- | ---: | --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |"]
    summary = []
    for role, build, budget, variant in groups:
        selected = [r for r in rows if (r["role"], r["build"], r["budget"], r["variant"]) == (role, build, budget, variant)]
        good = [r for r in selected if r["outcome"] == "ok" and r["report"]["best"]["feasible"]]
        values = [r["report"]["best"]["value"] for r in good]
        pairs = []
        for row in good:
            base = baseline.get((build, budget, row["seed"]))
            if base and base["outcome"] == "ok" and base["report"]["best"]["feasible"]:
                value = base["report"]["best"]["value"]
                if value:
                    sign = -1 if run["suite"]["optimizer"].get("order") == "lowest" else 1
                    pairs.append(sign * (row["report"]["best"]["value"] - value) / abs(value) * 100)
        errors = sum(r["outcome"] != "ok" for r in selected)
        infeasible = len(selected) - errors - len(good)
        med_time = statistics.median([r["seconds"] for r in selected]) if selected else None
        stats = f"{min(values):,.1f} / {statistics.median(values):,.1f} / {max(values):,.1f}" if values else "—"
        change = f"{statistics.median(pairs):+.2f}%" if pairs else "—"
        label = build.replace("|", "\\|").replace("\n", " ")
        lines.append(f"| {role} | {label} | {budget} | {variant} | {len(selected)} | {errors} | {infeasible} | {stats} | {f'{med_time:.1f}' if med_time is not None else '—'} | {change} | {len(pairs)} |")
        summary.append(dict(role=role, build=build, budget=budget, variant=variant, completed=len(selected),
            errors=errors, infeasible=infeasible, minimum=min(values) if values else None,
            median=statistics.median(values) if values else None, maximum=max(values) if values else None,
            median_seconds=med_time, paired_median_percent=statistics.median(pairs) if pairs else None, pairs=len(pairs)))
    (output / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf8")
    write_json(output / "summary.json", summary)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--suite", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--pob", type=Path, default=DEFAULT_CHECKOUT)
    parser.add_argument("--db", type=Path, default=DEFAULT_DB)
    parser.add_argument("--timeout", type=float, default=900, help="Seconds per isolated run, including import/export")
    parser.add_argument("--jobs", type=int, default=1, help="Number of optimizer tests running concurrently")
    parser.add_argument("--workers", type=worker_count, help="Workers per test: auto or 1..8; overrides suite optimizer.workers")
    parser.add_argument("--seed-count", type=int, help="Use seeds 0 through N-1 instead of the suite's seed list")
    parser.add_argument("--budget", type=int, help="Full-candidate evaluation budget for every test; overrides suite budgets")
    parser.add_argument("--limit", type=int, help="Run at most this many pending jobs, then exit; useful for a smoke check")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--summary-only", action="store_true")
    parser.add_argument("--retry-failures", action="store_true")
    parser.add_argument("--worker", type=Path, help=argparse.SUPPRESS)
    parser.add_argument("--result", type=Path, help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if args.worker:
        run_worker(args.worker, args.result)
        return 0
    output = args.out.resolve()
    if args.summary_only:
        summarize(output, json.loads((output / "run.json").read_text(encoding="utf8")))
        return 0
    if not args.suite:
        parser.error("--suite is required")
    if not math.isfinite(args.timeout) or args.timeout <= 0:
        parser.error("--timeout must be finite and positive")
    positive_int(args.jobs, "jobs")
    if args.limit is not None:
        positive_int(args.limit, "limit")
    suite = load_suite(args.suite.resolve())
    if args.workers is not None:
        suite["optimizer"]["workers"] = args.workers
    if args.seed_count is not None:
        if args.seed_count < 1:
            parser.error("--seed-count must be positive")
        suite["seeds"] = list(range(args.seed_count))
    if args.budget is not None:
        if args.budget < 1:
            parser.error("--budget must be positive")
        suite["budgets"] = [args.budget]
    jobs = make_jobs(suite)
    print(f"{len(suite['builds'])} builds × {len(suite['variants'])} variants × {len(suite['seeds'])} seeds × {len(suite['budgets'])} budgets = {len(jobs)} runs", flush=True)
    if args.dry_run:
        for variant in suite["variants"]:
            print(canonical(variant))
        return 0
    output.mkdir(parents=True, exist_ok=True)
    lock = output / ".running"
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError(f"Run directory is locked: {lock}. If its process has exited, remove this empty directory.")
    try:
        metadata = {"suite": suite, "provenance": provenance(args.pob.resolve(), args.db.resolve()), "timeout": args.timeout,
                    "jobs_in_parallel": args.jobs}
        identity = digest(canonical(metadata).encode())
        run_path = output / "run.json"
        if run_path.exists():
            run = json.loads(run_path.read_text(encoding="utf8"))
            if run["identity"] != identity:
                raise ValueError("Suite, inputs, code, engine, database, timeout or concurrency changed. Use a new --out directory.")
        else:
            (output / "inputs").mkdir()
            (output / "results").mkdir()
            (output / "jobs").mkdir()
            for i, build in enumerate(suite["builds"]):
                snapshot = output / "inputs" / f"{i:04}.txt"
                snapshot.write_bytes(Path(build["source"]).read_bytes())
                for job in jobs:
                    if job["build"]["id"] == build["id"]:
                        job["build"] = {**build, "source": str(snapshot)}
            run = {"identity": identity, **metadata, "jobs": jobs}
            write_json(run_path, run)
        pending = []
        for job in run["jobs"]:
            result_path = output / "results" / f"{job['id']}.json"
            if result_path.exists():
                previous = json.loads(result_path.read_text(encoding="utf8"))
                if not args.retry_failures or previous["outcome"] == "ok":
                    continue
            pending.append(job)
        if args.limit is not None:
            pending = pending[:args.limit]
        print(f"Running up to {args.jobs} tests concurrently; {len(pending)} pending in this invocation", flush=True)
        active, active_lock, stopping = {}, Lock(), Event()
        executor = ThreadPoolExecutor(max_workers=args.jobs)
        iterator = iter(pending)
        futures = {}
        batch_start, completed_count, interrupted = perf_counter(), 0, False
        try:
            for _ in range(min(args.jobs, len(pending))):
                job = next(iterator)
                futures[executor.submit(execute_job, job, output, run, args, active, active_lock, stopping)] = job
            while futures:
                completed, _ = wait(futures, return_when=FIRST_COMPLETED)
                for future in completed:
                    job = futures.pop(future)
                    row = future.result()
                    if row is not None:
                        completed_count += 1
                        print(f"  {job['build']['id']} / {job['variant']['id']} / seed {job['seed']}: {row['outcome']} in {row['seconds']:.1f}s", flush=True)
                        summarize(output, run)
                    following = next(iterator, None)
                    if following is not None:
                        futures[executor.submit(execute_job, following, output, run, args, active, active_lock, stopping)] = following
        except KeyboardInterrupt:
            interrupted = True
            print("Interrupted; completed runs are saved. Repeat the command to resume.", flush=True)
        finally:
            with active_lock:
                stopping.set()
                processes = list(active.values())
            for process in processes:
                terminate_tree(process)
            executor.shutdown(wait=True, cancel_futures=True)
        if pending:
            elapsed = perf_counter() - batch_start
            throughput_path = output / "throughput.json"
            history = json.loads(throughput_path.read_text(encoding="utf8")) if throughput_path.exists() else []
            history.append({"jobs_in_parallel": args.jobs, "workers_per_test": suite["optimizer"].get("workers", "auto"),
                            "completed": completed_count, "wall_seconds": elapsed, "interrupted": interrupted,
                            "tests_per_hour": completed_count * 3600 / elapsed if elapsed else 0})
            write_json(throughput_path, history)
            print(f"Completed {completed_count} tests in {elapsed:.1f}s wall time", flush=True)
        summarize(output, run)
        print(f"Results: {output / 'summary.md'}", flush=True)
    finally:
        lock.rmdir()
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (ValueError, OSError) as error:
        print(f"Calibration error: {error}", file=sys.stderr)
        raise SystemExit(2)

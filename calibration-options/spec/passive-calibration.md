# Offline passive optimizer calibration

Run experiments without an agent session, model calls, network access or token usage. The runner loads any number of local PoB XML/share-code files and runs each experiment with the same builds, seeds, budgets, equipment and constraints. It uses the existing PoB engine and catalog. It never changes production defaults or promotes a winner automatically.

From the repository root:

```powershell
python -m tools.pob_calibrate --suite generated/passive-calibration/suite.json --out generated/passive-calibration/results --dry-run
python -m tools.pob_calibrate --suite generated/passive-calibration/suite.json --out generated/passive-calibration/results-2x4 --jobs 2 --workers 4
python -m tools.pob_calibrate --suite generated/passive-calibration/suite.json --out generated/passive-calibration/results-10x1 --jobs 10 --workers 1
```

The prepared local suite contains the four previously compared builds. `fixtures/passive-calibration.example.json` is a portable template: copy it, replace the build entries, and adjust the experiments. Build file paths are relative to the suite JSON. Each build needs a unique `id` and a local `file`. Files may contain native PoB XML or a raw share code; download URL imports first. Any number of builds may be listed. Optional `role` is `calibration` or `holdout`; summaries keep their results separate. Mark new, unseen builds as holdouts to check settings chosen on calibration builds.

`retain` defaults to 90% of baseline selected-skill DPS, 95% of each finite damage-type maximum hit, and enough mana for one use when the baseline can afford it. DPS selection follows FullDPS, MinionTotalDPS, CombinedDPS, TotalDPS. A requested DPS floor with no positive baseline DPS fails explicitly. Set `retain: {}` to disable automatic floors. Add explicit `constraints.minimum_metrics`, `strict_minimum_metrics`, `require_mana_for_skill`, `require_flask_sustain`, `max_points`, `quest_passive_points` or `keep_nodes` where needed. Explicit minimums cannot weaken automatic floors. Saved scenario settings remain unless overridden by a build's `scenario`. These checks do not establish sustained mana or flask uptime unless separately required and modeled.

Each experiment has an `id`, optional fixed `parameters`, and optional `grid`. The grid expands to a Cartesian product, combined with the fixed parameters. Baseline is always included. Identical parameter configurations are deduplicated. Global `seeds` and `budgets` also form a Cartesian product. Default seeds are 0, 1 and 2; the default budget is 48 full candidate evaluations. Override the suite with `--seed-count N` to use seeds 0 through N-1, and `--budget 48` to use that full-candidate evaluation budget for every test. Both values must be positive. Omitted flags retain the suite values. These overrides are saved in the run plan and checked on resume; use a new output directory when changing them. All preview, import, verification and export time is included in total runtime. Optimization time is also recorded separately. Jobs use deterministically shuffled order. `--jobs N` runs up to N isolated optimizer tests concurrently (default 1). `--workers N` sets workers per test (1?8 or `auto`), overriding `optimizer.workers` in the suite. These are independent: `--jobs 2 --workers 4` uses up to eight evaluation workers; `--jobs 10 --workers 1` uses up to ten. Each test still imports and verifies its own build. CPU, memory bandwidth, engine setup and memory capacity can limit scaling, so doubling concurrent tests does not guarantee double throughput. Compare the same suite in separate output directories. Avoid other heavy workloads during timing comparisons.

Available experiment parameters:

| Parameter | Production default | Purpose |
| --- | ---: | --- |
| `tuning.local_radius` | 5 | Length of locally enumerated addition paths, 1–10 |
| `tuning.local_probability` | 0.7 | Local versus global target sampling |
| `tuning.weighted_local_probability` | 0.7 | Objective text hint versus uniform local sampling |
| `tuning.mastery_probability` | 0.45 | Chance of proposing an additional nearby mastery |
| `tuning.extra_refunds` | 2 | Maximum randomly sampled refunds beyond those needed for the cap, 0–10 |
| `tuning.refund_heuristic_weight` | 1 | Weight of textual refund preferences |
| `tuning.refund_preview_weight` | 10 | Weight of PoB single-node preview penalties |
| `tuning.refund_noise` | 5 | Random refund-order variation |
| `tuning.unique_parents` | false | Deduplicate parent trees before splitting a batch |
| `search.rounds` | Deep preset: 4 | Refinement rounds within the same evaluation budget |
| `search.beam_width` | Deep preset: 6 | Maximum retained parent trees |

The controls are internal Python calibration settings, not additional MCP search strategies. Default settings preserve the existing optimizer. To test a new algorithmic improvement, implement it behind a default-off `SearchTuning` field, add it to the suite, and use a fresh result directory. Existing knobs cannot emulate algorithm changes such as full-exchange previews.

`--dry-run` prints the expanded plan without starting PoB or writing results. `--limit 1` runs one pending job for a smoke check. The default per-job timeout is 900 seconds; change it with `--timeout`. Errors and timeouts are recorded and the remaining jobs continue. Ctrl+C terminates all active workers and their child processes; completed jobs remain saved. Restart the same command to resume. Completed failures are retained unless `--retry-failures` is supplied. Retry results replace the failed result; the worker log is overwritten. A forcibly killed runner can leave an empty `.running` lock directory; remove it only after its process has exited.

The output directory contains input snapshots, `run.json` with the expanded jobs and code/engine/database fingerprints, individual result JSON and logs, exported winning XML, combined `results.json`, and `summary.json` / `summary.md`. `throughput.json` records each invocation's batch wall time, completed-test count and tests/hour; use this to compare parallel profiles, since per-test elapsed times can increase while total throughput improves. Interrupted invocations include partial work and are marked accordingly. The summary is refreshed after every job. Inspect it while the runner works; no chat polling is needed. `--summary-only --out <directory>` regenerates it without running PoB.

Summary rows show completed/error/infeasible counts, feasible objective minimum/median/maximum, total median seconds, and median percentage change against matched baseline seeds. Missing or infeasible pairs are excluded from the percentage and the pair count is shown. Check the error and infeasible counts before comparing medians; selective failures can bias results. Prefer consistent gains across builds and seeds, acceptable weak seeds, and runtime improvements. A small handpicked suite does not establish general superiority. The existing Elementalist source is one point over its progression cap, so its imported objective is not a feasible incumbent.

Resuming refuses changes to the suite, source builds, tool code, Python/platform, engine revision/tracked diff, database, timeout or concurrent-test count. Use a new `--out` directory for changed experiments. Workers check the same fingerprints before each job. Provenance does not fingerprint untracked files inside the PoB checkout; keep that checkout controlled. No long calibration run is started by installing or importing this tool.

The local `generated/passive-calibration/run.cmd` launcher defaults to two tests with four workers each, and writes to `results-parallel`. Additional flags override these defaults, for example `run.cmd --jobs 10 --workers 1 --out generated/passive-calibration/results-10x1`. The three completed results from the earlier sequential run remain in `generated/passive-calibration/results`; the updated runner uses a fresh directory because its code fingerprint changed.

For example, `run.cmd --jobs 10 --workers 1 --seed-count 5 --budget 48 --out generated/passive-calibration/results-5seeds-budget48` runs five seeds with a budget of 48 full candidate evaluations for every build and configuration. Add `--dry-run` to inspect the expanded plan without starting PoB.

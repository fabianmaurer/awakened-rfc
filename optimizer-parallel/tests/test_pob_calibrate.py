import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools.pob_calibrate import expand_variants, load_suite, make_jobs, retention_constraints, summarize, main, write_json
from tools.pob_passive_optimizer import SearchTuning, unique_parents
from types import SimpleNamespace
from threading import Barrier, Event


class CalibrationTest(unittest.TestCase):
    def test_grid_includes_baseline_and_deduplicates_equivalent_settings(self):
        variants = expand_variants([
            {"id": "grid", "grid": {"tuning.refund_noise": [0.5, 5], "tuning.unique_parents": [False, True]}},
            {"id": "same", "parameters": {"search.rounds": 4, "search.beam_width": 6}},
        ], {"rounds": 4, "beam_width": 6})
        self.assertEqual(len(variants), 4)
        self.assertEqual(variants[0]["id"], "baseline")
        with self.assertRaises(ValueError):
            expand_variants([{"id": "bad", "parameters": {"tuning.local_probability": 2}}])
        with self.assertRaises(ValueError):
            expand_variants([{"id": "bad", "parameters": {"search.max_evaluations": 100}}])

    def test_suite_supports_any_build_count_and_reproducible_jobs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "build.txt").write_text("sample")
            suite = {"version": 1, "seeds": [0, 1], "budgets": [4, 8],
                     "builds": [{"id": f"build-{i}", "file": "build.txt"} for i in range(7)]}
            write_json(root / "suite.json", suite)
            loaded = load_suite(root / "suite.json")
            jobs = make_jobs(loaded)
            self.assertEqual(len(jobs), 28)
            self.assertEqual(jobs, make_jobs(loaded))
            self.assertEqual(len({j["id"] for j in jobs}), len(jobs))

    def test_retention_merges_floors_and_rejects_missing_dps(self):
        build = {"constraints": {"minimum_metrics": {"FullDPS": 95}},
                 "retain": {"dps": .9, "max_hit": .95, "mana_if_affordable": True}}
        constraints = retention_constraints(build, {"FullDPS": 100, "PhysicalMaximumHitTaken": 200,
                                                    "ManaUnreserved": 30, "ManaCost": 22})
        self.assertEqual(constraints["minimum_metrics"], {"FullDPS": 95, "PhysicalMaximumHitTaken": 190})
        self.assertTrue(constraints["require_mana_for_skill"])
        with self.assertRaises(ValueError):
            retention_constraints(build, {})

    def test_parent_identity_keeps_different_masteries_and_jewels(self):
        def entry(effect, jewels=()):
            return (None, frozenset({1, 2}), jewels,
                    SimpleNamespace(summary={"tree_sets": [{"masteries": [{"node_id": 2, "effect_id": effect}]}]}))
        first = entry(101)
        self.assertEqual(len(unique_parents([first, first, entry(102), entry(101, ((4, 7),))], 0)), 3)
        self.assertEqual(SearchTuning().refund_noise, 5)
        for args in ({"extra_refunds": -1}, {"refund_noise": float("nan")}, {"unique_parents": 1}):
            with self.assertRaises(ValueError):
                SearchTuning(**args)

    def test_summary_shows_errors_infeasible_and_missing_pairs(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "results").mkdir()
            rows = [
                dict(build="b", role="holdout", variant="baseline", budget=48, seed=0, outcome="ok",
                     seconds=10, report={"best": {"feasible": True, "value": 100}}),
                dict(build="b", role="holdout", variant="x", budget=48, seed=0, outcome="ok",
                     seconds=12, report={"best": {"feasible": True, "value": 110}}),
                dict(build="b", role="holdout", variant="x", budget=48, seed=1, outcome="error", seconds=900),
                dict(build="b", role="holdout", variant="x", budget=48, seed=2, outcome="ok",
                     seconds=12, report={"best": {"feasible": False, "value": 200}}),
            ]
            for i, row in enumerate(rows):
                write_json(root / "results" / f"{i}.json", row)
            run = {"suite": {"optimizer": {}}, "jobs": [
                {"build": {"id": "b", "role": "holdout"}, "budget": 48, "variant": {"id": v}}
                for v in ("baseline", "x")]}
            summarize(root, run)
            result = json.loads((root / "summary.json").read_text())[1]
            self.assertEqual((result["errors"], result["infeasible"], result["pairs"]), (1, 1, 1))
            self.assertAlmostEqual(result["paired_median_percent"], 10)
            self.assertEqual(result["median"], 110)

    def test_resume_skips_completed_jobs_and_refuses_changed_code(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "build.txt").write_text("sample")
            write_json(root / "suite.json", {"version": 1, "seeds": [0], "budgets": [4],
                "builds": [{"id": "b", "file": "build.txt", "retain": {}}]})
            args = ["--suite", str(root / "suite.json"), "--out", str(root / "out")]
            class Worker:
                returncode = 0
                def __init__(self, command, **kwargs):
                    path = Path(command[command.index("--result") + 1])
                    write_json(path, dict(build="b", role="calibration", variant="baseline", budget=4,
                        seed=0, outcome="error", seconds=1))
                def wait(self, **kwargs):
                    return 0
            with patch("tools.pob_calibrate.provenance", return_value={"code": "first"}), \
                 patch("tools.pob_calibrate.subprocess.Popen", side_effect=Worker) as worker:
                main(args)
                main(args)
                self.assertEqual(worker.call_count, 1)
                main([*args, "--retry-failures"])
                self.assertEqual(worker.call_count, 2)
            with patch("tools.pob_calibrate.provenance", return_value={"code": "changed"}):
                with self.assertRaises(ValueError):
                    main(args)
            self.assertFalse((root / "out" / ".running").exists())

    def test_timeouts_are_recorded_and_remaining_jobs_continue(self):
        import subprocess
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "build.txt").write_text("sample")
            write_json(root / "suite.json", {"version": 1, "seeds": [0, 1], "budgets": [4],
                "builds": [{"id": "b", "file": "build.txt", "retain": {}}]})
            class Worker:
                def wait(self, **kwargs):
                    raise subprocess.TimeoutExpired("fake-worker", 1)
            with patch("tools.pob_calibrate.provenance", return_value={}), \
                 patch("tools.pob_calibrate.subprocess.Popen", return_value=Worker()), \
                 patch("tools.pob_calibrate.terminate_tree") as terminate:
                main(["--suite", str(root / "suite.json"), "--out", str(root / "out")])
            self.assertEqual(terminate.call_count, 2)
            rows = json.loads((root / "out" / "results.json").read_text())
            self.assertEqual(len(rows), 2)
            self.assertTrue(all(r["outcome"] == "error" and "Timed out" in r["error"]["message"] for r in rows))

    def test_two_jobs_overlap_and_worker_override_is_saved(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "build.txt").write_text("sample")
            write_json(root / "suite.json", {"version": 1, "seeds": [0, 1], "budgets": [4],
                "optimizer": {"workers": 4}, "builds": [{"id": "b", "file": "build.txt", "retain": {}}]})
            overlap = Barrier(2)
            class Worker:
                returncode = 0
                def __init__(self, command, **kwargs):
                    self.path = Path(command[command.index("--result") + 1])
                    job = json.loads(Path(command[command.index("--worker") + 1]).read_text())
                    self.seed = job["seed"]
                    self.workers = job["optimizer"]["workers"]
                def wait(self, **kwargs):
                    overlap.wait(timeout=5)
                    if self.workers != 1:
                        raise AssertionError("Worker override was not passed to child job")
                    write_json(self.path, dict(build="b", role="calibration", variant="baseline", budget=4,
                        seed=self.seed, outcome="error", seconds=1))
                    return 0
            with patch("tools.pob_calibrate.provenance", return_value={}), \
                 patch("tools.pob_calibrate.subprocess.Popen", side_effect=Worker) as workers:
                main(["--suite", str(root / "suite.json"), "--out", str(root / "out"), "--jobs", "2", "--workers", "1"])
            self.assertEqual(workers.call_count, 2)
            run = json.loads((root / "out" / "run.json").read_text())
            self.assertEqual(run["jobs_in_parallel"], 2)
            self.assertEqual(run["suite"]["optimizer"]["workers"], 1)
            self.assertEqual(len(json.loads((root / "out" / "results.json").read_text())), 2)

    def test_interrupt_terminates_every_active_job_and_leaves_them_pending(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "build.txt").write_text("sample")
            write_json(root / "suite.json", {"version": 1, "seeds": [0, 1], "budgets": [4],
                "builds": [{"id": "b", "file": "build.txt", "retain": {}}]})
            started, release = Barrier(3), Event()
            class Worker:
                returncode = -1
                def __init__(self, *args, **kwargs):
                    pass
                def wait(self, **kwargs):
                    started.wait(timeout=5)
                    if not release.wait(timeout=5):
                        raise AssertionError("Worker was not stopped")
            def interrupt(*args, **kwargs):
                started.wait(timeout=5)
                raise KeyboardInterrupt
            with patch("tools.pob_calibrate.provenance", return_value={}), \
                 patch("tools.pob_calibrate.subprocess.Popen", side_effect=Worker), \
                 patch("tools.pob_calibrate.wait", side_effect=interrupt), \
                 patch("tools.pob_calibrate.terminate_tree", side_effect=lambda process: release.set()) as terminate:
                main(["--suite", str(root / "suite.json"), "--out", str(root / "out"), "--jobs", "2"])
            self.assertEqual(terminate.call_count, 2)
            self.assertEqual(json.loads((root / "out" / "results.json").read_text()), [])
            self.assertFalse((root / "out" / ".running").exists())


if __name__ == "__main__":
    unittest.main()

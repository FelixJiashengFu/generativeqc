"""Check the guide against the published timings and numerical qualifications."""

import csv
import unittest
from collections import defaultdict
from pathlib import Path
from statistics import median
from unittest.mock import patch

from learning.benchmarks import _cases, load_benchmarks

RESULTS = Path(__file__).resolve().parents[1] / "benchmarks" / "results"


class BenchmarkTests(unittest.TestCase):
    def test_published_figures(self) -> None:
        data = load_benchmarks()
        self.assertEqual(set(data), {"rtx5090", "h100"})
        for gpu, cold, warm in (("rtx5090", 2.16, 2.62), ("h100", 3.16, 2.93)):
            cohort = data[gpu]
            self.assertEqual(len(cohort["cases"]), 64)
            self.assertEqual((cohort["passed"], cohort["total"]), (348, 384))
            self.assertAlmostEqual(cohort["cold"], cold, places=2)
            self.assertAlmostEqual(cohort["warm"], warm, places=2)

    def test_all_centers_from_process_times(self) -> None:
        data = load_benchmarks()
        for gpu, date in (("rtx5090", "20261115"), ("h100", "20261120")):
            times = defaultdict(list)
            file = RESULTS / f"paper-hfdft-cold3-{date}" / gpu / "timings.csv"
            with file.open(encoding="utf-8", newline="") as stream:
                for row in csv.DictReader(stream):
                    key = (row["method"], row["mode"], int(row["atoms"]), row["arm"])
                    times[key, "cold"].append(float(row["cold_seconds"]))
                    warm = median(float(row[f"warm{i}_seconds"]) for i in range(3))
                    times[key, "warm"].append(warm)
            for case in data[gpu]["cases"]:
                for i, arm in enumerate(("standard", "gpu4pyscf")):
                    key = (case["method"], case["mode"], case["atoms"], arm)
                    for phase in ("cold", "warm"):
                        samples = times.pop((key, phase))
                        self.assertEqual(len(samples), 3)
                        self.assertEqual(case[phase][i], median(samples))
            self.assertFalse(times)

    def test_reject_corrupt_matrices(self) -> None:
        table = RESULTS / "paper-hfdft-cold3-20261115" / "rtx5090" / "summary.csv"
        rows = table.read_bytes().splitlines(keepends=True)
        invalid = rows[1].split(b",")
        invalid[5] = b"nan"
        bad_median = [rows[0], b",".join(invalid), *rows[2:]]
        for broken in (rows[:-1], rows + [rows[1]], bad_median):
            with self.assertRaises(ValueError):
                _cases(b"".join(broken))

    def test_changed_input_is_rejected(self) -> None:
        original = Path.read_bytes
        for name in ("summary.csv", "evidence.json"):

            def alter(path: Path, target: str = name) -> bytes:
                return original(path) + (b" " if path.name == target else b"")

            with (
                patch.object(Path, "read_bytes", alter),
                self.assertRaisesRegex(ValueError, "checksum"),
            ):
                load_benchmarks()

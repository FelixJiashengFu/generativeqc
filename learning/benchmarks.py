"""Read the two published HF/DFT tables used in the GenerativeQC guide.

No CUDA or native build is needed. For full raw sample and force-vector
verification run benchmarks.paper_hfdft_replay on both cohort directories.
"""

import csv
import hashlib
import json
import math
import re
from itertools import product
from pathlib import Path
from statistics import median

_RESULTS = Path(__file__).resolve().parents[1] / "benchmarks" / "results"
_DATES = {"rtx5090": "20261115", "h100": "20261120"}
_METHODS = ("hf", "pbe", "pbe0", "b3lyp", "r2scan", "r2scan-3c", "m06-2x", "wb97m-v")
_ARMS = ("standard", "gpu4pyscf")
_PHASES = ("cold", "warm")


def _cases(raw: bytes) -> list[dict]:
    """Pair times by experiment identity, independently of CSV row order."""
    times = {}
    for row in csv.DictReader(raw.decode("utf-8").splitlines()):
        key = (row["method"], row["mode"], int(row["atoms"]), row["phase"], row["arm"])
        low, center, high = (
            float(row[f"{s}_seconds"]) for s in ("min", "median", "max")
        )
        if key in times or not 0 < low <= center <= high < math.inf:
            raise ValueError(f"Duplicate or invalid benchmark measurement {key}")
        times[key] = center

    cases = []
    for method, mode, atoms in product(_METHODS, ("direct", "df"), (3, 12, 48, 96)):
        case = {"method": method, "mode": mode, "atoms": atoms}
        for phase in _PHASES:
            keys = [(method, mode, atoms, phase, arm) for arm in _ARMS]
            if any(k not in times for k in keys):
                raise ValueError(f"Incomplete benchmark pair for {keys}")
            case[phase] = [times.pop(k) for k in keys]
        cases.append(case)
    if times:
        raise ValueError("Unexpected experiment outside the published matrix")
    return cases


def _cohort(folder: Path) -> dict:
    publication = json.loads((folder / "publication.json").read_bytes())
    files = {entry["path"]: entry for entry in publication["files"]}

    def checked(name: str) -> bytes:
        raw = (folder / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != files[name]["sha256"]:
            raise ValueError(f"Publication checksum mismatch for {folder / name}")
        return raw

    evidence = json.loads(checked("evidence.json"))
    settings = evidence["settings"]
    if (
        evidence["revision"] != publication["source"]["revision"]
        or folder.name not in evidence["device"]["name"].lower().replace(" ", "")
        or settings["independent_cold_processes"] != 3
        or settings["warm_calls_per_process"] != 3
        or settings["accuracy_filtering"]
        or settings["timing_filtering"]
    ):
        raise ValueError(f"Unexpected source, device or protocol in {folder}")

    cases = _cases(checked("summary.csv"))
    # These archives encode process qualifications in prose, including "retain348".
    gate = evidence["stages"]["numerical"]
    counts = re.search(r"(\d+) qualified and\s*(\d+) legacy failed", gate["reason"])
    if not counts or gate["status"] != "fail":
        raise ValueError(f"Unrecognized numerical outcome in {folder}")
    passed, failed = map(int, counts.groups())
    total = len(cases) * len(_ARMS) * settings["independent_cold_processes"]
    if passed + failed != total or not failed:
        raise ValueError(f"Inconsistent qualification counts in {folder}")

    result = {"cases": cases, "passed": passed, "total": total}
    for phase in _PHASES:
        result[phase] = median(c[phase][1] / c[phase][0] for c in cases)
    return result


def load_benchmarks() -> dict:
    """Return per-GPU median speedups, process counts and [GQC, GPU4PySCF] seconds."""
    return {
        gpu: _cohort(_RESULTS / f"paper-hfdft-cold3-{date}" / gpu)
        for gpu, date in _DATES.items()
    }

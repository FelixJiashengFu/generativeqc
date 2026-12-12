"""Read the two published HF/DFT tables used in the GenerativeQC guide.

No CUDA or native build is needed. For full raw sample and force-vector
verification run benchmarks.paper_hfdft_replay on both cohort directories.
"""

import csv
import hashlib
import json
import math
import re
import sys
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


def _replay(
    files: dict[str, bytes], cases: list[dict], source: str, device: str
) -> tuple[int, dict]:
    """Requalify each original process, including the three independent warm calls."""
    # Make the same in-tree Python bindings and benchmark modules available as
    # the project's offline replay tool. Neither step executes a native job.
    root = _RESULTS.parent.parent
    sys.path[:0] = [str(root), str(root / "python")]
    try:
        from benchmarks.paper_hfdft_replay import (
            authenticate,
            populations,
            read_xz,
            summary_csv,
            timing_csv,
        )
        from benchmarks.readme_defaults import COMMON_GATES
        from benchmarks.readme_defaults_qualification import qualify
    finally:
        del sys.path[:2]
    raw = (_RESULTS / "readme-refresh-20261026/oracles.json.xz").read_bytes()
    if (
        hashlib.sha256(raw).hexdigest()
        != "d61a3e8ba0a8f8a8c08ee4c4b30c8e3e397e67863b8d75e7ba974e90cf0f85a4"
    ):
        raise ValueError("Independent reference data differ from the recorded oracle")
    refs = read_xz(raw)
    archive = read_xz(files["samples.json.xz"])
    provenance = read_xz(files["provenance.json.xz"])
    records = archive["records"]
    if (
        archive["device"] != device
        or provenance["source_revision"] != source
        or any(r["source_revision"] != source for r in records)
    ):
        raise ValueError("Wrong GPU source or measurement cohort")
    expected = set(
        product(_ARMS, _METHODS, ("direct", "df"), (3, 12, 48, 96), range(3))
    )
    authenticate(records, archive["commands"], expected)
    if (
        timing_csv(records) != files["timings.csv"]
        or summary_csv(populations(records)) != files["summary.csv"]
    ):
        raise ValueError("Archived timing data do not reproduce the tables")
    by_case = {(c["method"], c["mode"], c["atoms"]): c for c in cases}
    passed = 0
    for repeat in range(3):
        checks = qualify(
            [r for r in records if r["process_repeat"] == repeat],
            refs,
            reference_reuse=provenance["reference_reuse"],
        )
        for check in checks:
            if check["status"] not in ("qualified", "failed"):
                raise ValueError("Unverified process in archived data")
            passed += check["status"] == "qualified"
            case = by_case[check["method"], check["mode"], check["atoms"]]
            arm = check["arm"]
            result = case.setdefault("checks", {}).setdefault(
                arm, {"passed": 0, "peaks": {}}
            )
            result["passed"] += check["status"] == "qualified"
            for phase in _PHASES:
                for call, metrics in enumerate(check[phase]["errors"]):
                    for key in COMMON_GATES:
                        value = metrics[key]
                        if not math.isfinite(value) or value < 0:
                            raise ValueError("Nonfinite or negative numerical error")
                        if (
                            key not in result["peaks"]
                            or result["peaks"][key]["error"] < value
                        ):
                            result["peaks"][key] = {
                                "error": value,
                                "phase": phase,
                                "process": repeat + 1,
                                "call": call + 1,
                            }
    for case in cases:
        case["passed"] = sum(case["checks"][arm]["passed"] for arm in _ARMS)
        case["qualified"] = case["passed"] == 6
    return passed, COMMON_GATES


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

    measurements = {
        name: checked(name)
        for name in (
            "summary.csv",
            "timings.csv",
            "samples.json.xz",
            "provenance.json.xz",
        )
    }
    cases = _cases(measurements["summary.csv"])
    n_passed, gates = _replay(measurements, cases, evidence["revision"], folder.name)
    # These archives encode process qualifications in prose, including "retain348".
    gate = evidence["stages"]["numerical"]
    counts = re.search(r"(\d+) qualified and\s*(\d+) legacy failed", gate["reason"])
    if not counts or gate["status"] != "fail":
        raise ValueError(f"Unrecognized numerical outcome in {folder}")
    passed, failed = map(int, counts.groups())
    total = len(cases) * len(_ARMS) * settings["independent_cold_processes"]
    if passed + failed != total or not failed or n_passed != passed:
        raise ValueError(f"Inconsistent qualification counts in {folder}")

    result = {
        "cases": cases,
        "passed": passed,
        "total": total,
        "gates": gates,
        "revision": evidence["revision"],
    }
    for phase in _PHASES:
        result[phase] = median(c[phase][1] / c[phase][0] for c in cases)
    return result


def load_benchmarks() -> dict:
    """Return per-GPU median speedups, process counts and [GQC, GPU4PySCF] seconds."""
    return {
        gpu: _cohort(_RESULTS / f"paper-hfdft-cold3-{date}" / gpu)
        for gpu, date in _DATES.items()
    }


def export_cases(cohorts: dict, path: Path) -> None:
    """Keep all pairs and their maximum errors, including failed qualifications."""
    rows = []
    for gpu, cohort in cohorts.items():
        for c in cohort["cases"]:
            out = {
                "gpu": gpu,
                "revision": cohort["revision"],
                "method": c["method"],
                "mode": c["mode"],
                "atoms": c["atoms"],
                "passed_of_6": c["passed"],
            }
            for phase in _PHASES:
                native, ref = c[phase]
                out.update(
                    {
                        phase + "_gqc_s": native,
                        phase + "_gpu4pyscf_s": ref,
                        phase + "_speedup": ref / native,
                    }
                )
            for metric, limit in cohort["gates"].items():
                out[metric + "_limit"] = limit
                for arm in _ARMS:
                    peak = c["checks"][arm]["peaks"][metric]
                    out[arm + "_" + metric] = peak["error"]
                    out[arm + "_" + metric + "_where"] = (
                        f"p{peak['process']}-{peak['phase']}-{peak['call']}"
                    )
            rows.append(out)
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)

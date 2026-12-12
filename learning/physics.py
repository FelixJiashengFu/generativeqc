"""Build the comparison and isotope tables from the standalone Rust solver."""

import csv
import io
import math
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# NIST isotopic compositions (neutral atoms) and 2022 CODATA, see chapter 10.
MASS_U = {"H": 1.00782503223, "D": 2.01410177812}
ELECTRON_MASS_U = 5.485799090441e-4
HARTREE_TO_CM = 219474.63136314
NAMES = ("RHF", "MP2", "FCI")
HEADER = "r_bohr,rhf_eh,mp2_eh,fci_eh,rhf_force_au,mp2_force_au,fci_force_au,u2_eh,coupling_eh,gap_eh,fci_occupation_u"


def rust(*args: str) -> str:
    return subprocess.check_output(
        [
            "cargo",
            "run",
            "--locked",
            "--quiet",
            "--manifest-path",
            "gqc-rs/Cargo.toml",
            "--",
            *args,
        ],
        text=True,
        encoding="utf-8",
        cwd=ROOT,
    )


def isotope_values(k: float, isotope: str) -> dict:
    """Mass in u, wavenumber in cm^-1, harmonic ground energy in Hartree."""
    if isotope not in ("HH", "HD", "DD") or not (math.isfinite(k) and k > 0):
        raise ValueError("Expected a positive curvature and HH, HD or DD")
    m1, m2 = (MASS_U[symbol] for symbol in isotope)
    mu = m1 * m2 / (m1 + m2)
    quantum = math.sqrt(k * ELECTRON_MASS_U / mu)
    return {
        "isotope": isotope,
        "reduced_mass_u": mu,
        "wavenumber_cm1": quantum * HARTREE_TO_CM,
        "zpe_eh": quantum / 2,
    }


def read_curve(text: str) -> list[list[float]]:
    rows = csv.reader(io.StringIO(text))
    if next(rows, None) != HEADER.split(","):
        raise ValueError("Unexpected H2 comparison header")
    curve = []
    for i, row in zip(range(60, 801), rows, strict=True):
        data = list(map(float, row))
        if len(data) != 11 or data[0] != i / 100 or not all(map(math.isfinite, data)):
            raise ValueError(f"Bad comparison sample {i}")
        _, rhf, mp2, fci, _, _, _, uu, k, gap, n = data
        if not (
            0 < n < 1
            and k > 0
            and gap > 0
            and rhf > fci
            and abs(rhf - k * k / (2 * gap) - mp2) < 1e-11
            and abs((rhf - fci) * (uu - fci) - k * k) < 1e-11
            and abs(1 - (uu - rhf) / math.hypot(uu - rhf, 2 * k) - n) < 1e-11
        ):
            raise ValueError(f"Inconsistent Hamiltonian at {data[0]} bohr")
        curve.append(data)
    return curve


def build_physics(out: Path, original: list[list[float]]) -> dict:
    text = rust("compare")
    curve = read_curve(text)
    for (r, e, f), v in zip(original, curve[:341], strict=True):
        if r != v[0] or abs(e - v[1]) > 1e-11 or abs(f - v[4]) > 1e-10:
            raise ValueError("Inconsistent RHF scans")
    (out / "correlation.csv").write_text(text, encoding="utf-8")
    text = rust("minima")
    (out / "wells.csv").write_text(text, encoding="utf-8")
    wells = []
    frequencies = []
    for i, (name, row) in enumerate(
        zip(NAMES, csv.DictReader(io.StringIO(text)), strict=True)
    ):
        if name != row.pop("method"):
            raise ValueError("Unexpected well label")
        values = {key: float(value) for key, value in row.items()}
        r, e, k = values["r_bohr"], values["energy_eh"], values["curvature_au"]
        if not (
            1 < r < 2
            and 0 < k < 1
            and math.isfinite(values["two_atoms_eh"])
            and e <= min(v[1 + i] for v in curve if 1 <= v[0] <= 2)
        ):
            raise ValueError("Invalid potential well")
        isotopes = [isotope_values(k, iso) for iso in ("HH", "HD", "DD")]
        wells.append({"method": name, **values, "isotopes": isotopes})
        frequencies.extend({"method": name, **values, **item} for item in isotopes)
    with (out / "vibrations.csv").open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(frequencies[0]))
        writer.writeheader()
        writer.writerows(frequencies)
    return {"rows": curve, "wells": wells, "masses": MASS_U}

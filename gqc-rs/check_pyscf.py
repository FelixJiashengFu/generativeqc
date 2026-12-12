"""Validate the full CSV scan against independent PySCF energies and gradients."""

import csv
import json
import math
import sys
from pathlib import Path
from typing import TextIO

from pyscf import gto, scf

ENERGY_TOL = 2e-10  # Hartree
FORCE_TOL = 2e-9  # Hartree/Bohr
HEADER = ["r_bohr", "energy_hartree", "force_hartree_per_bohr"]


def hydrogen_basis() -> dict[str, list[list[int | list[float]]]]:
    """Use the repository's full precision, not PySCF's rounded built-in table."""
    path = Path(__file__).resolve().parents[1] / "data" / "basis_pack.json"
    bases = json.loads(path.read_text(encoding="utf-8"))["bases"]
    shell = bases["sto-3g"]["elements"]["1"][0]
    pairs = zip(shell["exponents"], shell["coefficients"], strict=True)
    primitives = [[float(a), float(c)] for a, c in pairs]
    return {"H": [[0, *primitives]]}


def check_scan(stream: TextIO) -> None:
    rows = csv.reader(stream)
    if next(rows, None) != HEADER:
        raise ValueError("expected a gqc-h2 scan CSV on standard input")
    basis = hydrogen_basis()
    max_energy, max_force = 0.0, 0.0
    for i, row in zip(range(60, 401), rows, strict=True):
        r, energy, force = map(float, row)
        if r != i / 100 or not all(map(math.isfinite, (energy, force))):
            raise ValueError(f"expected finite results at R = {i / 100}, got {row}")
        mol = gto.M(
            atom=[("H", (0, 0, -r / 2)), ("H", (0, 0, r / 2))],
            unit="Bohr",
            basis=basis,
            verbose=0,
        )
        rhf = scf.RHF(mol).run(conv_tol=1e-13)
        if not rhf.converged:
            raise RuntimeError(f"reference SCF failed at R = {r}")
        de = abs(energy - rhf.e_tot)
        df = abs(force + rhf.nuc_grad_method().kernel()[1, 2])
        if not (de <= ENERGY_TOL and df <= FORCE_TOL):
            raise ValueError(f"R = {r}, |ΔE| = {de}, |ΔF| = {df}")
        max_energy, max_force = max(max_energy, de), max(max_force, df)
    print(
        f"341 points, max |ΔE| = {max_energy:.3e} Eh, max |ΔF| = {max_force:.3e} Eh/Bohr"
    )


if __name__ == "__main__":
    check_scan(sys.stdin)

"""Validate the comparison and harmonic wells with PySCF. All units are atomic."""

import csv
import math
import sys
from pathlib import Path
from typing import TextIO

from check_pyscf import ENERGY_TOL, FORCE_TOL, hydrogen_basis
from pyscf import gto, mcscf, mp, scf

HEADER = "r_bohr,rhf_eh,mp2_eh,fci_eh,rhf_force_au,mp2_force_au,fci_force_au,u2_eh,coupling_eh,gap_eh,fci_occupation_u"
BASIS = hydrogen_basis()


def reference(r: float) -> tuple[list[float], list[float], float, float]:
    molecule = gto.M(
        atom=[("H", (0, 0, -r / 2)), ("H", (0, 0, r / 2))],
        unit="Bohr",
        basis=BASIS,
        verbose=0,
    )
    mf = scf.RHF(molecule).run(conv_tol=1e-13)
    if not mf.converged:
        raise ValueError(f"SCF did not converge at {r}")
    # The active space spans both electrons and every orbital in this basis.
    # No two-state symmetry reduction is made in this independent reference.
    full = mcscf.CASCI(mf, 2, 2).run()
    if not full.converged:
        raise ValueError(f"FCI did not converge at {r}")
    states = [mf, mp.MP2(mf).run(), full]
    energies = [float(method.e_tot) for method in states]
    forces = [-float(method.nuc_grad_method().kernel()[1, 2]) for method in states]
    # Transform the spin-summed density back to the original RHF MO basis.
    projected = mf.get_ovlp() @ mf.mo_coeff[:, 1]
    occupation = float(projected @ full.make_rdm1() @ projected)
    return energies, forces, float(mf.mo_energy[1] - mf.mo_energy[0]), occupation


def check(stream: TextIO) -> None:
    rows = csv.reader(stream)
    if next(rows, None) != HEADER.split(","):
        raise ValueError("Expected comparison CSV")
    maxima = [0.0] * 4
    for index, row in zip(range(60, 801), rows, strict=True):
        v = list(map(float, row))
        if len(v) != 11 or v[0] != index / 100 or not all(map(math.isfinite, v)):
            raise ValueError(f"Invalid row at {index / 100}")
        e, f, gap, nu = reference(v[0])
        errors = [
            max(abs(a - b) for a, b in zip(e, v[1:4], strict=True)),
            max(abs(a - b) for a, b in zip(f, v[4:7], strict=True)),
            abs(gap - v[9]),
            abs(nu - v[10]),
        ]
        for j, (err, tol) in enumerate(
            zip(errors, [ENERGY_TOL, FORCE_TOL, 2e-9, 2e-9], strict=True)
        ):
            if not err <= tol:
                raise ValueError(
                    f"Mismatch at {v[0]} bohr for metric {j}, {err} > {tol}"
                )
            maxima[j] = max(maxima[j], err)
        # Off-diagonal and diagonal reconstruction checks also cover the table
        # entries displayed in the live 2x2 diagonalization.
        if v[8] <= 0 or abs((v[1] - v[3]) * (v[7] - v[3]) - v[8] ** 2) > 1e-10:
            raise ValueError(f"Invalid Hamiltonian at {v[0]}")
    print("741 geometries × RHF/MP2/FCI, max abs errors (E,F,gap,n_u)", maxima)


def check_minima(path: Path) -> None:
    atom = gto.M(atom="H 0 0 0", spin=1, basis=BASIS, verbose=0)
    separated = 2 * scf.RHF(atom).kernel()
    with path.open(encoding="utf-8") as stream:
        rows = csv.DictReader(stream)
        for i, (name, record) in enumerate(
            zip(("RHF", "MP2", "FCI"), rows, strict=True)
        ):
            r = float(record["r_bohr"])
            e, f, _, _ = reference(r)
            step = 1e-4
            k = (reference(r - step)[1][i] - reference(r + step)[1][i]) / (2 * step)
            if not (
                record["method"] == name
                and 1 < r < 2
                and abs(e[i] - float(record["energy_eh"])) < ENERGY_TOL
                and abs(f[i]) < FORCE_TOL
                and abs(k - float(record["curvature_au"])) < 1e-7
                and k > 0
                and abs(separated - float(record["two_atoms_eh"])) < ENERGY_TOL
            ):
                raise ValueError(f"Wrong {name} minimum or curvature")
            print(
                f"{name} at {r:.9f} bohr, analytic |F|={abs(f[i]):.2e}, gradient slope gives k={k:.9f}"
            )


if __name__ == "__main__":
    check_minima(Path(sys.argv[1]))
    check(sys.stdin)

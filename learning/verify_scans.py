"""Independently check a default nine-point browser export and XYZ trajectory."""

import csv
import io
import json
import math
from pathlib import Path

import numpy as np
from pyscf import gto, mp, scf

ROOT = Path(__file__).resolve().parent.parent


def _basis() -> dict:
    elements = json.loads((ROOT / "data/basis_pack.json").read_bytes())["bases"][
        "sto-3g"
    ]["elements"]
    basis = {}
    for name, number in (("H", 1), ("N", 7), ("O", 8)):
        shells = []
        for shell in elements[str(number)]:
            primitives = [
                [float(a), float(d)]
                for a, d in zip(shell["exponents"], shell["coefficients"], strict=True)
            ]
            shells.append([shell["angular_momentum"], *primitives])
        basis[name] = shells
    return basis


def _coordinate(path: str, xyz: np.ndarray) -> float:
    displacements = xyz[1:] - xyz[0]
    lengths = np.linalg.norm(displacements, axis=1)
    if path == "hydrogen":
        return float(lengths[0] * 1.8897261259077822)
    if path == "water":
        np.testing.assert_allclose(lengths, 0.9572, rtol=0, atol=1e-12)
        return math.degrees(
            math.acos(float(displacements[0] @ displacements[1]) / math.prod(lengths))
        )
    np.testing.assert_allclose(lengths, 1.012, rtol=0, atol=1e-12)
    np.testing.assert_allclose(xyz[1:, 1], 0, rtol=0, atol=1e-12)
    np.testing.assert_allclose(xyz[1:].mean(axis=0), 0, rtol=0, atol=1e-12)
    edges = np.linalg.norm(xyz[1:] - np.roll(xyz[1:], 1, axis=0), axis=1)
    np.testing.assert_allclose(edges, edges[0], rtol=0, atol=1e-12)
    return float(xyz[0, 1])


def verify_export(path: str, csv_text: str, xyz: str) -> dict:
    """Check the default paths without importing the browser geometry functions."""
    expected, lo, hi, unit = {
        "water": ("OHH", 75, 135, "°"),
        "umbrella": ("NHHH", -0.6, 0.6, "Å"),
        "hydrogen": ("HH", 1, 1.8, "bohr"),
    }[path]
    rows = list(csv.DictReader(io.StringIO(csv_text)))
    if len(rows) != 18:
        raise ValueError("Expected two method rows per geometry")
    lines = xyz.splitlines()
    stride = len(expected) + 2
    if len(lines) != 9 * stride:
        raise ValueError("Incomplete XYZ trajectory")
    basis = _basis()
    data = {k: [] for k in ("rhf", "mp2")}
    deviations = {"rhf": 0.0, "mp2": 0.0}
    for i, coordinate in enumerate(np.linspace(lo, hi, 9)):
        frame = lines[i * stride : (i + 1) * stride]
        atoms = [line.split() for line in frame[2:]]
        if int(frame[0]) != len(expected) or "".join(a[0] for a in atoms) != expected:
            raise ValueError("Wrong XYZ atom identities")
        positions = np.array([a[1:] for a in atoms], dtype=float)
        if positions.shape != (len(expected), 3) or not np.isfinite(positions).all():
            raise ValueError("Invalid exported coordinates")
        if abs(_coordinate(path, positions) - coordinate) > 1e-9:
            raise ValueError("Exported geometry disagrees with the requested grid")
        # The exact conversion here is the one used by examples/web/bridge.cpp.
        mol = gto.M(
            atom=list(zip(expected, positions * 1.8897261259077822, strict=True)),
            unit="Bohr",
            basis=basis,
            verbose=0,
        )
        mf = scf.RHF(mol).run(conv_tol=1e-13)
        if not mf.converged:
            raise ValueError("Independent reference SCF did not converge")
        for method, record, ref in zip(
            data,
            rows[i * 2 : i * 2 + 2],
            (mf.e_tot, mp.MP2(mf).run().e_tot),
            strict=True,
        ):
            if not (
                record["path"] == path
                and record["unit"] == unit
                and record["basis"] == "STO-3G"
                and record["method"] == method
                and record["charge"] == "0"
                and record["multiplicity"] == "1"
                and abs(float(record["coordinate"]) - coordinate) < 1e-9
            ):
                raise ValueError(f"Wrong calculation label at {path} {coordinate}")
            energy = float(record["energy_eh"])
            error = abs(energy - ref)
            if not error < 2e-7:
                raise ValueError(f"{path} {coordinate} {method} energy error {error}")
            deviations[method] = max(deviations[method], float(error))
            data[method].append((energy, float(record["relative_kj_per_mol"])))
    for samples in data.values():
        lowest = min(x for x, _ in samples)
        for energy, rel in samples:
            if not abs((energy - lowest) * 2625.499639 - rel) < 1e-8:
                raise ValueError("Energy reference mismatch")
    return deviations

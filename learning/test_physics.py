"""Regression tests for mass conventions and an independent numerical check."""

import unittest

from learning.physics import isotope_values, read_curve, rust


class HydrogenTests(unittest.TestCase):
    def test_harmonic_masses(self) -> None:
        h, hd, d = [isotope_values(0.57293433, iso) for iso in ("HH", "HD", "DD")]
        self.assertAlmostEqual(h["reduced_mass_u"], 1.00782503223 / 2, 12)
        self.assertAlmostEqual(
            h["wavenumber_cm1"] / d["wavenumber_cm1"],
            (2.01410177812 / 1.00782503223) ** 0.5,
            11,
        )
        self.assertGreater(h["zpe_eh"], hd["zpe_eh"])
        self.assertGreater(hd["zpe_eh"], d["zpe_eh"])
        for k, iso in ((0, "HH"), (-1, "HD"), (float("nan"), "DD"), (0.5, "He")):
            with self.assertRaises(ValueError):
                isotope_values(k, iso)

    def test_interactive_dataset(self) -> None:
        text = rust("compare")
        curve = read_curve(text)
        self.assertAlmostEqual(curve[80][3], -1.1372759437826967, 10)
        self.assertAlmostEqual(curve[-1][10], 0.9948272710254298, 9)
        lines = text.splitlines()
        for col in (0, 1, 2, 3, 8, 9, 10):
            broken = lines[81].split(",")
            broken[col] = "0"
            with self.assertRaises(ValueError):
                read_curve("\n".join([*lines[:81], ",".join(broken), *lines[82:]]))

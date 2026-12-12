# A first single-point calculation on H₂

Hold the nuclei at $z=-0.7$ and $+0.7$ while the electrons settle into a self-consistent state. We want the total energy and the force on each nucleus at this geometry. A single-point calculation leaves the nuclei where we placed them.

## Check the inputs on paper

The [Python unit conventions](../../docs/reference/units.md) use bohr for length, Hartree ($E_h$) for energy and $E_h/\mathrm{bohr}$ for force. The bond length is the difference between the coordinates.

$$
R = 0.7-(-0.7)=1.4\ \mathrm{bohr}
\approx 0.74085\ \text{Å}.
$$

For XYZ coordinates in angstroms, divide each component by $0.529177210903$ before calling `singlepoint` here. Entering 0.74085 directly as the bond length would put the nuclei much too close together.

For an all-electron calculation the electron count is $N_e=\sum_A Z_A-q$, and spin multiplicity is $M=2S+1$. The two protons in neutral H₂ give two electrons at $q=0$. Choose a singlet with $S=0$. Restricted Hartree–Fock (RHF) lets the two electrons of opposite spin share a spatial orbital.

## Run a calculation with two checks

Follow the [installation guide](../../docs/user/installation.md) to prepare a Python environment with the native library. Specify `properties` explicitly to keep the task fixed when comparing methods.

```python
from generativeqc import Calculator

atoms = [("H", (0.0, 0.0, -0.7)), ("H", (0.0, 0.0, 0.7))]
calc = Calculator(method="rhf", basis="sto-3g", device="cpu")
result = calc.singlepoint(
    atoms, charge=0, multiplicity=1, properties=("energy", "forces")
)
print(result.energy, result.executed_backend)
print(result.forces)
assert abs(result.energy + 1.11671432506255) < 2e-9
assert abs(result.forces.sum(axis=0)).max() < 2e-10
```

The first assertion uses the energy and tolerance in the [Python regression test](../../tests/python/test_calculator.py). The second tests translational invariance. Each row of the force array corresponds to an atom in input order, and the columns are $x,y,z$. Individual forces can be nonzero while their sum vanishes. For energy alone, request `properties=("energy",)` and remove the second assertion because `result.forces` will be `None`.

## Exercise

Keep the geometry fixed and remove one electron. Which electronic state should you request?

**Answer.** H₂⁺ has charge $+1$ and a single electron with $S=1/2$, so $M=2$. In this example use `method="uhf"`, `charge=1` and `multiplicity=2`. The energy check for the neutral molecule no longer applies. See [charge and spin](../../docs/learn/molecules-charge-spin.md).

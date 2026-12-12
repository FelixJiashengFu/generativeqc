# Trace an H₂ single point through the source

Keep the neutral H₂ molecule from [chapter 1](01-single-point_en.md) at 1.40 bohr. Change only the requested properties. Does the second call still compute forces? Follow that question from Python into C++.

```python
from generativeqc import Calculator

atoms = [("H", (0, 0, -0.7)), ("H", (0, 0, 0.7))]
calc = Calculator(method="rhf", basis="sto-3g", device="cpu")
full = calc.singlepoint(atoms, properties=("energy", "forces"))
energy = calc.singlepoint(atoms, properties=("energy",))
assert full.forces.shape == (2, 3)
assert energy.forces is None
print(full.energy, energy.energy, full.executed_backend)
```

## From the Python request to the C interface

Find `Calculator.singlepoint` in [calculator.py](../../python/generativeqc/calculator.py). It handles context locking and delegates to `_singlepoint` in [_calculator_execution.py](../../python/generativeqc/_calculator_execution.py). That method validates the requested properties, creates a native molecular system, assembles a method descriptor and prepares the calculation. This example follows ordinary CPU RHF with no batching, density export or resource budget.

The first call allocates six doubles, one for each Cartesian component on each atom. The second passes a null pointer and a count of zero. Compare the `ctypes` declarations in [_native.py](../../python/generativeqc/_native.py) with the [C header](../../include/generativeqc/c_api/calculation_batch.h). Both describe the same pair of functions. First, `generativeqc_calculation_prepare` produces a calculation handle. Then `generativeqc_calculation_execute` takes that handle and a result descriptor. Their agreement on arguments and memory layout forms the application binary interface (ABI).

## Find the branch that controls force evaluation

1. In [c_api_calculation.cpp](../../src/api/c_api_calculation.cpp), `execute_calculation` checks the result descriptor. A null pointer together with a zero count sets `omit_forces` to true. The plan receives the negated flag.
2. In [hf_method.cpp](../../src/methods/hf_method.cpp), `HfPreparedCalculation::execute_impl` sets `compute_forces` on a copy of the options for that call. [fock_execution.cpp](../../src/scf/fock_execution.cpp) selects the CPU path. [rhf.cpp](../../src/scf/rhf.cpp) routes the closed-shell calculation to `run_rhf_host_plan`.
3. In [mean_field_driver.cpp](../../src/scf/solver/mean_field_driver.cpp), locate `assemble_fock`, `diis.update` and `density_from_orbitals`. Compare them with the [SCF loop](03-scf_en.md). Finally, `finalize_scf` adds nuclear repulsion to the electronic energy and calls `gradient::analytic_forces` only when requested.

The second call skips analytic force evaluation. After a successful execution, Python copies and reshapes the six values into a two-row, three-column array for the first call. The second result has `None` in its force field.

## Where the scientific compiler fits

The [compiler architecture](../../docs/developer/compiler_architecture.md) describes general mathematical expressions. `IntegralIR` represents integral recurrences, `TensorIR` describes tensor operations and `MethodIR` composes methods and derivative rules. The compiler can generate source without loading the native library or probing a GPU. The single point above uses the runtime interface. The selected implementation determines which devices and properties it can actually serve.

## Exercise

Reversing both atomic forces still leaves their sum at zero. Which test would catch the error?

**Answer.** The [Python test](../../tests/python/test_calculator.py) named `test_h2_energy_and_force_invariance` checks energy, backend and net force. The [native RHF test](../../tests/native/test_rhf.cpp) also compares the right-hand force to an energy difference at nearby distances. The [SDK test](../../tests/native/test_basis_catalog_sdk.cpp) checks each z component separately. This fork's [Rust example](../../gqc-rs/README.md) provides an independent numerical check without calling the native interface.

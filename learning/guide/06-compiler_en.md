# From an equation to a computational kernel

How does the MP2 correction we evaluated on paper become executable code? Follow the same four indices $i,j,a,b$ as GenerativeQC turns a mathematical expression into operations suited to a particular device.

## Interpret a single term

In the [equation source](../../python/generativeqc_compiler/mp2/equations.py), `energy_program` receives four axis lengths and records which axes correspond to occupied and virtual orbitals. The helper `_energy_outputs` broadcasts each orbital energy array along its own axis, constructs a denominator with signs $+,+,-,-$ and reduces the two spin contributions to scalars.

A structure recording operations and their dependencies is an intermediate representation (IR). This example uses TensorIR. Feed it the approximate energies and integral from the previous chapter, with one element along each axis. From the repository root, start `PYTHONPATH=python python3` in an environment with NumPy and the Python dependencies.

```python
import numpy as np
from generativeqc_compiler.mp2.equations import energy_program
from generativeqc_compiler.tensor import execute

shape = (1, 1, 1, 1)
g = np.full(shape, 0.181257914143585)
ei = np.array([-0.57820298])
ea = np.array([0.67026776])
feeds = {"g": g, "x": g, "ei": ei, "ej": ei, "ea": ea, "eb": ea}
out = execute(energy_program(shape), feeds).outputs
print(out)
assert abs(float(out["opposite_spin"]) + 0.01315787) < 1e-8
assert float(out["same_spin"]) == 0.0
```

We supplied an integral already transformed to molecular orbitals. This checks the MP2 sum alone. It leaves atomic-orbital integrals, the RHF solve and GPU execution untested.

## Trace the CPU implementation

| Where to read | What to follow |
| --- | --- |
| [Code generator](../../tools/generate_mp2_native.py) | `cpu_header` prepares CPU code for tiles of shape $(1,1,t,t)$ with $t$ equal to 1, 2, 4 or 8. |
| [Generated C++ header](../../src/posthf/mp2_cpu_generated.hpp) | Start at `tile_1` and trace inputs, broadcasts, arithmetic and outputs. Find the four terms of the denominator. |
| [Native execution](../../src/posthf/mp2_energy.cpp) | `conventional_energy` checks the reference, integral source, resources and denominators, and selects an executable tile. |
| [Independent tests](../../tests/python/test_mp2_energy.py) | Compare explicit spin sums and inspect the exchange order using unequal axis lengths. |

This example illustrates the division of work in the [scientific compiler](../../docs/developer/compiler_architecture.md). The compiler describes and transforms operations. The runtime decides whether the current calculation can proceed and how to allocate resources. To see which properties the molecular API can actually return, consult the [capability guide](../../docs/reference/capabilities.md).

## Exercise

If a programmer set `x=g` for every input, why would our H₂ example miss the error?

**Answer.** With one virtual orbital, swapping the two virtual indices leaves the integral unchanged. With several virtual orbitals the exchange term may even come from another tile. Test one contribution with $g=0.2$, $x=0.1$ and $D=-2$. Its same-spin term should be $0.2(0.2-0.1)/(-2)=-0.01$. The incorrect implementation would give zero.

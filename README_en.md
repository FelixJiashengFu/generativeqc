<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/generativeqc-logo-dark.svg">
    <img src="assets/generativeqc-logo.svg" width="640" alt="GenerativeQC">
  </picture>
</p>

<h1 align="center">Quantum chemistry study edition</h1>

[简体中文](README.md) · **English** · [**Interactive lab**](https://felixjiashengfu.github.io/generativeqc/index_en.html) · [Rust](gqc-rs/README.md) · [Source map](https://felixjiashengfu.github.io/generativeqc/index_en.html#code) · [arXiv](https://arxiv.org/abs/2611.24744)

[![Study edition](https://github.com/FelixJiashengFu/generativeqc/actions/workflows/study.yml/badge.svg?branch=master)](https://github.com/FelixJiashengFu/generativeqc/actions/workflows/study.yml) [![License](https://img.shields.io/badge/license-GPL--3.0%2B-006b63)](LICENSE)

**How can the H–H bond shorten if the net force is zero?** Put the nuclei at $z=\pm 0.7$ bohr. Each feels an equal force toward the other, so the distance can decrease while the centre of mass stays still.

This study edition forks [jinzhezenggroup/generativeqc](https://github.com/jinzhezenggroup/generativeqc). It retains the original engine and adds a bilingual guide, an interactive H₂ experiment, an independent Rust solver and an explorer for the archived GPU measurements.

[![Explore orbital overlap, energy and force](learning/h2_en.png)](https://felixjiashengfu.github.io/generativeqc/index_en.html)

Shorten the bond from **1.40** to **1.00 bohr** and watch the sign of the force on the right nucleus. Switch to the empty antibonding orbital to see the node. Both electrons still occupy the bonding orbital in the RHF energy and force calculation.

## Eight chapters

| Chapter | Try it yourself |
|---|---|
| 01 [A first single-point calculation on H₂](learning/guide/01-single-point_en.md) | Check geometry, units and multiplicity |
| 02 [From Gaussian functions to molecular orbitals](learning/guide/02-basis_en.md) | Contract six primitives into two basis functions |
| 03 [Self-consistency and the RHF energy budget](learning/guide/03-scf_en.md) | Reconstruct the three contributions to the total energy |
| 04 [Forces, gradients and a bond scan](learning/guide/04-forces_en.md) | Check the force sign by finite differences |
| 05 [Density functionals and electron correlation](learning/guide/05-methods_en.md) | Evaluate the one surviving MP2 contribution |
| 06 [From an equation to a computational kernel](learning/guide/06-compiler_en.md) | Execute the same contraction with TensorIR |
| 07 [Reading GPU benchmarks](learning/guide/07-benchmarks_en.md) | Recompute cold and warm speedups from the CSVs |
| 08 [Trace an H₂ single point through the source](learning/guide/08-source-map_en.md) | Follow a force request from Python into C++ |

[Reading list and reproducibility](learning/README.md) · [Upstream documentation](docs/index.md) · [Upstream WebAssembly workbench](docs/user/web_workbench.md)

## Run the H₂ example locally

With stable Rust, run these commands at the repository root. The example uses only the standard library.

```bash
cargo run --locked --quiet --manifest-path gqc-rs/Cargo.toml -- 1.40
cargo run --locked --quiet --manifest-path gqc-rs/Cargo.toml -- scan > h2.csv
cargo test --locked --manifest-path gqc-rs/Cargo.toml
```

```csv
r_bohr,energy_hartree,force_hartree_per_bohr
1.4,-1.11671432517577,-0.02845405716297
```

The [Rust solver](gqc-rs/) covers singlet H₂ in the RHF/STO-3G bonding state and uses a five-point force stencil. The [independent check](gqc-rs/check_pyscf.py) compares 341 samples with PySCF energies and analytic gradients. The minimum at 1.35 bohr depends on the model, basis and 0.01 bohr grid. RHF gives an incorrect dissociation limit. [CSV ↓](https://felixjiashengfu.github.io/generativeqc/h2.csv)

## Reading the archived results

[Compare 128 GPU cases](https://felixjiashengfu.github.io/generativeqc/index_en.html#bench). Each GPU has 64 timing pairs. Across both programs 348 of 384 formal processes per GPU passed the numerical checks. The remaining 36 are included in the timings. The results below were reported by the upstream project at the revisions linked in its reports.

---

GenerativeQC is a GPU-accelerated quantum chemistry program. Its
[scientific compiler](docs/developer/compiler_architecture.md) turns
declarative method definitions into specialized CPU and CUDA kernels. One
native library serves Python, C, C++, the standalone CLI, and a
[browser WebAssembly workbench](docs/user/web_workbench.md).

## Highlights

- **Analytic forces through CCSD(T)/CBS.** Compute energies and forces with HF,
  DFT, and [DF-CCSD(T)/CBS](docs/user/ccsdt_cbs.md). Selected DFT methods also
  support analytic [Hessians and Hessian-vector products](docs/user/hessians.md).
- **Custom exchange–correlation functionals.** Compile
  [semilocal expressions](docs/developer/custom_xc_expressions.md#capability-boundary)
  for self-consistent DFT and analytic forces on supported CPU and CUDA paths.
- **Reusable batches.** [Prepare a batch](docs/user/batched_hf.md) once, reuse
  calculation plans, and warm-start from compatible densities.

For 64 HF/DFT energy-and-force cases (3–96 atoms), GenerativeQC had a lower
median runtime than GPU4PySCF in every case on both GPUs, cold and warm.

| GPU | Median cold speedup | Median warm speedup |
| --- | ---: | ---: |
| NVIDIA H100 | 3.16× | 2.93× |
| NVIDIA RTX 5090 | 2.16× | 2.62× |

On the RTX 5090, the 96-atom Direct ωB97M-V case took 12.65 s warm versus
119.13 s in GPU4PySCF (**9.42× speedup**). [Benchmark details](#benchmarks).

## Install

From the repository root, choose a CPU or CUDA build.

**CPU**

```bash
GENERATIVEQC_ENABLE_CUDA=OFF python -m pip install .
```

**CUDA** (RTX 5090 example)

```bash
CUDACXX=/path/to/cuda/bin/nvcc \
GENERATIVEQC_CUDA_ARCHITECTURES=120 \
python -m pip install .
```

Use architecture `90` for H100 or `89` for Ada GPUs. The
[installation guide](docs/user/installation.md) covers prerequisites and
environment setup; the [CMake build guide](docs/developer/build.md) covers the
standalone CLI and native SDK.

## Python quick start

Calculate the energy and analytic forces of H₂. Coordinates are in Bohr,
energy is in Hartree, and forces are in Hartree/Bohr. Use `device="cuda"`
to run the same example with a CUDA build.

```python
from generativeqc import Calculator

calc = Calculator(method="rhf", basis="sto-3g", device="cpu")
result = calc.singlepoint(
    [
        ("H", (0.0, 0.0, -0.7)),
        ("H", (0.0, 0.0, 0.7)),
    ],
    properties=("energy", "forces"),
)

print(result.energy)
print(result.forces)
```

The [quick start](docs/user/quickstart.md) explains charge, spin, and property
requests.

## Benchmarks

The matrix covers eight HF/DFT methods, Direct and density-fitted execution,
and both cold and warm energy-and-force calls. Each table entry is the median
of 64 per-case speedup ratios. Each GPU used its own recorded source revision,
with three fresh processes per engine and case. Cold timings include setup;
warm timings reuse prepared state at the same geometry.

[![RTX 5090: cold and warm times for HF/DFT energies and analytic forces](assets/paper-hfdft-cold3-rtx5090.svg)](assets/paper-hfdft-cold3-rtx5090.svg)

The [RTX 5090 report](benchmarks/results/paper-hfdft-cold3-20261115/README.md)
and [H100 report](benchmarks/results/paper-hfdft-cold3-20261120/README.md) ([plot](assets/paper-hfdft-cold3-20261120-h100.svg)) include
recorded revisions, timing tables, and independent energy and force checks,
including cases that missed the accuracy thresholds. See the
[benchmark archive](benchmarks/results/README.md) for other workloads,
including the [DF-CCSD(T)/CBS alkane series](benchmarks/results/cbs-routine-standard-20261025/README.md).

## Methods

GenerativeQC includes HF, Kohn–Sham DFT, MP2, CCSD, CCSD(T), and GFN2-xTB.
Run `generativeqc methods` or browse the [method guide](docs/user/methods.md) to
pick a selector. Use `Calculator.capabilities` to check the properties available
for the chosen method, basis, and backend.

## Documentation

- [Learn quantum chemistry](docs/learn/index.md): charge, spin, basis sets, and derivatives.
- [User Guide](docs/user/index.md): installation and calculation workflows.
- [Reference](docs/reference/index.md): API signatures, units, and method catalogs.
- [Developer and maintainer guides](docs/index.md): implementation, validation, and repository workflows.

## Citation

If you use GenerativeQC in your research, please cite:

Xu, S.; Shen, L.; Zhai, W.; Zhu, T.; Zeng, J. **[GenerativeQC: A Generative, GPU-Accelerated Quantum Chemistry Program](https://arxiv.org/abs/2611.24744)**.
*arXiv* **2026**, 2611.24744. [BibTeX file](CITATION.bib).

<details>
<summary>BibTeX</summary>

```bibtex
@misc{xu2026generativeqc,
  title = {{GenerativeQC}: A Generative, {GPU}-Accelerated Quantum Chemistry Program},
  author = {Xu, Shengrui and Shen, Longhan and Zhai, Wenxi and Zhu, Tong and Zeng, Jinzhe},
  year = {2026},
  eprint = {2611.24744},
  archivePrefix = {arXiv},
  primaryClass = {physics.chem-ph},
  url = {https://arxiv.org/abs/2611.24744}
}
```

</details>

## License

GenerativeQC is licensed under [GPL-3.0-or-later](LICENSE).

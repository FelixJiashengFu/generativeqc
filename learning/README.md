# 读书路线与复现实验 · Reading and reproduction

[中文首页](https://felixjiashengfu.github.io/generativeqc/) · [English edition](https://felixjiashengfu.github.io/generativeqc/index_en.html) · [Rust](../gqc-rs/README.md) · [源文件 / Sources](guide/)

## 按问题选读 · Reading map

| 章节 / Chapters | 先想一想 / Question | 教材和技术参考 / Further reading |
| --- | --- | --- |
| [01](guide/01-single-point.md) · [EN](guide/01-single-point_en.md) | 单重态为什么有两个电子共用一个轨道？ / Why can both electrons occupy one orbital? | [Charge and spin](../docs/learn/molecules-charge-spin.md) · [Units](../docs/reference/units.md) |
| [02](guide/02-basis.md) · [EN](guide/02-basis_en.md) | 归一化分母为什么包含重叠积分？ / Why does overlap enter the normalization? | [Girard, §2.5, Constructing Molecular Orbitals](https://chem.libretexts.org/Courses/UW-Whitewater/Chem_260%3A_Inorganic_Chemistry_%28Girard%29/02%3A_Molecular_Orbital_Theory/2.05%3A_Constructing_Molecular_Orbitals_from_Atomic_Orbitals) · [Basis sets](../docs/learn/basis-sets.md) |
| [03](guide/03-scf.md) · [EN](guide/03-scf_en.md) | 自洽方程为什么是广义本征值问题？ / Why is the eigenproblem generalized? | [Simons & Nichols, §18.6, The Roothaan Matrix SCF Process](https://chem.libretexts.org/Bookshelves/Physical_and_Theoretical_Chemistry_Textbook_Maps/Quantum_Mechanics__in_Chemistry_%28Simons_and_Nichols%29/18%3A_Multiconfiguration_Wavefunctions/18.06%3A_The_Roothaan_Matrix_SCF_Process) |
| [04](guide/04-forces.md) · [EN](guide/04-forces_en.md) | 怎么用力推断平衡键长？ / How do forces bracket the minimum? | [Energy derivatives](../docs/learn/energy-force-hessian.md) · [Analytic vs finite-difference forces](../tests/native/test_rhf.cpp) |
| [05](guide/05-methods.md) · [EN](guide/05-methods_en.md) | 二阶相关能怎样改变总能量？ / How does second-order correlation change the energy? | [Post-HF](../docs/learn/post-hf.md) · [PySCF MP2](https://pyscf.org/user/mp.html) · [DFT and XC](../docs/learn/dft-and-xc.md) |
| [06](guide/06-compiler.md) · [EN](guide/06-compiler_en.md) | 谁负责把方程变成张量操作？ / How is a tensor program built? | [MP2 equations](../python/generativeqc_compiler/mp2/equations.py) · [Scientific compiler](../docs/developer/compiler_architecture.md) |
| [07](guide/07-benchmarks.md) · [EN](guide/07-benchmarks_en.md) | 快和准如何分别核对？ / How can timing and accuracy be audited separately? | [GPU measurements](../benchmarks/results/README.md) · [Reproduction code](../benchmarks/paper_hfdft_replay.py) |
| [08](guide/08-source-map.md) · [EN](guide/08-source-map_en.md) | 哪一层决定是否计算力？ / Which layer requests forces? | [Python API](../python/generativeqc/calculator.py) · [Native API](../docs/reference/native_api.md) |

## 复核一条曲线 · Validate a scan

在仓库根目录，用稳定版 Rust、Python 3.12 和独立虚拟环境运行。下面的命令适用于 macOS 和 Linux。Windows 下使用 `.venv\Scripts\Activate.ps1` 激活虚拟环境，并在命令提示符中运行带重定向的命令。

Start in the repository root with stable Rust and Python 3.12. The commands use a POSIX shell. On Windows use the virtual environment’s Scripts directory and run the redirections in Command Prompt.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r learning/requirements.txt pyscf==2.13.0
cargo test --locked --manifest-path gqc-rs/Cargo.toml
python -m unittest discover -s learning
python learning/build.py
python learning/check_pages.py
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python gqc-rs/check_pyscf.py < build/study/h2.csv
python -m http.server 8000 --bind 127.0.0.1 --directory build/study
```

打开 [本地首页](http://127.0.0.1:8000/)。若只构建网页，可省略 PySCF 的安装和对照步骤。网页构建需在 Git 检出目录运行，使用 Git 的文件清单和提交号生成源码链接。生成的站点仅写入 `build/study/`，不会覆盖上游的 Sphinx 文档。预览结束后按 Ctrl+C。

Open the [local English page](http://127.0.0.1:8000/index_en.html). PySCF is optional for building the site. Run the builder from a Git checkout so the file index and source links refer to the same revision. The output directory is `build/study/`. Press Ctrl+C to stop the preview.

- **H₂**　[核坐标与参考值](../tests/native/test_basis_catalog_sdk.cpp)采用 bohr。独立 Rust 求解器与 PySCF 使用同一套氢基组参数。逐点误差上限为能量 2 × 10⁻¹⁰ Hartree 和力 2 × 10⁻⁹ Hartree/bohr。
- **H₂ validation** compares the [Rust solution](../gqc-rs/src/lib.rs) at 341 distances with PySCF RHF and analytic gradients using the same full-precision basis data. Each point must be within 2 × 10⁻¹⁰ Hartree for energy and 2 × 10⁻⁹ Hartree/bohr for force.
- **GPU**　[数据读取器](benchmarks.py)检查上游两批记录的文件摘要，从配对的计时表重新计算统计量。完整重放还需按 [RTX 5090](../benchmarks/results/paper-hfdft-cold3-20261115/README.md) 和 [H100](../benchmarks/results/paper-hfdft-cold3-20261120/README.md) 说明准备依赖。
- **GPU replay** uses archived measurements. To check full records and figures offline after installing the dependencies in the linked reports, run the commands below. The replay does not measure the current fork on a GPU.

```bash
python -m benchmarks.paper_hfdft_replay --verify-only --directory benchmarks/results/paper-hfdft-cold3-20261115
python -m benchmarks.paper_hfdft_replay --verify-only --directory benchmarks/results/paper-hfdft-cold3-20261120
```

## 发布范围 · Publication

[Study edition](../.github/workflows/study.yml) 在三个平台测试 Rust，在 Linux 上复算数据并检查双语网页。只有 `master` 的成功构建会部署至本 Fork 的 GitHub Pages。学习版标签使用 `study-v` 前缀，原生包保留上游版本号。

The study workflow tests Rust on Linux, macOS and Windows, checks the site and scientific data on Linux, and deploys successful master builds to this fork's GitHub Pages. The study tag is independent of the upstream native package version.

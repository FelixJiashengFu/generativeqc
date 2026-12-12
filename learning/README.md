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
| [09](guide/09-dissociation.md) · [EN](guide/09-dissociation_en.md) | MP2 为什么会低于 FCI？ / Why can MP2 fall below FCI? | [FCI](https://pyscf.org/user/ci.html) · [Independent checks](../gqc-rs/check_correlation.py) |
| [10](guide/10-isotopes.md) · [EN](guide/10-isotopes_en.md) | 同位素如何影响振动频率？ / How does mass affect the frequency? | [NIST isotope table](https://physics.nist.gov/cgi-bin/Compositions/stand_alone.pl?ele=H) · [Atomic units](https://physics.nist.gov/cuu/Constants/Table/allascii.txt) |

## 计算入口 · Where to start

- [原生工作台](https://felixjiashengfu.github.io/generativeqc/workbench/index.html?lang=zh) · [Native workbench](https://felixjiashengfu.github.io/generativeqc/workbench/index.html?lang=en) runs the original CPU engine in a single-threaded WebAssembly worker. 练习页的编辑不会覆盖自由编辑页的结构。计算记录只保留在当前页面，换页或刷新前可导出 JSON。The free editor saves the last geometry in this browser. Guided edits stay separate. Export history before leaving the page.
- [势能扫描](https://felixjiashengfu.github.io/generativeqc/scan.html) · [Energy scans](https://felixjiashengfu.github.io/generativeqc/scan_en.html) call the native engine for each geometry and method. 几何参数包括 H₂ 键长、H₂O 键角、NH₃ 中氮原子离氢原子平面的有符号高度。XYZ 总用 Å。扫描表保留能量原值，各曲线最低采样点单独归零。The paths constrain all other degrees of freedom. Use total energies from the CSV for numerical comparisons.
- [解离与振动](https://felixjiashengfu.github.io/generativeqc/correlation.html) · [Dissociation lab](https://felixjiashengfu.github.io/generativeqc/correlation_en.html) uses the independent Rust solver. RHF、MP2 和 FCI 的对照曲线、两组态矩阵及同位素分析仅适用于示例的基组、分子与电子态。The two-state reduction and isotope estimates are specific to this singlet H₂ model.
- [GPU 对照](https://felixjiashengfu.github.io/generativeqc/#bench) · [Benchmark explorer](https://felixjiashengfu.github.io/generativeqc/index_en.html#bench) replays the original archived data. 数据表保留未通过数值检查的计时。每项误差的按钮显示它对应的程序、进程、冷/热调用和阈值。The default median includes all cases. The matrix also reports the fully qualified subset separately.

## 运行笔记本 · Execute the notebooks

[中文笔记本](notebooks/H2-zh.ipynb) · [English notebook](notebooks/H2-en.ipynb) · [已执行的中文副本](https://felixjiashengfu.github.io/generativeqc/executed-H2-zh.ipynb) · [Executed English copy](https://felixjiashengfu.github.io/generativeqc/executed-H2-en.ipynb)

先克隆本仓库。以下示例从仓库根目录运行，使用 Python 3.12、支持 C++20 的编译器、CMake、Ninja 和 sccache 或 ccache。脚本构建 CPU 共享库，保留原始 Python 接口，关闭本课程不使用的 CLI、CUDA、上游测试目标和主机 KS Hessian。

Use a Git checkout. The commands run from its root with Python 3.12, a C++20 compiler, CMake, Ninja and sccache or ccache. The Linux workflow installs the build prerequisites listed in [study-lessons.yml](../.github/workflows/study-lessons.yml). The example builds the CPU library with the original Python bindings. An already installed compatible CPU library can also be used with `GENERATIVEQC_LIBRARY`.

```bash
git clone https://github.com/FelixJiashengFu/generativeqc.git
cd generativeqc
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r learning/kernel.txt
bash learning/build_cpu.sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python learning/notebooks.py --execute
```

每种语言一个独立内核，输出在 `build/lessons/`。修改讲义后用 `python learning/notebooks.py` 重新生成两个未执行副本。用 `--check` 检查讲义和笔记本是否同步。工作台和学习站不需要本地 Python 环境。

Each language starts in a fresh kernel. Results appear in `build/lessons/`. Regenerate unexecuted copies with `python learning/notebooks.py` after editing chapters. Use `--check` to detect drift. The online workbench and guide can be used without a local Python installation.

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
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python gqc-rs/check_correlation.py build/study/wells.csv < build/study/correlation.csv
python learning/preview.py --port 8000
```

打开 [本地首页](http://127.0.0.1:8000/)。若只构建网页，可省略 PySCF 的安装和对照步骤。网页构建需在 Git 检出目录运行，使用 Git 的文件清单和提交号生成源码链接。生成的站点仅写入 `build/study/`，不会覆盖上游的 Sphinx 文档。预览结束后按 Ctrl+C。

Open the [local English page](http://127.0.0.1:8000/index_en.html). PySCF is optional for building the site. Run the builder from a Git checkout so the file index and source links refer to the same revision. The output directory is `build/study/`. Press Ctrl+C to stop the preview.

- **H₂**　[核坐标与参考值](../tests/native/test_basis_catalog_sdk.cpp)采用 bohr。独立 Rust 求解器与 PySCF 使用同一套氢基组参数。逐点误差上限为能量 2 × 10⁻¹⁰ Hartree 和力 2 × 10⁻⁹ Hartree/bohr。
- **H₂ validation** compares the [Rust solution](../gqc-rs/src/lib.rs) at 341 distances with PySCF RHF using the same full-precision basis data. The second check uses RHF, MP2 and full-space CASCI(2,2) at 741 points, including their analytic gradients. Each point must be within 2 × 10⁻¹⁰ Hartree for energy and 2 × 10⁻⁹ Hartree/bohr for force.
- **GPU**　[数据读取器](benchmarks.py)检查上游两批记录的文件摘要，从配对的计时表重新计算统计量。完整重放还需按 [RTX 5090](../benchmarks/results/paper-hfdft-cold3-20261115/README.md) 和 [H100](../benchmarks/results/paper-hfdft-cold3-20261120/README.md) 说明准备依赖。
- **GPU replay** uses archived measurements. To check full records and figures offline after installing the dependencies in the linked reports, run the commands below. The replay does not measure the current fork on a GPU.

```bash
python -m benchmarks.paper_hfdft_replay --verify-only --directory benchmarks/results/paper-hfdft-cold3-20261115
python -m benchmarks.paper_hfdft_replay --verify-only --directory benchmarks/results/paper-hfdft-cold3-20261120
```

## 完整工作台构建 · Assemble the full site

基础构建包含阅读页、预先复算的 H₂ 数据和 GPU 记录。若要在本地重建原生工作台和带输出的学习站，先执行笔记本，再激活 Emscripten 4.0.21。Linux 配置与编译依赖详见 [study-engine.yml](../.github/workflows/study-engine.yml)，WebAssembly 依赖版本和校验值见 [CMakeLists.txt](../examples/web/CMakeLists.txt)。

The basic build includes bilingual chapters, computed H₂ tables and benchmark data. To include live computation and recorded notebook outputs, first run the notebooks, activate Emscripten 4.0.21 and keep the Python environment active. The following commands use the toolchain described in [the web project](../examples/web/README.md). The browser check requires Google Chrome.

```bash
bash learning/build_wasm.sh
python learning/build.py --with-engine --executed
python learning/check_pages.py
python -m pip install playwright==1.66.0
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python learning/browser_checks.py
python learning/preview.py
```

测试从浏览器下载 CSV 和多帧 XYZ，独立检查三条默认扫描的 27 个构型、54 个 RHF 与 MP2 总能量及相对能量。还检查 PBE 的几何传递、MO Cube 下载、振动与优化、历史导出、手机排版和网页请求范围。测试通过后可用 `python learning/offline.py` 导出含本地启动器的离线站点。

The browser suite downloads the CSV and multi-frame XYZ results, validates the 27 geometries and checks all 54 default RHF and MP2 energies with PySCF. It also exercises PBE geometry transfer, orbital Cube export, optimization, vibrations, notebook downloads and responsive layouts. To assemble an offline copy with a loopback launcher, run `python learning/offline.py` after the full build.

## 发布范围 · Publication

[Study edition](../.github/workflows/study.yml) 在三个平台测试 Rust，在 Linux 上复算数据并检查双语网页。只有 `master` 的成功构建会部署至本 Fork 的 GitHub Pages。学习版标签使用 `study-v` 前缀，原生包保留上游版本号。

The study workflow tests Rust on Linux, macOS and Windows, checks the site and scientific data on Linux, and deploys successful master builds to this fork's GitHub Pages. The study tag is independent of the upstream native package version.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="assets/generativeqc-logo-dark.svg">
    <img src="assets/generativeqc-logo.svg" width="640" alt="GenerativeQC">
  </picture>
</p>

<h1 align="center">量子化学学习版</h1>

**简体中文** · [English](README_en.md) · [**在线实验**](https://felixjiashengfu.github.io/generativeqc/) · [Rust](gqc-rs/README.md) · [源码地图](https://felixjiashengfu.github.io/generativeqc/#code) · [arXiv](https://arxiv.org/abs/2611.24744)

[![Study edition](https://github.com/FelixJiashengFu/generativeqc/actions/workflows/study.yml/badge.svg?branch=master)](https://github.com/FelixJiashengFu/generativeqc/actions/workflows/study.yml) [![License](https://img.shields.io/badge/license-GPL--3.0%2B-006b63)](LICENSE)

**两个氢核合力为零，为什么键长还会改变？** 把氢核放在 $z=\pm 0.7$ bohr。右核受到向左的力，左核受到大小相等、方向相反的力。分子质心可以不动，两个核仍会相互靠近。

本仓库 Fork 自 [jinzhezenggroup/generativeqc](https://github.com/jinzhezenggroup/generativeqc)。上游用科学编译器把量子化学方法转成 CPU 和 CUDA 内核。本学习版保留上游计算引擎，提供浏览器计算、可执行讲义、独立 Rust 示例和 GPU 数据复核。

[![拖动核间距，比较轨道、总能量和力](learning/h2.png)](https://felixjiashengfu.github.io/generativeqc/)

先把键长从 **1.40** 压到 **1.00 bohr**，留意右核受力的正负号。切换到反键轨道时，核间会出现节点。轨道切换只影响图像，能量和力仍对应两个电子占据成键轨道的 RHF 解。

## 在浏览器里做一次计算

下列实验用本仓库的 C++ 代码编译成 WebAssembly，按需载入浏览器。无需安装 Python 或 CUDA。打开工作台后，分子坐标由本地计算线程处理。

| 入口 | 试一试 | 可以带走的结果 |
|---|---|---|
| [**原生工作台**](https://felixjiashengfu.github.io/generativeqc/workbench/index.html?lang=zh) | 输入 XYZ 或 SMILES，查看三维结构，计算单点、优化构型或采样轨道 | XYZ · Cube · JSON · log |
| [**势能扫描**](https://felixjiashengfu.github.io/generativeqc/scan.html) | 改变 H₂ 键长、H₂O 键角或 NH₃ 反转高度，任选 RHF、MP2 和 PBE 中的一至两种方法 | CSV · 多帧 XYZ |
| [**解离与振动**](https://felixjiashengfu.github.io/generativeqc/correlation.html) | 读取独立 Rust 数据，改变两组态耦合，比较 H₂、HD、D₂ 的谐振波数 | [741 个键长](https://felixjiashengfu.github.io/generativeqc/correlation.csv) · [9 个振动估计](https://felixjiashengfu.github.io/generativeqc/vibrations.csv) |
| [**GPU 记录**](https://felixjiashengfu.github.io/generativeqc/index.html#bench) | 检查 128 组加速比、精度阈值及最大误差出现在哪一次调用 | [CSV](https://felixjiashengfu.github.io/generativeqc/gpu-cases.csv) |

[![氨分子的伞式反转扫描，17 个构型的两条能量曲线](learning/umbrella.png)](https://felixjiashengfu.github.io/generativeqc/scan.html?path=umbrella)

**复现上图**　选择氨、17 个构型、RHF 和 MP2，保留 −0.60 到 +0.60 Å 的区间，然后点击“开始计算”。N–H 键长固定在 1.012 Å。两边的极小值应当对称。图中各条曲线以自己的最低采样点为零，表格保留总能量。这个截面只能给出约束路径上的势能差。

<details>
<summary>水分子的 HOMO、原子力与导出方法</summary>

[载入水分子练习](https://felixjiashengfu.github.io/generativeqc/workbench/index.html?lang=zh&sample=water) · 点击“运行单点”，在分子轨道表中选择 MO 5 · HOMO。旋转等值面后，点击“下载轨道 Cube”。两种颜色表示轨道振幅的相反符号。

![真实工作台截图，水的 HOMO 与力矢量](learning/water.png)

</details>

<details>
<summary>把键长拉到 6 bohr，MP2 和 FCI 的力为什么反向？</summary>

[![氢分子的 RHF、MP2、FCI 对照](learning/dissociation.png)](https://felixjiashengfu.github.io/generativeqc/correlation.html?r=6.00)

在这个最小基组内，轨道能隙缩小使 MP2 的二阶修正过大。把核间距进一步调到 8 bohr，观察 MP2 怎样跌到 FCI 以下。第九章说明了两组态矩阵的来历。

</details>

## 十章双语导读

[**可编辑笔记本**](learning/notebooks/H2-zh.ipynb) · [下载含真实运行结果的版本](https://felixjiashengfu.github.io/generativeqc/executed-H2-zh.ipynb) · [从头执行的方法](learning/README.md)

两种语言各有 18 个可执行单元。每次构建用独立 Python 内核运行，并把实际输出放回对应的阅读页。

| 章节 | 可以亲手验证的内容 |
|---|---|
| 01 [氢分子的第一次单点计算](learning/guide/01-single-point.md) | 分清核坐标、键长和自旋多重度 |
| 02 [从高斯函数到分子轨道](learning/guide/02-basis.md) | 把六个原始高斯函数收缩为两个基函数 |
| 03 [自洽场与能量账本](learning/guide/03-scf.md) | 手算一电子能、库仑能和核间排斥能 |
| 04 [力、梯度与键长扫描](learning/guide/04-forces.md) | 用有限差分复核受力方向 |
| 05 [从 DFT 到电子相关](learning/guide/05-methods.md) | 用一个激发项复算 MP2 修正 |
| 06 [从方法定义到计算内核](learning/guide/06-compiler.md) | 在 TensorIR 中执行同一个求和式 |
| 07 [如何读懂 GPU 基准测试](learning/guide/07-benchmarks.md) | 重算冷启动和热运行的加速比 |
| 08 [沿着一次 H₂ 单点计算读源码](learning/guide/08-source-map.md) | 追踪 Python 请求怎样交给 C++ 求力 |
| 09 [拉开氢核时，哪条曲线可信？](learning/guide/09-dissociation.md) | 对角化两组态矩阵，比较反键轨道自然占据数 |
| 10 [用曲率预测 H₂、HD 与 D₂ 的振动](learning/guide/10-isotopes.md) | 用约化质量估算同位素位移 |

[配套教材和复现步骤](learning/README.md) · [上游文档](docs/index.md) · [上游 WebAssembly 工作台](docs/user/web_workbench.md)

## 本地复算 H₂

安装稳定版 Rust 后，在仓库根目录运行以下命令。这个例子只依赖标准库。

```bash
cargo run --locked --quiet --manifest-path gqc-rs/Cargo.toml -- 1.40
cargo run --locked --quiet --manifest-path gqc-rs/Cargo.toml -- scan > h2.csv
cargo run --locked --quiet --manifest-path gqc-rs/Cargo.toml -- compare 1.40
cargo run --locked --quiet --manifest-path gqc-rs/Cargo.toml -- minima
cargo test --locked --manifest-path gqc-rs/Cargo.toml
```

```csv
r_bohr,energy_hartree,force_hartree_per_bohr
1.4,-1.11671432517577,-0.02845405716297
```

[Rust 求解器](gqc-rs/)专用于最小基组中的中性单重态 H₂，包含 RHF、MP2 和 FCI。原来的 [341 点 RHF 数据](https://felixjiashengfu.github.io/generativeqc/h2.csv)保持可用。[独立校验程序](gqc-rs/check_correlation.py)对照 741 个键长的 PySCF 能量和解析梯度，检查 2,223 组能量与力。FCI 的“全”限于这个基组。计算得到的谐振波数也没有加入非谐修正。

## 使用完整的 GenerativeQC

上游支持 HF、Kohn–Sham DFT、MP2、CCSD、CCSD(T) 和 GFN2-xTB 等方法。不同方法与硬件支持的性质不同，先查看 [方法表](docs/user/methods.md) 和 `Calculator.capabilities`。若要从 Python、C++ 或命令行批量运行，请安装原生引擎。

### 安装与单点计算

源码构建需要 Python 3.10+、CMake 3.24+ 和 C++20 编译器。按[安装指南](docs/user/installation.md)准备工具链。在仓库根目录、已激活的虚拟环境中选择一种构建方式。

```bash
# CPU
GENERATIVEQC_ENABLE_CUDA=OFF python -m pip install .

# NVIDIA RTX 5090 示例，需有相应的驱动和 CUDA 工具链
CUDACXX=/path/to/cuda/bin/nvcc GENERATIVEQC_CUDA_ARCHITECTURES=120 python -m pip install .
```

```python
from generativeqc import Calculator

calc = Calculator(method="rhf", basis="sto-3g", device="cpu")
result = calc.singlepoint(
    [("H", (0.0, 0.0, -0.7)), ("H", (0.0, 0.0, 0.7))],
    properties=("energy", "forces"),
)
print(result.energy, result.forces, result.executed_backend)
```

坐标用 bohr，能量用 Hartree，力用 Hartree/bohr。对照 [SDK 参考值](tests/native/test_basis_catalog_sdk.cpp) 和 [Python 测试](tests/python/test_calculator.py)。处理多个构型时，可以[预备批次并复用执行计划](docs/user/batched_hf.md)。

### 从方法定义到程序

| 问题 | 入口 |
|---|---|
| 积分和张量如何生成计算内核？ | [科学编译器](docs/developer/compiler_architecture.md) · [自定义交换关联泛函](docs/developer/custom_xc_expressions.md) |
| 怎样请求解析力和更高阶导数？ | [DF-CCSD(T)/CBS](docs/user/ccsdt_cbs.md) · [Hessian 与向量积](docs/user/hessians.md) |
| 想从 C、C++ 或命令行调用？ | [CMake 与 SDK](docs/developer/build.md) · [原生接口](docs/reference/native_api.md) · [命令行](docs/user/native_cli.md) |

## GPU 基准与精度

[切换 128 组条件查看实际耗时](https://felixjiashengfu.github.io/generativeqc/#bench)。下表来自上游记录，分别统计每张卡上 64 组能量与力计算的耗时比中位数。每组用 GPU4PySCF 的耗时除以 GenerativeQC 的耗时。冷启动包含准备工作，热运行在相同几何下复用准备好的状态。

| 上游批次 | 冷启动 | 热运行 | 原图 |
|---|---:|---:|---|
| [RTX 5090](benchmarks/results/paper-hfdft-cold3-20261115/README.md) | 2.16× | 2.62× | [SVG](assets/paper-hfdft-cold3-rtx5090.svg) |
| [H100](benchmarks/results/paper-hfdft-cold3-20261120/README.md) | 3.16× | 2.93× | [SVG](assets/paper-hfdft-cold3-20261120-h100.svg) |

**精度限制**　每张卡两种程序合计 384 个正式进程，348 个通过数值检查，另 36 个涉及 DF-HF 能量或三原子 M06-2X 的网格与力偏差。计时包含这些进程。两批使用不同源码版本，不能据此单独判断硬件差异。详见[基准归档](benchmarks/results/README.md)。

## 引用与许可

研究中使用 GenerativeQC 时请引用上游论文，并保留原项目的许可证和第三方声明。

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

[GPL-3.0-or-later](LICENSE) · [第三方声明](THIRD_PARTY_NOTICES.md) · [完整英文说明](README_en.md)

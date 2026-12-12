# 从键长算出能量和力 · H₂ in Rust

在仓库根目录用稳定版 Rust 运行。这个独立算例只用 Rust 标准库，默认计算中性单重态 H₂ 的 RHF/STO-3G 成键解，另可比较 MP2 和 FCI。无需安装 GenerativeQC、Python 或 CUDA。

Run these commands from the repository root with stable Rust. The standalone example uses only the standard library. It computes neutral singlet H₂ in STO-3G with RHF, MP2 and FCI and runs independently of GenerativeQC, Python and CUDA.

```sh
cargo run --locked --quiet --manifest-path gqc-rs/Cargo.toml -- 1.4
cargo run --locked --quiet --manifest-path gqc-rs/Cargo.toml -- scan > scan.csv
cargo test --locked --manifest-path gqc-rs/Cargo.toml
```

```csv
r_bohr,energy_hartree,force_hartree_per_bohr
1.4,-1.11671432517577,-0.02845405716297
```

## 读懂曲线 · Reading the curve

两个氢核分别位于 z = −R/2 和 +R/2。CSV 最后一列是右侧核沿 z 轴的力。负值表示它受到指向另一核的吸引力。把键长从 1.40 缩到 1.00 Bohr，观察力如何反向。扫描覆盖 0.60 到 4.00 Bohr，间隔 0.01 Bohr，共 341 点。1.35 Bohr 是离散网格上能量最低的一点，此处的力仍略小于零。

The nuclei are at z = −R/2 and +R/2. The last column is the force on the right nucleus along z. A negative force pulls it inward. Compare the sign at 1.40 and 1.00 Bohr. The scan covers 341 distances from 0.60 to 4.00 Bohr in 0.01 Bohr steps. At the grid minimum of 1.35 Bohr, the force is still slightly negative.

## 计算原理 · How it works

[氢的基组参数](../data/basis_pack.json)取自 `bases → sto-3g → elements → 1`。两个中心各有一个由三个高斯函数收缩而成的 1s 轨道。反演对称性使成键轨道在两个中心上的系数相等，[求解器](src/lib.rs)可以直接归一化它们的和，再计算一电子积分和库仑积分。

[The basis table](../data/basis_pack.json) gives three Gaussian primitives per hydrogen 1s contraction. Inversion symmetry fixes equal coefficients for the bonding orbital. [The solver](src/lib.rs) normalizes the sum, evaluates Gaussian integrals directly and adds the nuclear repulsion. With one doubly occupied orbital and the one-electron operator $h$,

$$
\phi=\frac{\chi_A+\chi_B}{\|\chi_A+\chi_B\|}, \qquad
E(R)=2\langle\phi|h|\phi\rangle+(\phi\phi|\phi\phi)+\frac{1}{R}.
$$

右侧核的力 $F_z=-dE/dR$ 用五点中心差分求得，步长 0.0005 Bohr。这里固定两个电子占据同一空间轨道，拉伸至解离区时不能正确描述两个独立的氢原子。模型的最低点也不等于实验平衡键长。

The five-point central difference for $F_z=-dE/dR$ uses a 0.0005 Bohr step. The shared spatial orbital constrains the electrons even at large separation. RHF therefore cannot describe dissociation into two isolated hydrogen atoms correctly. Treat the minimum as a property of this model.

## 独立复核 · Independent checks

[自动化测试](tests/solver.rs)使用[仓库原生 SDK 测试](../tests/native/test_basis_catalog_sdk.cpp)的 1.40 Bohr 参考值及容差。还可用 Python 3.10+ 和 PySCF 逐点比较能量和解析梯度。请在生成 `scan.csv` 后运行下方命令。

[The tests](tests/solver.rs) use the 1.40 Bohr reference and tolerances from the [native SDK test](../tests/native/test_basis_catalog_sdk.cpp). For a separate check with Python 3.10+ and PySCF, compare all 341 rows with independent RHF energies and analytic gradients. [The checker](check_pyscf.py) loads the same full-precision shell from this repository and negates the gradient to obtain force.

```sh
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 gqc-rs/check_pyscf.py < scan.csv
```

| 量 · Quantity | 容差 · Tolerance | 最大绝对偏差 · Max absolute difference¹ |
| --- | ---: | ---: |
| E (Hartree) | 2 × 10⁻¹⁰ | 3.220 × 10⁻¹⁴ |
| Fz (Hartree/Bohr) | 2 × 10⁻⁹ | 6.162 × 10⁻¹² |

¹ Rust 1.100.1, PySCF 2.13.0, macOS arm64. 末位数字可能因平台而异。Last digits can vary by platform.

## 相关能与振动 · Correlation and vibrations

```sh
cargo run --quiet --locked --manifest-path gqc-rs/Cargo.toml -- compare 1.40
cargo run --quiet --locked --manifest-path gqc-rs/Cargo.toml -- compare > comparison.csv
cargo run --quiet --locked --manifest-path gqc-rs/Cargo.toml -- minima > wells.csv
OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python3 gqc-rs/check_correlation.py wells.csv < comparison.csv
```

`compare` 扫描 0.60 至 8.00 bohr，保留三条总能量曲线、三个右核力分量、FCI 两组态矩阵、RHF 轨道能隙及 FCI 反键自然占据数。读[解离推导](../learning/guide/09-dissociation.md)时可以使用 `compare 8.00` 复算 MP2 失效的例子。这个两组态简化依赖 H₂ 的对称性、电子数和最小基组。

`compare` tabulates three total energies, the corresponding right-nucleus forces, the FCI Hamiltonian entries, the RHF orbital gap and the FCI antibonding occupation for 741 geometries from 0.60 to 8.00 bohr. Use `compare 8.00` with the [dissociation derivation](../learning/guide/09-dissociation_en.md) to investigate MP2 breakdown. The two-configuration reduction relies on the symmetry, electron count and minimal basis of H₂.

`minima` 在 1–2 bohr 内寻找局部势阱，曲率用 0.002 bohr 步长的五点公式。验证程序独立计算 RHF、MP2 和全活性空间 CASCI(2,2) 的能量与解析梯度，逐点比较全部 741 个几何构型。另见[同位素振动](../learning/guide/10-isotopes.md)。

`minima` locates each local bound well between 1 and 2 bohr and computes curvature with a 0.002 bohr five-point stencil. The validation checks all 741 points against independent RHF, MP2 and full-space CASCI(2,2) energies and analytic gradients. See [isotope shifts](../learning/guide/10-isotopes_en.md).

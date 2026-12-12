# 用曲率预测 H₂、HD 与 D₂ 的振动

把 H₂ 中的一个氢换成氘，原子核的电荷不变，原子质量接近翻倍。分子振动会变慢多少？本章先固定势能曲线，再单独改变质量。所有频率都是谐振近似下的计算值。

## 先找力为零的位置

[第四章](04-forces.md)把最低点夹在相邻两个采样点之间。[Rust 求解器](../../gqc-rs/src/lib.rs)在 1 至 2 bohr 内对力做二分，找到成键势阱内的平衡位置 $R_e$。接着在附近用五点差分计算曲率 $k=E''(R_e)$，步长为 0.002 bohr。正曲率说明这是沿键长方向的局部极小值。

$$
E(R)\approx E(R_e)+\frac12 k(R-R_e)^2.
$$

| 方法 | $R_e$ / bohr | $k$ / Hartree bohr⁻² |
|---|---:|---:|
| RHF | 1.34591936 | 0.57293433 |
| MP2 | 1.36767717 | 0.52467820 |
| FCI | 1.38869402 | 0.47709767 |

这三行都用 STO-3G。[独立校验](../../gqc-rs/check_correlation.py)在各自的 $R_e$ 检查解析力，再从相隔 0.0002 bohr 的两处力求斜率，复核曲率。较大的曲率意味着在相同的小位移下有较大的恢复力。

## 从两个质量到一条振动坐标

设 $R=z_B-z_A$，质心固定。两个原子的位移满足 $m_A\delta z_A+m_B\delta z_B=0$ 和 $\delta z_B-\delta z_A=\delta R$。把它们代入动能后，得到

$$
T=\tfrac12\mu\dot R^2,\qquad \mu=\frac{m_A m_B}{m_A+m_B}.
$$

因此在同一势阱里角频率 $\omega=\sqrt{k/\mu}$。原子单位制中 $\hbar=1$，振动量子能量就是 $\omega$ 的数值，零点能为 $\omega/2$ Hartree。用原子质量单位 u 输入时，先把约化质量转换为电子质量的倍数。以下代码用 [NIST 的氢和氘中性原子质量](https://physics.nist.gov/cgi-bin/Compositions/stand_alone.pl?ele=H)和 [CODATA 2022 换算常数](https://physics.nist.gov/cuu/Constants/Table/allascii.txt)。

```python
from math import sqrt

H, D = 1.00782503223, 2.01410177812
electron_mass_u = 5.485799090441e-4
hartree_to_cm = 219474.63136314
k = 0.47709766654
for name, m1, m2 in [("H2", H, H), ("HD", H, D), ("D2", D, D)]:
    mu_u = m1 * m2 / (m1 + m2)
    quantum = sqrt(k * electron_mass_u / mu_u)
    print(name, round(quantum * hartree_to_cm, 2), quantum / 2)
```

FCI/STO-3G 下 H₂、HD、D₂ 分别约为 5001.85、4332.28、3538.20 cm⁻¹。这里用的是指定同位素的原子质量。原生工作台采用元素平均原子量，两边的 H₂ 数值会略有不同。这里也没有加入非谐性、非绝热效应或经验缩放，因此不能把这些数直接当作实测基频或红外峰强。

## 练习

为什么 HD 的频率没有落到 H₂ 的 $1/\sqrt{2}$？动画里哪个原子应当运动得更远？

**解答**　若近似取 $m_D=2m_H$，则 $\mu_{HH}=m_H/2$，$\mu_{HD}=2m_H/3$，所以频率比约为 $\sqrt{3}/2$。质心固定要求轻原子的振幅约为重原子的两倍。两颗氘组成的 D₂ 才接近 H₂ 频率的 $1/\sqrt{2}$。

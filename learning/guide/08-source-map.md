# 沿着一次 H₂ 单点计算读源码

沿用[第一章](01-single-point.md)的中性 H₂，固定核间距 1.40 bohr，只改动一个参数。先猜猜第二次调用会不会仍然计算力，再从 Python 一路追到 C++。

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

## 从 Python 请求追到 C 接口

在 [calculator.py](../../python/generativeqc/calculator.py) 中找到 `Calculator.singlepoint`。它处理上下文锁，再把参数交给 [_calculator_execution.py](../../python/generativeqc/_calculator_execution.py) 中的 `_singlepoint`。后者核对请求的性质，创建原生分子体系，组装方法描述符，然后准备计算。这里只跟踪普通 CPU RHF 单点，不涉及批处理、密度导出或资源预算。

第一次调用分配六个双精度数，逐原子存放三个力分量。第二次传入空指针并把元素个数设为零。对照 [_native.py](../../python/generativeqc/_native.py) 的 `ctypes` 声明与 [C 头文件](../../include/generativeqc/c_api/calculation_batch.h)，可以找到同一对函数。先用 `generativeqc_calculation_prepare` 取得计算句柄，再用 `generativeqc_calculation_execute` 传入句柄和结果描述符。双方对函数参数和内存布局的约定就是这里的二进制接口（ABI）。

## 找到决定是否求力的分支

1. [c_api_calculation.cpp](../../src/api/c_api_calculation.cpp) 的 `execute_calculation` 检查结果描述符。空指针和零长度同时成立时，`omit_forces` 为真。执行计划接收的是它的反值。
2. [hf_method.cpp](../../src/methods/hf_method.cpp) 的 `HfPreparedCalculation::execute_impl` 把 `compute_forces` 写入本次调用的选项副本。[fock_execution.cpp](../../src/scf/fock_execution.cpp) 选中 CPU 路径，[rhf.cpp](../../src/scf/rhf.cpp) 将闭壳层计算交给 `run_rhf_host_plan`。
3. 在 [mean_field_driver.cpp](../../src/scf/solver/mean_field_driver.cpp) 中寻找 `assemble_fock`、`diis.update` 和 `density_from_orbitals`，对照[自洽场迭代](03-scf.md)。`finalize_scf` 给电子能量加上核间排斥能，只有请求力时才调用 `gradient::analytic_forces`。

因此第二次调用跳过了解析力计算。执行成功后，Python 把第一次调用的六个数复制并整形成两行三列，第二次则返回 `None` 作为力字段。

## 科学编译器负责哪一步

读[编译器架构](../../docs/developer/compiler_architecture.md)时，把关注点从某个分子的坐标转到通用数学表达式。`IntegralIR` 表示积分递推，`TensorIR` 表示张量运算，`MethodIR` 组合方法与导数规则。编译器可以在生成源码时处理这些表达式，无需加载原生库或探测 GPU。上面的单点调用使用运行时接口，具体设备和可请求的性质还要看相应实现。

## 练习

如果两个原子的力都反了号，合力仍为零。哪个测试能发现错误？

**解答**　[Python 测试](../../tests/python/test_calculator.py)的 `test_h2_energy_and_force_invariance` 检查能量、执行后端和合力。再读[原生 RHF 测试](../../tests/native/test_rhf.cpp)，它用相邻键长的能量差检查右核受力的方向。[SDK 测试](../../tests/native/test_basis_catalog_sdk.cpp)还逐一对照两个核的 z 分量。这个分支的 [Rust 算例](../../gqc-rs/README.md)可独立复算数值，它没有调用上述原生接口。

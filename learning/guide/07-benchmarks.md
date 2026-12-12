# 如何读懂 GPU 基准测试

“快 9.42 倍”究竟在比较什么？先找到对应的原始数据，再确定计时覆盖了哪些工作，最后看计算误差是否可接受。

## 从一行数据还原加速比

查看 [RTX 5090 汇总表](../../benchmarks/results/paper-hfdft-cold3-20261115/rtx5090/summary.csv)，筛选 `wb97m-v`、`direct`、96 个原子和 `warm`。这组计算同时请求能量与力。表中 `standard` 对应 GenerativeQC。两种程序用时的中位数分别约为 12.6522 秒和 119.1299 秒。

$$
s=\frac{t_{\mathrm{GPU4PySCF}}}{t_{\mathrm{GenerativeQC}}}
=\frac{119.1299}{12.6522}\approx9.42.
$$

这个加速比只属于上述条件。换成较小体系、密度拟合（DF）或首次调用，就得重新查表。Direct 和 DF 的积分处理方式不同，要逐项配对。

## 重算每张卡的中位数

每张卡有 8 种方法、2 种积分处理方式和 4 种原子数，共 64 个组合。每个组合、每种程序分别启动 3 个独立进程。每个进程执行一次冷调用和三次热调用。冷调用包含初始化开销，热调用在同一几何构型下复用准备工作。

一次热调用的代表时间先在单个进程的三次测量中取中位数，再对三个进程的代表时间取中位数。统计各组合的加速比时，仍需先逐个求比值。下面的标准库脚本在仓库根目录读取已存数据。

```python
from csv import DictReader
from pathlib import Path
from statistics import median

for run in ("20261115/rtx5090", "20261120/h100"):
    path = Path(f"benchmarks/results/paper-hfdft-cold3-{run}/summary.csv")
    with path.open(newline="") as stream:
        times = {}
        for row in DictReader(stream):
            key = (row["method"], row["mode"], row["atoms"], row["phase"])
            times.setdefault(key, {})[row["arm"]] = float(row["median_seconds"])
    for phase in ("cold", "warm"):
        ratios = [
            t["gpu4pyscf"] / t["standard"] for k, t in times.items() if k[-1] == phase
        ]
        assert len(ratios) == 64
        print(run, phase, round(median(ratios), 2))
```

| 归档数据 | 冷调用中位加速比 | 热调用中位加速比 |
| --- | ---: | ---: |
| [RTX 5090 · 11 月 15 日](../../benchmarks/results/paper-hfdft-cold3-20261115/README.md) | 2.16× | 2.62× |
| [H100 · 11 月 20 日](../../benchmarks/results/paper-hfdft-cold3-20261120/README.md) | 3.16× | 2.93× |

RTX 5090 和 H100 使用各自记录的源码版本。比较两行倍数，不能推断两张卡在同一版本上的绝对速度。这里复算的是上游归档，未对当前 Fork 重新计时。

## 将精度和速度分开核对

每张卡的两种程序共 $64\times2\times3=384$ 个正式进程，合计 1536 次能量与力计算。两份报告分别记录了 348 个进程通过数值检查，36 个未通过。问题涉及两种程序的 DF-HF 能量近似和三原子 M06-2X 的网格与力误差。计时仍保留这些进程，报告速度时也应同时报告精度限制。

## 练习

为什么不能把一个程序在同一组合下的九次热调用视为九个独立样本？

**解答**　每组三次调用在同一进程里共享已准备的状态。只有三个进程独立启动。可在 [H100 逐进程记录](../../benchmarks/results/paper-hfdft-cold3-20261120/h100/timings.csv)中找到每行的三次热计时，进一步用[离线复核程序](../../benchmarks/paper_hfdft_replay.py)检查原始记录和图中的统计量。

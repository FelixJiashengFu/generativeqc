# Reading GPU benchmarks

What exactly ran 9.42 times faster? Find the original measurements, identify the work inside the timer and check whether the calculated values met the numerical criteria.

## Recover one speedup

Filter the [RTX 5090 summary](../../benchmarks/results/paper-hfdft-cold3-20261115/rtx5090/summary.csv) for `wb97m-v`, `direct`, 96 atoms and `warm`. Both programs computed energy and forces together. The `standard` arm denotes GenerativeQC. The two median times were about 12.6522 and 119.1299 seconds.

$$
s=\frac{t_{\mathrm{GPU4PySCF}}}{t_{\mathrm{GenerativeQC}}}
=\frac{119.1299}{12.6522}\approx9.42.
$$

This ratio applies to that particular case. For a smaller system, density fitting (DF) or a first call, look up the corresponding rows. Direct and DF handle integrals differently, so pair like with like.

## Reproduce the medians for each GPU

Each GPU has 8 methods, 2 integral strategies and 4 atom counts, giving 64 cases. Each program runs in three fresh processes per case. Each process makes one cold call and three warm calls. Cold time includes setup. Warm calls reuse prepared state at the same geometry.

The warm statistic first takes the median of three calls within each process, then the median of the three process medians. To summarize speedups, divide the paired times for each case before aggregating. Run this standard-library example from the repository root.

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

| Archived measurements | Median cold speedup | Median warm speedup |
| --- | ---: | ---: |
| [RTX 5090 · November 15](../../benchmarks/results/paper-hfdft-cold3-20261115/README.md) | 2.16× | 2.62× |
| [H100 · November 20](../../benchmarks/results/paper-hfdft-cold3-20261120/README.md) | 3.16× | 2.93× |

The two GPUs used different recorded source revisions. Comparing the ratios across rows cannot establish absolute hardware speed at a common revision. These numbers summarize the upstream archive. No fresh timing of this fork is implied.

## Check accuracy separately

Each GPU accounts for $64\times2\times3=384$ formal processes across both programs and 1,536 energy-and-force calls. Each report records 348 passing and 36 failing process-level numerical checks. Failures involve the DF-HF energy approximation in both engines and grid or force errors in three-atom M06-2X cases. The timing summaries retain these processes, so report the accuracy limitations alongside the speedups.

## Exercise

Why can't we treat the nine warm calls for one program and case as nine independent observations?

**Answer.** Each group of three calls shares prepared state in one process. Only three processes start independently. Inspect the three warm times per row in the [H100 process records](../../benchmarks/results/paper-hfdft-cold3-20261120/h100/timings.csv). Use the [offline replay tool](../../benchmarks/paper_hfdft_replay.py) to check the original records and plotted statistics.

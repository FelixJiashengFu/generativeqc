"""Package the assembled study site and a Python loopback launcher for local use."""

import argparse
import hashlib
import re
import subprocess
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile

if __package__:
    from .bundle import verify_engine
else:
    from bundle import verify_engine

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "build" / "study"

INSTRUCTIONS = """GenerativeQC · 离线实验室 / Offline laboratory
{revision}

先解压整个文件夹，保留 start.py 与 site-files 的相对位置。
在这个文件夹中打开终端，运行以下命令。需要 Python 3.10 或更高版本。

    python3 start.py

Windows 也可以使用 py start.py。浏览器会打开随机的本地端口。
按 Ctrl+C 退出服务。请勿直接双击 HTML，计算引擎需要本地 HTTP 环境。

常用实验
  1. 在主页改 H₂ 键长，点击“运行 RHF 单点”。
  2. 打开“势能扫描”，把分子换成氨并选择 17 个构型，对比 RHF 和 MP2。
  3. 从“工作台”打开水分子，运行后选 HOMO，导出轨道 Cube。
  4. “解离与振动”页可调两组态耦合，比较 H₂、HD 和 D₂。

教程、实验、基准数据、三维工作台和下载文件可离线访问。
查看 GitHub 源码和论文需要网络。在 Jupyter 里重跑笔记本需要代码仓库与计算依赖。
读取带结果的笔记本无需重新计算。计算记录仅在本页保留，离开前可下载 JSON。
自由编辑的几何保存在当前浏览器来源，端口变化后不会恢复。请及时导出 XYZ。

Extract the entire directory. From that directory, use Python 3.10 or later.

    python3 start.py --en

The launcher serves only site-files on 127.0.0.1 and opens the local page.
Press Ctrl+C to stop it. Opening HTML directly cannot load browser workers.
Reading, scans, calculations, archived measurements and exports work offline.
The linked papers and GitHub code need a network connection. Running notebook
cells also needs a checkout and a configured Python kernel. Save XYZ and
history files before leaving the workbench. Scratch history is tab-local.
Use --no-open for a terminal-only server or --port 8000 for a fixed origin.

Source and build instructions
https://github.com/FelixJiashengFu/generativeqc/tree/{revision}
https://github.com/FelixJiashengFu/generativeqc/blob/{revision}/learning/README.md

GPL-3.0-or-later. See site-files/workbench/LICENSE and THIRD_PARTY_NOTICES.md.
The included browser engine is a single-threaded CPU WebAssembly build.
"""


def package(path: Path) -> None:
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    if not re.fullmatch("[a-f0-9]{40}", revision):
        raise ValueError("Unexpected revision")
    if revision not in (OUT / "index.html").read_text(encoding="utf-8"):
        raise ValueError("Study site is stale. Rebuild before exporting.")
    verify_engine(OUT / "workbench")
    required = (
        "scan.html",
        "scan_en.html",
        "executed-H2-zh.ipynb",
        "executed-H2-en.ipynb",
        "correlation.csv",
        "gpu-cases.csv",
    )
    if not all((OUT / f).is_file() for f in required):
        raise ValueError("First run python learning/build.py --executed --with-engine")
    if path.resolve().is_relative_to(OUT):
        raise ValueError("Keep the archive outside the site directory")
    files = []
    for f in sorted(OUT.rglob("*")):
        if f.is_symlink():
            raise ValueError("Unexpected symbolic link in build")
        if f.is_file() and not any(
            part.startswith(".") for part in f.relative_to(OUT).parts
        ):
            files.append((f, "site-files/" + f.relative_to(OUT).as_posix()))
    prefix = "GenerativeQC/"
    hashes = []
    with ZipFile(path, "x", compression=ZIP_DEFLATED, compresslevel=6) as archive:
        for src, name in [(HERE / "preview.py", "start.py"), *files]:
            data = src.read_bytes()
            archive.writestr(prefix + name, data)
            hashes.append(hashlib.sha256(data).hexdigest() + "  " + name)
        archive.writestr(prefix + "README.txt", INSTRUCTIONS.format(revision=revision))
        archive.writestr(prefix + "SHA256SUMS.txt", "\n".join(hashes) + "\n")
    with ZipFile(path) as archive:
        if archive.testzip() is not None:
            raise ValueError("Corrupt archive")
    print(f"{path} · {len(files)} site files · {path.stat().st_size} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "output",
        type=Path,
        nargs="?",
        default=ROOT / "build" / "GenerativeQC-offline.zip",
    )
    package(parser.parse_args().output)

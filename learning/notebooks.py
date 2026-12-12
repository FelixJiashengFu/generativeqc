"""Convert each language's Markdown to a single, reproducible Jupyter lab."""

import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
GUIDE = ROOT / "learning" / "guide"
GIT = "https://github.com/FelixJiashengFu/generativeqc/blob/master/"
BOOTSTRAP = """import os
import sys
from pathlib import Path

# Start Jupyter in the project directory or any of its children.
here = Path.cwd()
root = next(
    (
        p
        for p in (here, *here.parents)
        if (p / "data/basis_pack.json").is_file() and (p / "learning/guide").is_dir()
    ),
    None,
)
if root is None:
    raise FileNotFoundError(
        "Open this notebook inside the GenerativeQC study checkout."
    )
os.chdir(root)
sys.path.insert(0, str(root / "python"))
"""
CHECKS = {
    "01": """assert result.executed_backend == "cpu_reference"
assert abs(result.forces[1, 2] + 0.028454057162517143) < 2e-8""",
    "02": "assert abs(S - 0.65931821) < 1e-8",
    "03": """assert abs(mf.e_tot + 1.11671432517575) < 2e-10
assert abs(2 * (c @ mf.get_hcore() @ c) + J + mol.energy_nuc() - mf.e_tot) < 2e-10""",
    "05": """assert abs(g * g / D - mp.MP2(mf).run().e_corr) < 2e-10
assert abs(g * g / D + 0.0131578700) < 1e-9""",
    "08": "assert abs(full.energy - energy.energy) < 2e-9",
    "10": "assert abs(quantum * hartree_to_cm - 3538.20) < 0.01",
}


def _rewrite_links(text: str, path: Path) -> str:
    def rewrite(match: re.Match[str]) -> str:
        target, _, anchor = match[1].partition("#")
        if not target or "://" in target:
            return match[0]
        original = (path.parent / target).resolve()
        relative = original.relative_to(ROOT)
        if not original.is_file():
            raise ValueError(f"Missing notebook reference {relative}")
        return (
            "]("
            + GIT
            + quote(relative.as_posix())
            + ("#" + anchor if anchor else "")
            + ")"
        )

    return re.sub(r"\]\(([^)]+)\)", rewrite, text)


def workbook(en: bool) -> dict:
    cells = []

    def add(kind: str, text: str) -> None:
        text = text.strip()
        if not text:
            return
        name = hashlib.sha256(f"{len(cells)}-{text}".encode()).hexdigest()[:14]
        cell = {
            "cell_type": kind,
            "metadata": {},
            "id": name,
            "source": text.splitlines(keepends=True),
        }
        if kind == "code":
            compile(text, name, "exec")
            cell.update(execution_count=None, outputs=[])
        cells.append(cell)

    if en:
        add(
            "markdown",
            """# GenerativeQC · An H₂ laboratory

Run the cells **in order** from a clone of [the study edition](https://github.com/FelixJiashengFu/generativeqc).
Use a Python 3.12 kernel with the CPU library and PySCF installed. See the [setup instructions](https://github.com/FelixJiashengFu/generativeqc/blob/master/learning/README.md).
Chapter 5 reuses the reference from chapter 3. Chapter 7 reads archived GPU data with no GPU required.
When varying inputs, revisit assertions for the original reference geometry.""",
        )
    else:
        add(
            "markdown",
            """# GenerativeQC · 氢分子实验手册

请把这个笔记本放在[学习版仓库](https://github.com/FelixJiashengFu/generativeqc)内，使用装有原生 CPU 库和 PySCF 的 Python 3.12 内核，**从上到下**运行。参见[环境准备](https://github.com/FelixJiashengFu/generativeqc/blob/master/learning/README.md)。
第 5 章会接着使用第 3 章的参考对象。第 7 章读取已有 GPU 测量，不需要显卡。改变输入后，请相应调整针对原构型的数值断言。""",
        )
    add("code", BOOTSTRAP)
    for p in sorted(GUIDE.glob("*.md")):
        if p.stem.endswith("_en") != en:
            continue
        text = p.read_text(encoding="utf-8").replace("# ", f"# {p.stem[:2]} · ", 1)
        for i, block in enumerate(
            re.split(r"`{3}python\n(.*?)`{3}", text, flags=re.DOTALL)
        ):
            if i % 2:
                add("code", block)
            else:
                add("markdown", _rewrite_links(block, p))
        if p.stem[:2] in CHECKS:
            add("code", CHECKS[p.stem[:2]])
    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "display_name": "Python 3",
                "name": "python3",
                "language": "python",
            },
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--check", action="store_true", help="fail if saved sources are out of date"
    )
    parser.add_argument(
        "--execute",
        action="store_true",
        help="run notebooks in separate kernels and write results to build/lessons",
    )
    args = parser.parse_args()
    for en in (False, True):
        name = "H2-" + ("en" if en else "zh") + ".ipynb"
        file = ROOT / "learning" / "notebooks" / name
        doc = workbook(en)
        content = json.dumps(doc, ensure_ascii=False, indent=1) + "\n"
        if args.check or args.execute:
            if file.read_text(encoding="utf-8") != content:
                raise ValueError(f"Rebuild {name} with python learning/notebooks.py")
        else:
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_text(content, encoding="utf-8")
        if args.execute:
            import nbformat
            from nbclient import NotebookClient

            notebook = nbformat.read(file, as_version=4)
            nbformat.validate(notebook)
            target = ROOT / "build" / "lessons" / name
            client = NotebookClient(
                notebook, timeout=180, kernel_name="python3", record_timing=False
            )
            client.execute(cwd=str(ROOT))
            for cell in notebook.cells:
                if cell.cell_type == "code" and (
                    not cell.execution_count
                    or any(o.output_type == "error" for o in cell.outputs)
                ):
                    raise RuntimeError(f"Incomplete cell in {name}")
            target.parent.mkdir(exist_ok=True, parents=True)
            nbformat.write(notebook, target)
        print(
            name,
            sum(c["cell_type"] == "code" for c in doc["cells"]),
            "executable cells",
            "ran" if args.execute else "checked",
        )


if __name__ == "__main__":
    main()

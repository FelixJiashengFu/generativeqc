"""Assemble the study edition from source. Run with python3 learning/build.py."""

from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import shutil
import subprocess
import sys
from html import escape, unescape
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from jinja2 import Environment, FileSystemLoader, StrictUndefined

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from learning.benchmarks import export_cases, load_benchmarks
from learning.physics import build_physics, rust

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "build" / "study"
REPO = "https://github.com/FelixJiashengFu/generativeqc"
GUIDE = HERE / "guide"
SITE = HERE / "site"


def command(*args: str) -> str:
    return subprocess.check_output(args, text=True, encoding="utf-8", cwd=ROOT)


def scan() -> list[list[float]]:
    text = rust("scan")
    data = list(csv.reader(io.StringIO(text)))
    if data[0] != ["r_bohr", "energy_hartree", "force_hartree_per_bohr"]:
        raise ValueError("Unrecognized H2 scan format")
    points = [list(map(float, row)) for row in data[1:]]
    for i, (r, e, f) in zip(range(60, 401), points, strict=True):
        if r != i / 100 or not all(map(math.isfinite, [e, f])):
            raise ValueError(f"Incorrect geometry or nonfinite output at index {i}")
    _, e, f = points[80]
    if abs(e + 1.1167143251757694) > 2e-10 or abs(f + 0.028454057162517143) > 2e-9:
        raise ValueError("H2 differs from the SDK test reference")
    (OUT / "h2.csv").write_text(text, encoding="utf-8")
    return points


def read_outputs(lang: str) -> dict[str, str]:
    """Require each output to come from its matching checked-in source cell."""
    file = f"H2-{lang}.ipynb"
    source = json.loads((HERE / "notebooks" / file).read_bytes())
    executed = json.loads((OUT / ("executed-" + file)).read_bytes())
    results = {}
    counter = 0
    for known, run in zip(source["cells"], executed["cells"], strict=True):
        if not all(run[k] == known[k] for k in ("source", "cell_type", "id")):
            raise ValueError(f"Stale or mismatched lesson {file}")
        if run["cell_type"] != "code":
            continue
        counter += 1
        if run["execution_count"] != counter:
            raise ValueError("Cells must be executed from top to bottom")
        printed = []
        for output in run["outputs"]:
            if output["output_type"] != "stream":
                raise ValueError(
                    f"Unexpected active or erroneous cell output in {file}"
                )
            if output["name"] == "stdout":
                printed.append("".join(output["text"]))
        if printed:
            results["".join(run["source"]).strip()] = "".join(printed).strip()
    return results


def render_article(path: Path, revision: str, outputs: dict[str, str] | None) -> str:
    # Resolve Markdown paths from the article's own directory, including #L anchors.
    def replace(match: re.Match[str]) -> str:
        href = unescape(match[1])
        parts = urlsplit(href)
        if parts.scheme in ("http", "https") or href.startswith("#"):
            return match[0]
        target = (path.parent / unquote(parts.path)).resolve()
        rel = target.relative_to(ROOT)
        if not target.exists():
            raise ValueError(f"{path.name} links to missing {rel}")
        if target.parent == GUIDE and target.suffix == ".md":
            url = target.stem + ".html"
        else:
            kind = "tree" if target.is_dir() else "blob"
            url = f"{REPO}/{kind}/{revision}/{quote(rel.as_posix())}"
        if parts.fragment:
            url += "#" + parts.fragment
        return f'href="{escape(url, quote=True)}"'

    pandoc = shutil.which("pandoc")
    if pandoc is None:
        import pypandoc

        pandoc = pypandoc.get_pandoc_path()
    html = command(
        pandoc,
        "--from=markdown-raw_html-smart",
        "--to=html5",
        "--mathml",
        "--wrap=none",
        "--fail-if-warnings",
        str(path),
    )
    html = re.sub(r'href="([^"]+)"', replace, html)
    # Some Pandoc versions emit bare MathML. Long sums must scroll inside
    # the reader without widening the whole page or clipping a numerator.
    html = re.sub(
        r'<math display="(block|inline)"[^>]*>.*?</math>',
        lambda m: (
            '<span class="math '
            + ("display" if m[1] == "block" else "inline")
            + '">'
            + m[0]
            + "</span>"
        ),
        html,
        flags=re.DOTALL,
    )
    if outputs is not None:
        fragments = re.findall(
            r"`{3}python\n(.*?)`{3}", path.read_text(encoding="utf-8"), re.DOTALL
        )
        blocks = iter(fragments)
        label = (
            "Recorded output · Python"
            if path.stem.endswith("_en")
            else "查看真实运行结果 · Python"
        )

        def result_block(match: re.Match[str]) -> str:
            code = next(blocks).strip()
            text = outputs[code]
            return (
                match[0]
                + '<details class="recorded"><summary>'
                + label
                + "</summary><pre>"
                + escape(text)
                + "</pre></details>"
            )

        html, count = re.subn(
            r'<div class="sourceCode"[^>]*>.*?</pre>\s*</div>',
            result_block,
            html,
            flags=re.DOTALL,
        )
        if count != len(fragments):
            raise ValueError(f"Missing rendered code in {path}")
    return html.replace("<table>", '<div class="scroll"><table>').replace(
        "</table>", "</table></div>"
    )


def render_language(
    templates: Environment,
    en: bool,
    revision: str,
    chapters: list[str],
    points: list[list[float]],
    shell: list[list[float]],
    count: int,
    physics: dict,
    engine_bytes: int,
    executed: bool,
) -> None:
    suffix, other = ("_en", "") if en else ("", "_en")
    entries = []
    for stem in chapters:
        path = GUIDE / f"{stem}{suffix}.md"
        heading = path.read_text(encoding="utf-8").splitlines()[0]
        if not heading.startswith("# "):
            raise ValueError(f"No title in {path}")
        entries.append(
            {
                "title": heading[2:],
                "file": path.stem + ".html",
                "alt": stem + other + ".html",
                "path": path,
            }
        )

    def write(template: str, name: str, alt: str, **kwargs: object) -> None:
        body = templates.get_template(template + ".html").render(
            en=en,
            t=lambda zh, eng: eng if en else zh,
            repo=REPO,
            sha=revision,
            entries=entries,
            home=f"index{suffix}.html",
            alt=alt,
            corr=f"correlation{suffix}.html",
            scan=f"scan{suffix}.html",
            lang="en" if en else "zh",
            notebook="H2-en.ipynb" if en else "H2-zh.ipynb",
            has_engine=bool(engine_bytes),
            engine_size=round(engine_bytes / (1024 * 1024), 1),
            executed=executed,
            **kwargs,
        )
        (OUT / name).write_text(body, encoding="utf-8")

    write(
        "home",
        f"index{suffix}.html",
        f"index{other}.html",
        shell=shell,
        points=points,
        count=count,
    )
    write(
        "correlation",
        f"correlation{suffix}.html",
        f"correlation{other}.html",
        physics=physics,
    )
    if engine_bytes:
        write("scan", f"scan{suffix}.html", f"scan{other}.html")
    outputs = read_outputs("en" if en else "zh") if executed else None
    for i, item in enumerate(entries):
        write(
            "article",
            item["file"],
            item["alt"],
            current=i,
            article=render_article(item["path"], revision, outputs),
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--with-engine", action="store_true", help="Install and verify build/workbench"
    )
    parser.add_argument(
        "--executed",
        action="store_true",
        help="Include the executed notebooks from build/lessons",
    )
    args = parser.parse_args()
    revision = command("git", "rev-parse", "HEAD").strip()
    files = command("git", "ls-files", "-z").rstrip("\0").split("\0")
    if (OUT / "index.html").exists() and (OUT / ".nojekyll").exists():
        shutil.rmtree(OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / ".nojekyll").touch()
    (OUT / "assets").mkdir(exist_ok=True)
    for name in (
        "generativeqc-icon.svg",
        "paper-hfdft-cold3-rtx5090.svg",
        "paper-hfdft-cold3-20261120-h100.svg",
    ):
        shutil.copyfile(ROOT / "assets" / name, OUT / "assets" / name)
    for ext in ["css", "js", "mjs"]:
        for src in SITE.glob("*." + ext):
            shutil.copyfile(src, OUT / src.name)
    cohorts = load_benchmarks()
    export_cases(cohorts, OUT / "gpu-cases.csv")
    for name, obj in [("files", files), ("benchmarks", cohorts)]:
        (OUT / f"{name}.json").write_text(
            json.dumps(obj, ensure_ascii=False, allow_nan=False), encoding="utf-8"
        )
    basis = json.loads((ROOT / "data/basis_pack.json").read_text(encoding="utf-8"))
    h = basis["bases"]["sto-3g"]["elements"]["1"][0]
    shell = [
        [float(a), float(d)]
        for a, d in zip(h["exponents"], h["coefficients"], strict=True)
    ]
    points = scan()
    physics = build_physics(OUT, points)
    for lang in ("zh", "en"):
        book = f"H2-{lang}.ipynb"
        shutil.copyfile(HERE / "notebooks" / book, OUT / book)
        if args.executed:
            shutil.copyfile(
                ROOT / "build" / "lessons" / book, OUT / ("executed-" + book)
            )
    engine_bytes = 0
    if args.with_engine:
        from learning.bundle import install_engine

        engine_bytes = install_engine(
            ROOT / "build" / "workbench", OUT / "workbench", revision
        )
    templates = Environment(
        loader=FileSystemLoader(SITE),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    chapters = sorted(p.stem for p in GUIDE.glob("*.md") if not p.stem.endswith("_en"))
    if len(chapters) != 10 or len(list(GUIDE.glob("*.md"))) != 20:
        raise ValueError("Expected ten pairs of guide chapters")
    for en in (False, True):
        render_language(
            templates,
            en,
            revision,
            chapters,
            points,
            shell,
            len(files),
            physics,
            engine_bytes,
            args.executed,
        )
    print(
        f"Built {len(chapters) * 2 + 4 + 2 * bool(engine_bytes)} pages, {len(files)} paths and {len(physics['rows'])} geometries in {OUT}"
    )


if __name__ == "__main__":
    main()

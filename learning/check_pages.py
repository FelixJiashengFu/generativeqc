"""Validate the generated study site offline and its scientific inputs."""

import csv
import json
import math
import re
import subprocess
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from learning.benchmarks import load_benchmarks
from learning.physics import read_curve

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT = ROOT / "build" / "study"
REPO = "https://github.com/FelixJiashengFu/generativeqc"
LANGS = {"": "zh-Hans", "_en": "en"}


def git(*args: str) -> str:
    return subprocess.check_output(["git", *args], cwd=ROOT, encoding="utf-8")


class Page(HTMLParser):
    def __init__(self, path: Path) -> None:
        super().__init__()
        self.lang = ""
        self.ids: dict[str, dict[str, str]] = {}
        self.links: list[str] = []
        self.math_count = 0
        self.samples = ""
        self.in_samples = False
        self.name = path.name
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = {k: v or "" for k, v in attrs}
        if tag == "html":
            self.lang = data["lang"]
        if tag == "math":
            if data.get("xmlns") != "http://www.w3.org/1998/Math/MathML":
                raise ValueError(f"{self.name} has invalid MathML")
            self.math_count += 1
        if "id" in data:
            key = data["id"]
            if not key or key in self.ids:
                raise ValueError(f"{self.name} has an empty or repeated ID {key!r}")
            self.ids[key] = data
        if tag == "script":
            self.in_samples = data.get("id") == "samples"
        self.links.extend(data[k] for k in ("href", "src") if k in data)

    def handle_endtag(self, tag: str) -> None:
        if tag == "script":
            self.in_samples = False

    def handle_data(self, data: str) -> None:
        if self.in_samples:
            self.samples += data


def check_link(
    page: Page, href: str, pages: dict[str, Page], revision: str, files: set[str]
) -> bool:
    """Verify local and repository targets, skipping unrelated websites."""
    url = urlsplit(href)
    path, anchor = unquote(url.path), unquote(url.fragment)
    if href.startswith((REPO + "/tree/", REPO + "/blob/")):
        kind, ref, *rest = path.split("/")[3:]
        name = "/".join(rest)
        if ref not in (revision, "master"):
            raise ValueError(f"{page.name} references an unexpected revision in {href}")
        if kind == "tree":
            if name and not any(f.startswith(name.rstrip("/") + "/") for f in files):
                raise ValueError(f"{page.name} references missing directory {href}")
        elif name not in files or not (ROOT / name).is_file():
            raise ValueError(f"{page.name} references missing source {href}")
        elif anchor.startswith("L"):
            span = re.fullmatch(r"L(\d+)(?:-L(\d+))?", anchor)
            lines = len((ROOT / name).read_bytes().splitlines())
            if not span or not 1 <= int(span[1]) <= int(span[2] or span[1]) <= lines:
                raise ValueError(f"{page.name} references invalid line range {href}")
        return True
    if url.scheme or url.netloc:
        return False
    target = (OUT / (path or page.name)).resolve()
    if not href or not target.is_relative_to(OUT) or not target.is_file():
        raise ValueError(f"{page.name} references missing local target {href!r}")
    if anchor and (target.name not in pages or anchor not in pages[target.name].ids):
        raise ValueError(f"{page.name} references missing anchor {href}")
    return True


def check_scan() -> list[list[float]]:
    with (OUT / "h2.csv").open(encoding="utf-8", newline="") as stream:
        reader = csv.reader(stream)
        if next(reader) != ["r_bohr", "energy_hartree", "force_hartree_per_bohr"]:
            raise ValueError("Incorrect h2.csv column names")
        scan = [list(map(float, row)) for row in reader]
    if len(scan) != 341:
        raise ValueError(f"Expected 341 geometries in h2.csv, found {len(scan)}")
    for i, (r, e, f) in enumerate(scan, start=60):
        if r != i / 100 or not math.isfinite(e) or not math.isfinite(f):
            raise ValueError(f"Missing or invalid scan data at {i / 100} bohr")
    return scan


def check_translation(page: Page, stem: str, suffix: str) -> None:
    other = "" if suffix else "_en"
    switch = page.ids["language"]
    if (
        page.lang != LANGS[suffix]
        or switch["lang"] != LANGS[other]
        or switch["href"] != f"{stem}{other}.html"
    ):
        raise ValueError(f"Incorrect language or translation link in {page.name}")
    if stem not in ("index", "correlation", "scan"):
        source = (HERE / "guide" / f"{stem}{suffix}.md").read_text(encoding="utf-8")
        # Guide formulas use paired $ or $$ delimiters outside backtick code.
        prose = re.sub(r"```.*?```|`[^`]*`", "", source, flags=re.DOTALL)
        marks = re.findall(r"(?<!\\)\$\$?", prose)
        if len(marks) != 2 * page.math_count:
            raise ValueError(f"MathML count differs from Markdown in {page.name}")


def main() -> None:
    chapters = {
        p.stem for p in (HERE / "guide").glob("*.md") if not p.stem.endswith("_en")
    }
    stems = chapters | {"index", "correlation"}
    has_engine = (OUT / "workbench/engine-manifest.json").is_file()
    if has_engine:
        from learning.bundle import verify_engine

        verify_engine(OUT / "workbench")
        stems.add("scan")
    pages = {p.name: Page(p) for p in OUT.glob("*.html")}
    expected = {f"{stem}{suffix}.html" for stem in stems for suffix in LANGS}
    if len(pages) != 24 + 2 * has_engine or pages.keys() != expected:
        raise ValueError(
            f"Unexpected bilingual page set, mismatch {pages.keys() ^ expected}"
        )
    revision = git("rev-parse", "HEAD").strip()
    paths = json.loads((OUT / "files.json").read_bytes())
    if paths != git("ls-files", "-z").rstrip("\0").split("\0"):
        raise ValueError("files.json differs from the tracked paths. Rebuild the site.")
    files = set(paths)
    scan = check_scan()
    read_curve((OUT / "correlation.csv").read_text(encoding="utf-8"))
    if json.loads((OUT / "benchmarks.json").read_bytes()) != load_benchmarks():
        raise ValueError("Benchmark data differ from the archived GPU measurements")
    for suffix in LANGS:
        home = pages[f"index{suffix}.html"]
        if json.loads(home.samples)["points"] != scan:
            raise ValueError(f"{home.name} embeds different data from h2.csv")
        if home.ids["files"]["data-url"] != f"{REPO}/blob/{revision}/":
            raise ValueError(f"{home.name} uses the wrong file inventory revision")
        required = expected - ({"scan.html"} if suffix else {"scan_en.html"})
        if not required.issubset(home.links + [home.name]):
            raise ValueError(f"{home.name} does not link all bilingual pages")
        for stem in stems:
            check_translation(pages[f"{stem}{suffix}.html"], stem, suffix)
    targets = 0
    for page in pages.values():
        for href in page.links:
            if check_link(page, href, pages, revision, files):
                targets += 1
    print(
        f"Verified {len(pages)} pages, {targets} local and repository links, "
        f"{sum(p.math_count for p in pages.values())} MathML formulas, "
        f"{len(files)} tracked paths, 741 geometries and both GPU datasets."
    )


if __name__ == "__main__":
    main()

"""Exercise the real static site in an isolated Chrome profile.

Run from the repository root with a packaged study site. Defaults to serving a
temporary loopback origin and supports an explicit Pages URL for release QA.
"""

import argparse
import csv
import io
import json
import math
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import Page, expect, sync_playwright

if __package__:
    from .preview import serve
    from .verify_scans import verify_export
else:
    from preview import serve
    from verify_scans import verify_export

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "study"
PAGE_URL = "https://felixjiashengfu.github.io/generativeqc/"


def check_widths(
    page: Page, widths: tuple[int, ...] = (320, 390, 768, 1024, 1440)
) -> None:
    for width in widths:
        page.set_viewport_size({"width": width, "height": 960})
        overflow = page.evaluate(
            "document.documentElement.scrollWidth-window.innerWidth"
        )
        if overflow > 1:
            raise AssertionError(f"{page.url} overflows {width}px by {overflow}px")


def download(page: Page, selector: str) -> str:
    with page.expect_download() as event:
        page.locator(selector).click()
    file = event.value
    if file.failure():
        raise AssertionError(f"Download failed: {file.failure()}")
    return file.path().read_text(encoding="utf-8")


def check_home(page: Page, base: str, en: bool, revision: str) -> None:
    el = page.locator
    page.goto(base + ("index_en.html" if en else ""))
    expect(el("footer a").first).to_have_text(revision[:8])
    expect(el("#overlap")).to_have_text("S = 0.65932")
    expect(el("#energy")).to_have_text("-1.11671433")
    el("#anti").press("Enter")
    expect(el("#state")).to_contain_text("empty" if en else "空轨道")
    el("#lowest").click()
    expect(el("#r")).to_have_text("1.35 bohr")
    el("#distance").press("ArrowRight")
    expect(el("#r")).to_have_text("1.36 bohr")
    el("[data-r='140']").click()
    el("#run-live").click()
    expect(el("#native-results")).to_be_visible(timeout=100000)
    assert el("#live-status").get_attribute("data-error") == "false"
    assert float(el("#delta-e").inner_text()) <= 2e-9
    assert float(el("#delta-f").inner_text()) <= 2e-8
    el("[data-r='300']").click()
    expect(el("#native-results")).to_be_hidden()
    el("#run-live").click()
    expect(el("#native-results")).to_be_visible()
    assert el("#live-status").get_attribute("data-error") == "false"
    expect(el("#bench-controls")).to_be_enabled()
    expect(el("#bench-warm-ratio")).to_have_text("9.42×")
    el("#bench-gpu").select_option("h100")
    expect(el("#bench-warm-ratio")).to_have_text("2.95×")
    el("#bench-method").select_option("hf")
    el("#bench-mode").select_option("df")
    expect(el("#bench-alert")).to_be_visible()
    el("#bench-details summary").click()
    expect(el("#bench-errors button.error-high")).to_have_count(2)
    el("#bench-errors button").first.click()
    expect(el("#bench-errors p")).to_contain_text("GenerativeQC")
    el("#bench-map summary").click()
    expect(el("#bench-matrices button")).to_have_count(64)
    expect(el("#bench-matrices button.error-high")).to_have_count(6)
    el("#bench-phase").select_option("cold")
    expect(el("#bench-qualified-median")).to_contain_text("58 / 64")
    check_widths(page)
    rows = list(csv.DictReader(io.StringIO(download(page, "#bench-export"))))
    assert len(rows) == 128 and sum(int(r["passed_of_6"]) for r in rows) == 696
    el("#bench-matrices button").first.click()
    expect(el("#bench-good")).to_be_visible()
    el("#code").scroll_into_view_if_needed()
    el("#files summary").filter(has_text="gqc-rs/").first.click()
    expect(el("#files a").filter(has_text="Cargo.toml")).to_be_visible()
    el("#search").fill("gqc-rs/check_correlation.py")
    expect(el("#files a")).to_have_count(1)
    assert "/blob/" + revision + "/" in el("#files a").first.get_attribute("href")
    el("#search").fill("not-a-file-that-exists-0123")
    expect(el("#files a")).to_have_count(0)
    expect(el("#files")).not_to_be_empty()
    for book in ("H2-", "executed-H2-"):
        ending = "en" if en else "zh"
        doc = json.loads(download(page, f'a[href="{book}{ending}.ipynb"]'))
        code = [c for c in doc["cells"] if c["cell_type"] == "code"]
        assert len(code) >= 18
        assert all(
            not any(o["output_type"] == "error" for o in c["outputs"]) for c in code
        )
        assert all(
            (c["execution_count"] is not None) == book.startswith("executed")
            for c in code
        )
    el("#compare-link").click()
    expect(el("#compare-r")).to_have_text("3.00 bohr")
    print("Home, WASM, downloads, source tree and accuracy records OK", en, flush=True)


def check_comparison(page: Page) -> None:
    el = page.locator
    el("[data-choose='800']").first.click()
    expect(el("#occ-u")).to_have_text("0.99483")
    assert float(el("#e-1").inner_text()) < float(el("#e-2").inner_text())
    assert float(el("#f-1").inner_text()) > 0 > float(el("#f-2").inner_text())
    el("[data-mix='0']").click()
    expect(el("#occ-u")).to_have_text("0.00000")
    el("[data-mix='100']").click()
    expect(el("#occ-u")).to_have_text("0.99483")
    el("[data-mode='difference']").click()
    el("#well-zoom").check()
    expect(el("#compare-r")).to_have_text("1.40 bohr")
    el("[data-mode='force']").click()
    expect(el("#y-label")).to_contain_text("F")
    el("#compare-distance").press("ArrowRight")
    el("#language").click()
    expect(el("#compare-r")).to_have_text("1.41 bohr")
    expect(el("#well-zoom")).to_be_checked()
    check_widths(page)
    for index, expected in enumerate(("5481.24", "5245.33", "5001.85")):
        el(f'[data-well="{index}"]').click()
        expect(el(".wavenumber").first).to_contain_text(expected)
    el("#play-vib").click()
    p = el(".oscillator").nth(1).locator(".nucleus")
    page.wait_for_function("""() => {
        const a=document.querySelectorAll('.oscillator')[1].querySelectorAll('.nucleus');
        return Math.abs(a[0].transform.baseVal[0].matrix.e - 77.85)>3;
    }""")
    el("#play-vib").click()
    expect(el("#play-vib")).to_have_attribute("aria-pressed", "false")
    pos = p.evaluate_all("items => items.map(n=>n.transform.baseVal[0].matrix.e)")
    assert abs((pos[0] - 200) * 1.00782503223 + (pos[1] - 200) * 2.01410177812) < 1e-4
    print(
        "Correlated curves, language switch, mixing and HD center of mass OK",
        flush=True,
    )


def check_scans(page: Page, base: str, revision: str) -> None:
    el = page.locator
    page.goto(base + "scan.html")
    expect(el(".geo-view")).to_have_attribute("role", "group")
    el(".geo-view").press("ArrowRight")
    el("#scan-start").fill("150")
    expect(el("#scan-run")).to_be_disabled()
    el("#scan-start").fill("75")
    expect(el("#scan-run")).to_be_enabled()
    el("#scan-run").click()
    el("#scan-stop").click()
    expect(el("#scan-output")).to_be_hidden()
    for path in ("water", "umbrella", "hydrogen"):
        el("#scan-path").select_option(path)
        el("#scan-run").click()
        expect(el("#scan-output")).to_be_visible(timeout=120000)
        expect(el("#scan-table tbody tr")).to_have_count(9)
        raw = download(page, "#save-scan")
        assert revision in raw
        xyz = download(page, "#save-frames")
        errors = verify_export(path, raw, xyz)
        print(
            "54-point scan suite", path, "PySCF max |ΔE| in Hartree", errors, flush=True
        )
        check_widths(page)
    page.goto(base + "scan_en.html")
    el("#scan-method").select_option("pbe-rks")
    el("#scan-compare").select_option("")
    el("#scan-count").select_option("5")
    el("#scan-run").click()
    expect(el("#scan-output")).to_be_visible(timeout=120000)
    el("#scan-table tbody tr").nth(2).locator("button").click()
    e = float(el("#scan-table tbody tr").nth(2).locator("td").nth(1).inner_text())
    el("#inspect-one").click()
    expect(el("#engine")).to_have_attribute(
        "data-state", re.compile("^(ready|error)$"), timeout=90000
    )
    if el("#engine").get_attribute("data-state") != "ready":
        raise AssertionError(el("#job-status").inner_text())
    expect(el("#method")).to_have_value("pbe")
    el("#quick-run").click()
    expect(el("#metrics strong")).to_have_count(3)
    assert math.isclose(
        float(el("#metrics strong").first.inner_text()), e, abs_tol=2e-8, rel_tol=0
    )
    print("Geometry transfer with PBE and energy replay OK", flush=True)


def check_engine(page: Page, base: str) -> None:
    el = page.locator
    for sample, expected in (
        ("h2", -1.116714325),
        ("water", -74.96302314),
        ("oh", -74.36266922),
        ("normal", -1.117505885),
    ):
        page.goto(base + "workbench/index.html?lang=en&sample=" + sample + "&r=1.4")
        expect(el("#engine")).to_have_attribute(
            "data-state", re.compile("^(ready|error)$"), timeout=90000
        )
        if el("#engine").get_attribute("data-state") != "ready":
            raise AssertionError(el("#job-status").inner_text())
        expect(el("#multiplicity")).to_have_value("2" if sample == "oh" else "1")
        action = "#quick-optimize" if sample == "normal" else "#quick-run"
        el(action).click()
        expect(el("#metrics strong")).to_have_count(3, timeout=60000)
        assert abs(float(el("#metrics strong").first.inner_text()) - expected) < 2e-6
        expect(el("#study-history")).to_be_visible()
        for field in ["#forces", "#job-log", "#vibration-thermo", ".summary-table"]:
            expect(el(field)).to_have_attribute("tabindex", "0")
        if sample == "h2":
            el(".orbital-choice").first.click()
            expect(el("#download-cube")).to_be_visible(timeout=20000)
            assert "HOMO" in download(page, "#download-cube")[:260]
        elif sample == "water":
            el("#method").select_option("pbe")
            el("#quick-run").click()
            expect(el("#metrics strong")).to_have_count(3, timeout=60000)
            el("#study-history summary").click()
            rows = json.loads(download(page, "#save-study-history"))["jobs"]
            assert len(rows) == 2 and [r["method"] for r in rows] == ["rhf", "pbe-rks"]
            assert abs(rows[1]["energy"] + 75.2255667) < 1e-4
        elif sample == "normal":
            modes = el("#vibration-mode option")
            expect(modes).to_have_count(1)
            assert (
                5470
                < float(re.search(r"(\d+\.\d+)", modes.first.inner_text())[1])
                < 5490
            )
            expect(el("#vibration-thermo")).to_be_visible()
        check_widths(page)
    print(
        "Four native lessons, JSON history, MO Cube and harmonic optimization OK",
        flush=True,
    )


def run(base: str, webgl: bool) -> None:
    revision = subprocess.check_output(
        ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True
    ).strip()
    problems = []
    with sync_playwright() as pw:
        chrome = shutil.which("google-chrome")
        config = {"executable_path": chrome} if chrome else {"channel": "chrome"}
        browser = pw.chromium.launch(
            **config,
            headless=True,
            args=[] if webgl else ["--disable-webgl", "--disable-gpu"],
        )
        p = browser.new_page(viewport={"width": 1280, "height": 960})
        p.set_default_timeout(30000)
        expect.set_options(timeout=12000)
        p.on("pageerror", lambda err: problems.append(str(err)))
        p.on(
            "requestfailed",
            lambda r: (
                print("Request failed", r.url, r.failure, flush=True)
                if "ERR_ABORTED" not in str(r.failure)
                else None
            ),
        )
        p.on(
            "console",
            lambda msg: problems.append(msg.text) if msg.type == "error" else None,
        )
        p.on(
            "response",
            lambda r: (
                problems.append(f"{r.status} {r.url}") if r.status >= 400 else None
            ),
        )
        p.on(
            "request",
            lambda r: (
                problems.append(f"External request {r.url}")
                if urlsplit(r.url).scheme in ("http", "https")
                and not r.url.startswith(base)
                else None
            ),
        )
        for en in (False, True):
            check_home(p, base, en, revision)
            check_comparison(p)
        check_scans(p, base, revision)
        check_engine(p, base)
        for source in sorted((ROOT / "learning" / "guide").glob("*.md")):
            p.goto(base + source.stem + ".html")
            expect(p.locator("article h1")).to_have_count(1)
            expect(p.locator("article .recorded").first).to_be_visible()
            for result in p.locator("article .recorded").all():
                result.locator("summary").click()
                expect(result.locator("pre")).to_be_visible()
            p.locator("article .solution summary").click()
            expect(p.locator("article .solution p")).to_be_visible()
            p.set_viewport_size({"width": 320, "height": 900})
            p.evaluate(
                "()=>new Promise(resolve=>requestAnimationFrame(()=>requestAnimationFrame(resolve)))"
            )
            unreachable = p.locator(
                "article pre,article .scroll,article .math"
            ).evaluate_all(
                "nodes=>nodes.filter(n=>n.scrollWidth>n.clientWidth+1 && n.tabIndex<0).length"
            )
            assert unreachable == 0, source.name
            check_widths(p)
        browser.close()
        if problems:
            raise AssertionError(problems[:10])
    print(
        "Both languages, 20 article pages, responsive widths and network scope OK",
        flush=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--public", action="store_true")
    parser.add_argument("--webgl", action="store_true")
    cli = parser.parse_args()
    if cli.public:
        run(PAGE_URL, cli.webgl)
    else:
        with serve(OUT) as local:
            run(local, cli.webgl)

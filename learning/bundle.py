"""Verify the single-threaded workbench and add the study entry points."""

import base64
import hashlib
import json
import re
import shutil
import zlib
from pathlib import Path

SITE = Path(__file__).parent / "workbench"


def verify_engine(root: Path) -> int:
    """Check all package members and stream the decoded length before publishing."""
    info = json.loads((root / "engine-manifest.json").read_bytes())
    version = info["version"]
    if (
        info["schema"] != 1
        or info["encoding"] != "gzip"
        or not re.fullmatch("[0-9a-f]{64}", version)
        or info["glue"] != f"engine/{version}/generativeqc_web.mjs"
        or not 1 <= len(info["parts"]) <= 64
        or not 8 <= info["decodedBytes"] <= 512 * 1024**2
    ):
        raise ValueError("Invalid study engine manifest")
    digest = hashlib.sha256()
    length = 0
    total = 0
    decoder = zlib.decompressobj(16 + zlib.MAX_WBITS)
    for i, part in enumerate(info["parts"]):
        piece = (root / "engine" / version / f"part-{i:02d}").read_bytes()
        expected = "sha256-" + base64.b64encode(hashlib.sha256(piece).digest()).decode(
            "ascii"
        )
        if not (
            0 < len(piece) == part["bytes"] <= 16 * 1024**2
            and part["integrity"] == expected
        ):
            raise ValueError(f"Engine shard {i} failed integrity check")
        total += len(piece)
        digest.update(piece)
        remaining = piece
        while remaining:
            chunk = decoder.decompress(remaining, max_length=1 << 20)
            if length == 0 and not chunk.startswith(b"\0asm\1\0\0\0"):
                raise ValueError("Not a WebAssembly module")
            length += len(chunk)
            if length > info["decodedBytes"] or decoder.unused_data:
                raise ValueError("Unexpected trailing engine bytes")
            remaining = decoder.unconsumed_tail
    digest.update(b"\x00glue\x00")
    digest.update((root / info["glue"]).read_bytes())
    if (
        digest.hexdigest() != version
        or length != info["decodedBytes"]
        or not decoder.eof
    ):
        raise ValueError("WASM/glue version or size mismatch")
    for name in (
        "app.mjs",
        "index.html",
        "worker.mjs",
        "engine.mjs",
        "LICENSE",
        "THIRD_PARTY_NOTICES.md",
        "basis-data/LICENSE",
        "openchemlib-9.21.0/LICENSE",
        "eigen/COPYING.MPL2",
    ):
        if not (root / name).is_file():
            raise ValueError(f"Missing distribution file {name}")
    return total


def install_engine(source: Path, target: Path, revision: str) -> int:
    size = verify_engine(source)
    if any(p.is_symlink() for p in source.rglob("*")):
        raise ValueError("The workbench distribution must be self-contained")
    shutil.copytree(source, target)
    for asset in ("lesson.css", "lesson.mjs", "history.mjs"):
        shutil.copyfile(SITE / asset, target / asset)

    # Add the optional lesson at the editor's initialization boundary. No changes
    # to the native worker, code generators, geometry parser or numerical paths.
    app = target / "app.mjs"
    text = app.read_text(encoding="utf-8")
    edits = {
        'const sessionKey = "gqc.web.session.v1";': 'const sessionKey = "gqc.study.workbench.v1";',
        'const langKey = "gqc.web.lang";': 'const langKey = "gqc.study.language";',
        "function persistSession() {": "function persistSession() {\n  if (lesson) return;",
        "const savedLang = readStorage(langKey);": "const savedLang = requestedLanguage || readStorage(langKey);",
        "const savedSession = readStorage(sessionKey);": "const savedSession = lesson ? JSON.stringify(lesson) : readStorage(sessionKey);",
        "if (!restored) xyz.value = presets.water;": "if (!restored) xyz.value = presets.water;\nif (lesson) { checkbox.checked=true; vibrationToggle.checked=lesson.vibrations; }",
    }
    edits['    recordLog(job, started, "Converged", result);'] = (
        '    recordLog(job, started, "Converged", result);\n    recordLesson(job,result);'
    )
    edits["updateGeometry(); editorMode(); initialize();"] = (
        "updateGeometry(); editorMode(); initialize();\n"
        "if (lesson) view.studyPose(lesson.yaw,lesson.zoom);"
    )
    viewer = target / "molecule.mjs"
    original = viewer.read_text(encoding="utf-8")
    boundary = "    holdFit() { retainFrame = true; },"
    if original.count(boundary) != 1:
        raise ValueError("Review study camera hook after upstream viewer changes")
    viewer.write_text(
        original.replace(
            boundary,
            boundary
            + """
    studyPose(angle, factor) {
      yaw = angle; pitch = -.22; zoom = factor; draw();
    },""",
        ),
        encoding="utf-8",
    )
    for before, after in edits.items():
        if text.count(before) != 1:
            raise ValueError(f"Recheck upstream workbench initialization at {before}")
        text = text.replace(before, after)
    prefix = 'import {lesson, requestedLanguage} from "./lesson.mjs";\n'
    prefix += 'import {recordLesson} from "./history.mjs";\n'
    app.write_text(prefix + text, encoding="utf-8")
    page = target / "index.html"
    html = page.read_text(encoding="utf-8")
    if html.count('<div class="workspace">') != 1:
        raise ValueError("Missing workbench insertion point")
    html = html.replace(
        "</head>",
        '<link rel="icon" href="../assets/generativeqc-icon.svg"><link rel="stylesheet" href="lesson.css"></head>',
    )
    html = html.replace(
        '<div class="workspace">',
        '<section id="tutorial" data-revision="'
        + revision
        + '"></section>\n    <div class="workspace">',
    )
    page.write_text(html, encoding="utf-8")
    return size

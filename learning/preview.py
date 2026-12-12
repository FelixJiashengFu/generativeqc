"""Serve the packaged study website on loopback. Requires Python 3.10+."""

import argparse
import threading
import webbrowser
from collections.abc import Iterator
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import ClassVar


class StaticPage(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    extensions_map: ClassVar[dict[str, str]] = {
        **SimpleHTTPRequestHandler.extensions_map,
        ".mjs": "text/javascript",
        ".js": "text/javascript",
        ".wasm": "application/wasm",
        ".ipynb": "application/x-ipynb+json",
    }

    def log_message(self, format: str, *args: object) -> None:
        if args and len(args) > 1 and str(args[1]).startswith(("4", "5")):
            super().log_message(format, *args)


class StudyServer(ThreadingHTTPServer):
    # More than a dozen module requests can arrive in a single browser burst.
    request_queue_size = 128


@contextmanager
def serve(output: Path, port: int = 0) -> Iterator[str]:
    if not (output / "index.html").is_file():
        raise FileNotFoundError("Build or extract the study site before launching it.")
    server = StudyServer(
        ("127.0.0.1", port), partial(StaticPage, directory=str(output))
    )
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}/"
    finally:
        server.shutdown()
        server.server_close()
        thread.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=0)
    parser.add_argument("--no-open", action="store_true")
    parser.add_argument("--en", action="store_true")
    args = parser.parse_args()
    folder = Path(__file__).resolve().parent
    site = folder / "site-files"
    if not site.is_dir():
        site = folder.parent / "build" / "study"
    with serve(site, args.port) as url:
        address = url + ("index_en.html" if args.en else "")
        print(
            f"GenerativeQC  {address}\n按 Ctrl+C 停止预览 / Ctrl+C to stop", flush=True
        )
        if not args.no_open:
            webbrowser.open(address)
        try:
            threading.Event().wait()
        except KeyboardInterrupt:
            pass

"""A local server for looking at room packages in the viewer, without Django.

    python demo/serve.py [--port 8800]

Serves the repository root, plus the real packages (kept outside git) at
/packages/. They come from the folder in ROOM_PACKAGES_SOURCE, or else
~/MemoryRoom/sprint/packages. Then open, for example:

    http://127.0.0.1:8800/static/roomviewer/dev.html?pkg=/demo/sample-package/
    http://127.0.0.1:8800/static/roomviewer/dev.html?pkg=/packages/<package_id>/

It listens on 127.0.0.1 only (the real packages show the inside of a room),
sends no-cache headers so a reload always shows the latest files, and serves
.glb and .mjs with the right types. Standard library only.
"""
import argparse
import http.server
import os
import posixpath
import urllib.parse
from functools import partial
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def packages_folder():
    env = os.environ.get("ROOM_PACKAGES_SOURCE")
    return Path(env).expanduser() if env else Path.home() / "MemoryRoom" / "sprint" / "packages"


class Handler(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map,
                      ".glb": "model/gltf-binary", ".gltf": "model/gltf+json",
                      ".js": "text/javascript", ".mjs": "text/javascript",
                      ".json": "application/json", ".wasm": "application/wasm"}

    def __init__(self, *args, packages=None, **kwargs):
        self.packages = packages
        super().__init__(*args, directory=str(REPO), **kwargs)

    def translate_path(self, path):
        path = urllib.parse.unquote(urllib.parse.urlsplit(path).path)
        if path == "/packages" or path.startswith("/packages/"):
            rest = posixpath.normpath(path[len("/packages"):] or "/").lstrip("/")
            if rest.startswith(".."):
                return str(self.packages / "__refused__")
            return str(self.packages / rest) if rest not in ("", ".") else str(self.packages)
        return super().translate_path(path)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--port", type=int, default=8800)
    args = ap.parse_args()
    packages = packages_folder()
    handler = partial(Handler, packages=packages)
    with http.server.ThreadingHTTPServer(("127.0.0.1", args.port), handler) as httpd:
        print(f"Serving {REPO} at http://127.0.0.1:{args.port}/")
        print(f"Real packages ({'found' if packages.is_dir() else 'missing'}): {packages} at /packages/")
        print(f"Sample: http://127.0.0.1:{args.port}/static/roomviewer/dev.html?pkg=/demo/sample-package/")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()

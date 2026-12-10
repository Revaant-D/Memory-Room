"""Serve the private December comparison over loopback on lane S's port."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import mimetypes
import shutil

HERE=Path(__file__).resolve().parent
EXP=Path.home()/"MemoryRoom/experiments"
DATA=EXP/"SplatRoom"
STATIC=HERE.parents[2]/"static"
ROOM=EXP/"X1/packages/capture-1210a-v2f/painted/x1v2-capture-1210a"


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path=urlsplit(self.path).path
        single={"/":HERE/"dev.html","/viewer.js":HERE/"viewer.js","/manifest.json":DATA/"manifest.json",
                "/spark.js":DATA/"vendor/package/dist/spark.module.min.js","/room/shell.glb":ROOM/"shell.glb"}
        target=single.get(path)
        if path == "/static/roomviewer/vendor/three/examples/jsm/postprocessing/Pass.js":
            target = DATA / "vendor/Pass.js"
        elif path.startswith("/static/roomviewer/vendor/"):
            requested=(STATIC/path.removeprefix("/static/")).resolve()
            if requested.is_relative_to(STATIC/"roomviewer/vendor"):target=requested
        elif path.startswith("/splats/") and path.endswith(".splat") and Path(path).name==path[8:]:
            target=DATA/Path(path).name
        if target is None or not target.is_file():
            self.send_error(404);return
        self.send_response(200)
        self.send_header("Content-Type","text/javascript" if target.suffix==".js" else mimetypes.guess_type(target)[0] or "application/octet-stream")
        self.send_header("Content-Length",str(target.stat().st_size))
        self.end_headers()
        with target.open("rb") as f:shutil.copyfileobj(f,self.wfile)


if __name__=="__main__":
    ThreadingHTTPServer(("127.0.0.1",8814),Handler).serve_forever()

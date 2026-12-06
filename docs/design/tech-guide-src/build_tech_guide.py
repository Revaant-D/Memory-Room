"""Assemble the technology guide from its parts and print it to PDF with headless Chrome.

Run from anywhere:  python docs/design/tech-guide-src/build_tech_guide.py

The guide shows photos and renders of the builder's room, which never go into git without asking, so:
- the pictures live outside the repository, in ~/MemoryRoom/tech-guide/images/ (made by figures/make_figures.py);
- the parts refer to them as  src="img:NAME"  and they are embedded into the HTML here;
- the PDF is written to ~/MemoryRoom/tech-guide/ and copied to docs/design/ in the repository: the builder
  chose to publish it on 5 Dec 2026, pictures included. The pictures themselves stay outside git.
The assembled HTML goes to the system's temporary folder.
"""

import base64
import html
import mimetypes
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
IMAGES = Path.home() / "MemoryRoom" / "tech-guide" / "images"
OUT_PDF = Path.home() / "MemoryRoom" / "tech-guide" / "memory-room-technology-guide.pdf"
REPO_PDF = HERE.parent / "memory-room-technology-guide.pdf"
OUT_HTML = Path(tempfile.gettempdir()) / "memory-room-technology-guide.html"
CHROME = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


def slug(text: str) -> str:
    s = re.sub(r"<[^>]+>", "", text)
    s = re.sub(r"[^a-z0-9]+", "-", html.unescape(s).lower()).strip("-")
    return s[:60] or "section"


def embed(m):
    name = m.group(1)
    path = IMAGES / name
    if not path.exists():
        sys.exit(f"missing picture {path}: run figures/make_figures.py first")
    mime = mimetypes.guess_type(path.name)[0] or "image/png"
    return f'src="data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"'


def main() -> None:
    css = (HERE / "tech.css").read_text(encoding="utf-8")
    parts = sorted(HERE.glob("part-*.html"))
    body = "\n".join(p.read_text(encoding="utf-8") for p in parts)

    used, toc = set(), []

    def add_id(m):
        level, attrs, inner = m.group(1), m.group(2) or "", m.group(3)
        idm = re.search(r'id="([^"]+)"', attrs)
        hid = idm.group(1) if idm else slug(inner)
        base, k = hid, 2
        while hid in used:
            hid, k = f"{base}-{k}", k + 1
        used.add(hid)
        if not idm:
            attrs = f'{attrs} id="{hid}"'
        if level in ("1", "2") and "notoc" not in attrs:
            toc.append((level, hid, re.sub(r"<[^>]+>", "", inner)))
        return f"<h{level}{attrs}>{inner}</h{level}>"

    body = re.sub(r"<h([1-3])([^>]*)>(.*?)</h\1>", add_id, body, flags=re.S)
    out = ['<nav class="toc"><h1 class="notoc" id="contents">Contents</h1><ol>']
    open_sub = False
    for level, hid, text in toc:
        if level == "1":
            if open_sub:
                out.append("</ol></li>")
            out.append(f'<li class="toc1"><a href="#{hid}">{text}</a><ol>')
            open_sub = True
        else:
            out.append(f'<li class="toc2"><a href="#{hid}">{text}</a></li>')
    if open_sub:
        out.append("</ol></li>")
    out.append("</ol></nav>")
    body = body.replace("<!--TOC-->", "\n".join(out))
    body = re.sub(r'src="img:([^"]+)"', embed, body)

    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Memory Room: how the technology works</title>
<style>{css}</style></head>
<body>{body}</body></html>"""
    OUT_HTML.write_text(doc, encoding="utf-8")
    print(f"wrote {OUT_HTML}")

    chrome = next((c for c in CHROME if Path(c).exists()), None)
    if chrome is None:
        sys.exit("no Chrome or Edge found")
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    cmd = [chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           "--generate-pdf-document-outline", "--run-all-compositor-stages-before-draw",
           "--virtual-time-budget=10000", f"--print-to-pdf={OUT_PDF}", OUT_HTML.as_uri()]
    subprocess.run(cmd, check=True, capture_output=True, timeout=300)
    print(f"wrote {OUT_PDF} ({OUT_PDF.stat().st_size // 1024} KB)")
    shutil.copyfile(OUT_PDF, REPO_PDF)
    print(f"copied to {REPO_PDF}")


if __name__ == "__main__":
    main()

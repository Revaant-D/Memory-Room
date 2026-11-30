"""Assemble the measured-room guide from its parts and print it to PDF with headless Chrome.

Run from anywhere:  python docs/design/guide-src/build_guide.py
Writes docs/design/2026-11-30-measured-room-guide.pdf. The assembled HTML is only a step on the way
to the PDF, so it goes to the system's temporary folder, not into the repository.
"""

import html
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_PDF = HERE.parent / "2026-11-30-measured-room-guide.pdf"
OUT_HTML = Path(tempfile.gettempdir()) / "measured-room-guide.html"
CHROME = [r"C:\Program Files\Google\Chrome\Application\chrome.exe",
          r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"]


def slug(text: str) -> str:
    s = re.sub(r"<[^>]+>", "", text)
    s = re.sub(r"[^a-z0-9]+", "-", html.unescape(s).lower()).strip("-")
    return s[:60] or "section"


def main() -> None:
    css = (HERE / "guide.css").read_text(encoding="utf-8")
    parts = sorted(HERE.glob("part-*.html"))
    body = "\n".join(p.read_text(encoding="utf-8") for p in parts)

    used = set()
    toc = []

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
    toc_html = ['<nav class="toc"><h1 class="notoc" id="contents">Contents</h1><ol>']
    open_sub = False
    for level, hid, text in toc:
        if level == "1":
            if open_sub:
                toc_html.append("</ol></li>")
                open_sub = False
            toc_html.append(f'<li class="toc1"><a href="#{hid}">{text}</a><ol>')
            open_sub = True
        else:
            toc_html.append(f'<li class="toc2"><a href="#{hid}">{text}</a></li>')
    if open_sub:
        toc_html.append("</ol></li>")
    toc_html.append("</ol></nav>")
    body = body.replace("<!--TOC-->", "\n".join(toc_html))

    doc = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Measured Room Guide</title>
<style>{css}</style></head>
<body>{body}</body></html>"""
    OUT_HTML.write_text(doc, encoding="utf-8")
    print(f"wrote {OUT_HTML} ({len(doc.split())} words of source)")

    chrome = next((c for c in CHROME if Path(c).exists()), None)
    if chrome is None:
        sys.exit("no Chrome or Edge found")
    cmd = [chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer",
           "--generate-pdf-document-outline", "--run-all-compositor-stages-before-draw",
           "--virtual-time-budget=10000", f"--print-to-pdf={OUT_PDF}", OUT_HTML.as_uri()]
    subprocess.run(cmd, check=True, capture_output=True, timeout=300)
    print(f"wrote {OUT_PDF} ({OUT_PDF.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()

"""Render every mark in marks.py to ../<id>-badge.png (256px, transparent corners).

Usage: python3 -I logos/src/render.py [ids...]   (needs ImageMagick `magick`)
A changed mark must get a new filename (the apps cache by URL): bump the suffix in FILE.
"""
import os, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from marks import MARKS

PX = 256
FILE = "{id}-badge.png"
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SUP = "/System/Library/Fonts/Supplemental/"


def svg(bg, layers):
    body = []
    for l in layers:
        if "text" in l:
            continue
        rule = "evenodd" if l.get("evenodd") else "nonzero"
        body.append(f'<path fill="{l["color"]}" fill-rule="{rule}" d="{l["d"]}"/>')
    border = ('<circle cx="50" cy="50" r="49.5" fill="none" stroke="#000000" stroke-opacity="0.12" stroke-width="1"/>'
              if bg.upper() == "#FFFFFF" else "")
    return ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100">'
            '<defs><clipPath id="c"><circle cx="50" cy="50" r="50"/></clipPath></defs>'
            f'<g clip-path="url(#c)"><circle cx="50" cy="50" r="50" fill="{bg}"/>{"".join(body)}</g>{border}</svg>')


ids = sys.argv[1:] or list(MARKS)
tmp = os.path.join(OUT, "src", ".tmp.svg")
for mid in ids:
    bg, layers = MARKS[mid]
    open(tmp, "w").write(svg(bg, layers))
    png = os.path.join(OUT, FILE.format(id=mid))
    subprocess.run(["magick", "-background", "none", "-density", str(PX * 72 // 100 * 4), tmp,
                    "-resize", f"{PX}x{PX}", png], check=True)
    for l in layers:
        if "text" in l:
            font = SUP + ("Arial Bold Italic.ttf" if l["italic"] else ("Arial.ttf" if l["weight"] == "light" else "Arial Black.ttf"))
            subprocess.run(["magick", png, "-font", font, "-pointsize", f"{l['size'] * PX / 100 * 0.72:.1f}",
                            "-fill", l["color"], "-gravity", "center", "-annotate", f"+0+{l['dy'] * PX / 100:.0f}",
                            l["text"], png], check=True)
    c = PX / 2 - 0.5
    subprocess.run(["magick", png, "(", "-size", f"{PX}x{PX}", "xc:none", "-fill", "white", "-draw",
                    f"circle {c},{c} {c},0", ")", "-compose", "DstIn", "-composite", png], check=True)
    subprocess.run(["magick", png, "-strip", "-define", "png:compression-level=9", png], check=True)
os.remove(tmp)
print("rendered", len(ids))

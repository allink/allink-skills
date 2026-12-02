#!/usr/bin/env python3
"""Export glyphs as tight SVG + PNG (for inline symbols in Word) and write sizes to info.json.
Usage: uv run --no-project --with fonttools --with freetype-py --with pillow python glyph_to_svg.py font.otf outdir CODE=glyphname [...]
Example: ... glyph_to_svg.py ExampleSans-Regular.otf sym RW=uniE901 WW=uniE903 RO=uniE902 BU=uniE900
In Word, size each image as (w/UPM × pt) by (h/UPM × pt) EMU-converted (1 pt = 12700 EMU)."""
import sys, os, json
from fontTools.ttLib import TTFont
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.freetypePen import FreeTypePen
from fontTools.misc.transform import Transform
font, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
t = TTFont(font); gs = t.getGlyphSet(); upm = t["head"].unitsPerEm; info = {}
for spec in sys.argv[3:]:
    code, g = spec.split("=")
    bp = BoundsPen(gs); gs[g].draw(bp); x0, y0, x1, y1 = bp.bounds
    pad = upm // 100; x0 -= pad; y0 -= pad; x1 += pad; y1 += pad
    p = SVGPathPen(gs); gs[g].draw(p); w, h = x1 - x0, y1 - y0
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">'
           f'<path fill="#000000" transform="translate({-x0},{y1}) scale(1,-1)" d="{p.getCommands()}"/></svg>')
    open(f"{out}/{code}.svg", "w").write(svg)
    scale = int(w / 2.5) / w
    ft = FreeTypePen(gs); gs[g].draw(ft)
    png = ft.image(width=round(w * scale), height=round(h * scale), transform=Transform().scale(scale).translate(-x0, -y0))
    png.convert("RGBA").save(f"{out}/{code}.png")
    info[code] = dict(w=w * 1000 / upm, h=h * 1000 / upm, y0=y0 * 1000 / upm)
json.dump(info, open(f"{out}/info.json", "w"), indent=1); print(info)

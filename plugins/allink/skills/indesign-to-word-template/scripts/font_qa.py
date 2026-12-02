#!/usr/bin/env python3
"""Check fonts for problems that show up in Word.
Usage: uv run --no-project --with fonttools --with uharfbuzz python font_qa.py font1.otf [font2.otf ...] [--compare-kerning other.otf]
Requires: fontTools (and uharfbuzz for kerning checks)."""
import sys
from fontTools.ttLib import TTFont
from fontTools.pens.boundsPen import BoundsPen

args = sys.argv[1:]
ref = None
if "--compare-kerning" in args:
    i = args.index("--compare-kerning"); ref = args[i + 1]; del args[i:i + 2]

LATIN = [c for c in range(0x20, 0x250)] + [0x2018, 0x2019, 0x201C, 0x201D, 0x201E, 0x2013, 0x2014, 0x20AC, 0xAB, 0xBB]

def shape_widths(path, text, kern=True):
    import uharfbuzz as hb
    font = hb.Font(hb.Face(hb.Blob.from_file_path(path)))
    buf = hb.Buffer(); buf.add_str(text); buf.guess_segment_properties()
    hb.shape(font, buf, {"kern": kern})
    return [p.x_advance for p in buf.glyph_positions], font.face.upem

for path in args:
    t = TTFont(path); n = t["name"]; o = t["OS/2"]; hh = t["hhea"]; upm = t["head"].unitsPerEm
    cm = t.getBestCmap(); gs = t.getGlyphSet()
    print(f"\n=== {n.getDebugName(4)} — {n.getDebugName(5)}  (UPM {upm}, fsType {o.fsType})")
    print("License:", (n.getDebugName(13) or "-")[:120])
    print(f"win {o.usWinAscent}/{o.usWinDescent}  hhea {hh.ascent}/{hh.descent}/{hh.lineGap}  "
          f"typo {o.sTypoAscender}/{o.sTypoDescender}/{o.sTypoLineGap}  USE_TYPO_METRICS={bool(o.fsSelection & 128)}")
    lo = hi = None
    for c in LATIN:
        if c not in cm: continue
        bp = BoundsPen(gs); gs[cm[c]].draw(bp)
        if not bp.bounds: continue
        if lo is None or bp.bounds[1] < lo[0]: lo = (bp.bounds[1], chr(c))
        if hi is None or bp.bounds[3] > hi[0]: hi = (bp.bounds[3], chr(c))
    def ext(ch):
        bp = BoundsPen(gs); gs[cm[ord(ch)]].draw(bp); return bp.bounds
    g, A = ext("g"), ext("Ä")
    print(f"Deepest Latin glyph {lo[1]!r} {lo[0]}, highest {hi[1]!r} {hi[0]};  g bottom {g[1]}, Ä top {A[3]}")
    if -g[1] > o.usWinDescent or -g[1] > -hh.descent:
        print(f"  !! DESCENT TOO SMALL: g/p/y go to {-g[1]} but win/hhea descent is {o.usWinDescent}/{-hh.descent}."
              f" Word will clip descenders. Ask designer to set win/hhea/typo descender to ≥ {int(-lo[0]) + 5}.")
    if A[3] > o.usWinAscent:
        print(f"  !! Ä ({A[3]}) is taller than winAscent ({o.usWinAscent}) – umlauts may clip.")
    tot = (o.usWinAscent + o.usWinDescent) / upm
    ratio = o.usWinAscent / (o.usWinAscent + o.usWinDescent)
    print(f"Word 'single' line = {tot:.3f} em; baseline at {ratio:.2f} of an exact line.")
    top = A[3] / upm / ratio
    print(f"Exact line height that keeps capital umlauts unclipped: ≥ {top:.2f} × size "
          f"(14 pt → {14*top:.1f} pt). Recommended: max(that, 1.2 × size), which also survives a later metrics fix.")
    print("  Descenders are clipped at the font's declared descent whatever the spacing – that needs a font fix.")
    print(f"Space width {t['hmtx'][cm[32]][0] / upm:.3f} em (Inter ≈ 0.24–0.28)")
    feats = sorted({fr.FeatureTag for fr in t["GSUB"].table.FeatureList.FeatureRecord}) if "GSUB" in t else []
    print("GSUB features:", " ".join(feats))
    if "dlig" in feats:
        g_ = t["GSUB"].table; rev = {v: k for k, v in cm.items()}
        for fr in g_.FeatureList.FeatureRecord:
            if fr.FeatureTag != "dlig": continue
            for li in fr.Feature.LookupListIndex:
                for st in g_.LookupList.Lookup[li].SubTable:
                    st = getattr(st, "ExtSubTable", st)
                    for k, v in getattr(st, "ligatures", {}).items():
                        for l in v:
                            cp = rev.get(l.LigGlyph)
                            print(f"  dlig {k}+{'+'.join(l.Component)} -> {l.LigGlyph}  codepoint: {hex(cp) if cp else 'NONE (only reachable via OpenType)'}")
    try:
        for s in ("L’A", "AV", "Ty"):
            k, _ = shape_widths(path, s, True); nk, _ = shape_widths(path, s, False)
            delta = [a - b for a, b in zip(k, nk)]
            print(f"  kern {s}: {[round(d / upm, 3) for d in delta]} em")
            if ref:
                rk, rupm = shape_widths(ref, s, True); rnk, _ = shape_widths(ref, s, False)
                rdelta = [a - b for a, b in zip(rk, rnk)]
                if any(d and rd and d == rd and upm != rupm for d, rd in zip(delta, rdelta)):
                    f = rupm / upm
                    print(f"  !! kerning values identical in raw units to the reference ({rupm} UPM) → not scaled; "
                          f"about {f:.2f}× too {'strong' if f > 1 else 'weak'}. Fix: multiply all kerning by {upm}/{rupm}.")
    except ImportError:
        print("  (run with --with uharfbuzz for kerning checks)")

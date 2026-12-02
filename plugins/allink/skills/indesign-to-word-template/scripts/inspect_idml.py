#!/usr/bin/env python3
"""Summarise an unzipped IDML: geometry, styles, local overrides, OpenType flags,
stroked frames (boxes) and text frames that sit off the page.
Usage: uv run --no-project python inspect_idml.py <unzipped-idml-dir>"""
import re, sys, glob, collections, os

d = sys.argv[1]
def attrs(s): return dict(re.findall(r'(\w+)="([^"]*)"', s))

print("== Pages / geometry")
for f in sorted(glob.glob(f"{d}/MasterSpreads/*.xml")):
    for m in re.findall(r'<MarginPreference[^>]*>', open(f).read()):
        a = attrs(m)
        print(os.path.basename(f), {k: a[k] for k in ("ColumnCount", "ColumnGutter", "Top", "Bottom", "Left", "Right") if k in a})
pref = open(f"{d}/Resources/Preferences.xml").read()
m = re.search(r'DocumentPreference ([^>]*)', pref)
if m:
    a = attrs(m.group(1)); print("Page", a.get("PageWidth"), "x", a.get("PageHeight"), "pt")
print("Spread order:", re.findall(r'idPkg:Spread src="([^"]*)"', open(f"{d}/designmap.xml").read()))

print("\n== Styles")
x = open(f"{d}/Resources/Styles.xml").read()
KEEP = ("PointSize", "FontStyle", "Tracking", "Justification", "Capitalization", "SpaceBefore", "SpaceAfter",
        "LeftIndent", "FirstLineIndent", "KerningMethod", "OTFDiscretionaryLigature", "OTFStylisticSets", "OTFFigureStyle")
for tag in ("ParagraphStyle", "CharacterStyle"):
    for m in re.finditer(r'<%s (Self="[^"]*"[^>]*?)(/>|>(.*?)</%s>)' % (tag, tag), x, re.S):
        a = attrs(m.group(1))
        if a.get("Name", "").startswith("$ID/["): continue
        body = m.group(3) or ""
        props = re.findall(r'<(AppliedFont|Leading|BasedOn)[^>]*>([^<]*)<', body)
        tabs = re.findall(r'<Alignment[^>]*>([^<]*)</Alignment>.*?<Position[^>]*>([^<]*)<', body, re.S)
        print(tag, a.get("Name"), {k: a[k] for k in KEEP if k in a}, props, [(t, round(float(p), 2)) for t, p in tabs])

print("\n== Local overrides (style, font, weight, size, leading, tracking) -> count, sample")
c = collections.Counter(); sample = {}
for f in glob.glob(f"{d}/Stories/*.xml"):
    s = open(f).read()
    for pm in re.finditer(r'<ParagraphStyleRange ([^>]*)>(.*?)</ParagraphStyleRange>', s, re.S):
        ps = attrs(pm.group(1)).get("AppliedParagraphStyle", "").replace("ParagraphStyle/", "")
        for cm in re.finditer(r'<CharacterStyleRange ([^>]*)>(.*?)</CharacterStyleRange>', pm.group(2), re.S):
            ca = attrs(cm.group(1)); b = cm.group(2)
            font = re.search(r'<AppliedFont[^>]*>([^<]*)', b); lead = re.search(r'<Leading[^>]*>([^<]*)', b)
            key = (ps, font and font.group(1), ca.get("FontStyle"), ca.get("PointSize"), lead and lead.group(1), ca.get("Tracking"))
            c[key] += 1
            sample.setdefault(key, "".join(re.findall(r'<Content>([^<]*)', b))[:30])
for k, v in c.most_common(40): print(v, k, repr(sample[k]))

print("\n== Frames: boxes (stroked rectangles) and text frames outside the page (page coords, pt)")
for f in sorted(glob.glob(f"{d}/Spreads/*.xml")):
    s = open(f).read()
    pg = re.search(r'<Page [^>]*ItemTransform="([^"]*)"', s)
    ox, oy = (float(v) for v in pg.group(1).split()[4:6]) if pg else (0, 0)
    for m in re.finditer(r'<(Rectangle|TextFrame) ([^>]*)>(.*?)</\1>', s, re.S):
        a = attrs(m.group(2)); tr = [float(v) for v in a.get("ItemTransform", "1 0 0 1 0 0").split()]
        pts = [tuple(map(float, p.split())) for p in re.findall(r'Anchor="([^"]*)"', m.group(3))]
        if not pts: continue
        xs = [p[0] + tr[4] - ox for p in pts]; ys = [p[1] + tr[5] - oy for p in pts]
        box = (round(min(xs), 1), round(min(ys), 1), round(max(xs), 1), round(max(ys), 1))
        style = a.get("AppliedObjectStyle", "")
        stroked = a.get("StrokeWeight") not in (None, "0") or "Normal Graphics Frame" in style
        empty_frame = a.get("ContentType") != "GraphicType"
        off = box[0] < 0 or box[1] < 0 or box[2] > 596 or box[3] > 842
        if (m.group(1) == "Rectangle" and stroked and empty_frame) or (m.group(1) == "TextFrame" and off):
            print(os.path.basename(f), m.group(1), a.get("Self"), "story", a.get("ParentStory"), box, style.split("/")[-1])

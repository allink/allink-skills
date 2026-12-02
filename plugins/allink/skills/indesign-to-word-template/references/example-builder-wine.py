# Reference implementation: wine list template builder.
# Project-specific paths (fonts, assets/sym/info2.json, logo files) must be adapted.
# Shows: sections + column breaks, inline SVG symbols with PNG fallback, AutoText glossary,
# first-page footer with legend (paragraph borders + tab stops), floating logo, exact line spacing,
# Bold heading style without kerning.
# Usage: uv run --no-project python example-builder-wine.py out.dotx [assets-dir]   (use .docx extension for LibreOffice test renders)

import os, shutil, tempfile, zipfile, sys, re
from xml.sax.saxutils import escape

OUT = sys.argv[1]
FONT_NAME = "Example Sans"
W = tempfile.mkdtemp(prefix="pkg_wine_")
ASSETS = sys.argv[2] if len(sys.argv) > 2 else "assets"  # logos, symbol SVG/PNG + info json
shutil.rmtree(W, ignore_errors=True)
for d in ["_rels", "docProps", "word/_rels", "word/media"]:
    os.makedirs(f"{W}/{d}", exist_ok=True)

PG_W, PG_H = 11906, 16838
M_TOP, M_BOT, M_LR = 2085, 1701, 907
COL_GAP = 907
IND = 340            # 17 pt: symbol column
TAB_PRICE = 4592     # column edge
INK = "000000"
LIG_ALL = '<w14:ligatures w14:val="all"/>'

T = dict(title_after=890, gross_after=400, p1_title_after=860,
         sub_before=850, wine_before=230, prod_before=50,
         welc_after=200, wtext_line=280, wtext_after=280,
         preise_before=1270, title_line=980, gross_line=1500, wine_line=340, small_line=220, welc_line=340)

NS = ('xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas" '
      'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
      'xmlns:o="urn:schemas-microsoft-com:office:office" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
      'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
      'xmlns:v="urn:schemas-microsoft-com:vml" '
      'xmlns:wp14="http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing" '
      'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
      'xmlns:w10="urn:schemas-microsoft-com:office:word" '
      'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
      'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" '
      'xmlns:wpg="http://schemas.microsoft.com/office/word/2010/wordprocessingGroup" '
      'xmlns:wpi="http://schemas.microsoft.com/office/word/2010/wordprocessingInk" '
      'xmlns:wne="http://schemas.microsoft.com/office/word/2006/wordml" '
      'xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" '
      'mc:Ignorable="w14 wp14"')
HDR = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'

def w(path, text):
    with open(f"{W}/{path}", "w", encoding="utf-8") as f:
        f.write(text)

TAB, BR, COL = object(), object(), object()

def run(t, rstyle=None, extra=""):
    rpr = ""
    if rstyle or extra:
        rpr = "<w:rPr>" + (f'<w:rStyle w:val="{rstyle}"/>' if rstyle else "") + extra + "</w:rPr>"
    if t is TAB:
        return f"<w:r>{rpr}<w:tab/></w:r>"
    if t is BR:
        return f"<w:r>{rpr}<w:br/></w:r>"
    if t is COL:
        return '<w:r><w:br w:type="column"/></w:r>'
    return f'<w:r>{rpr}<w:t xml:space="preserve">{escape(t)}</w:t></w:r>'

import json
SYMINFO = json.load(open(f"{ASSETS}/sym/info2.json"))
_ids = [100]
def sym(code, pt=14):
    """Inline vector symbol (SVG with PNG fallback), sized like the glyph at `pt`."""
    i = SYMINFO[code]
    cx, cy = round(i["w"] / 1000 * pt * 12700), round(i["h"] / 1000 * pt * 12700)
    _ids[0] += 1; n = _ids[0]
    names = {"RW": "Rotwein", "WW": "Weisswein", "RO": "Roséwein", "BU": "Schaumwein"}
    return (f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{cx}" cy="{cy}"/>'
            f'<wp:effectExtent l="0" t="0" r="0" b="0"/><wp:docPr id="{n}" name="Symbol {names[code]}" descr="{names[code]}"/>'
            f'<wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>'
            f'<pic:nvPicPr><pic:cNvPr id="{n}" name="Symbol {names[code]}"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="rIdP{code}"><a:extLst><a:ext uri="{{96DAC541-7B7A-43D3-8B79-37D633B846F1}}">'
            f'<asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" r:embed="rIdS{code}"/>'
            f'</a:ext></a:extLst></a:blip><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{cx}" cy="{cy}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
            f'</wp:inline></w:drawing></w:r>')

SYM_RELS = "".join(
    f'<Relationship Id="rIdP{c}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{{base}}media/wein-{c}.png"/>'
    f'<Relationship Id="rIdS{c}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="{{base}}media/wein-{c}.svg"/>'
    for c in ("RW", "WW", "RO", "BU"))

def lines(text, rstyle=None):
    """'|' = line break (Shift+Enter), '{er}' = superscript."""
    out = []
    for i, part in enumerate(text.split("|")):
        if i:
            out.append(run(BR, rstyle))
        for j, seg in enumerate(re.split(r"\{([^}]*)\}", part)):
            if not seg:
                continue
            out.append(run(seg, rstyle, '<w:vertAlign w:val="superscript"/>' if j % 2 else ""))
    return out

def para(style, runs, ppr_extra=""):
    return f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{ppr_extra}</w:pPr>' + "".join(runs) + "</w:p>"

# ---------- content builders ----------
def R(text, region=None):
    rs = lines(text)
    if region:
        rs.append(run(" " + region, "TextKlein"))
    return [("Subtitle", rs)]

def V(code, name, producer=None, price=None):
    """Wine: (RW)/(WW)/(RO)/(BU) + name; producer line optional; price on last line."""
    rs = [sym(code), run(TAB)] + lines(name)
    out = []
    if producer is None:
        if price:
            rs += [run(TAB), run(price, "TextKlein")]
        out.append(("Wein", rs))
    else:
        out.append(("Wein", rs))
        prs = lines(producer)
        if price:
            prs += [run(TAB), run(price)]
        out.append(("Produzent", prs))
    return out

# Fictional sample content; the structure matches the real job this builder was written for.
pages = [
    dict(title="OFFENAUSSCHANK",
         left=[R("Schaumwein"),
               V("BU", "Prosecco Extra Dry", "Cantina Esempio", "9.9"),
               V("BU", "Prosecco Rosé", "Cantina Esempio", "11.5"),
               V("BU", "Champagne Brut", "Maison Exemple", "18.5"),
               R("Weisswein"),
               V("WW", "Riesling x Sylvaner 2024", "Weingut Muster, Graubünden", "8.8"),
               V("WW", "Pinot Grigio 2025", "Cantina Esempio", "8.5"),
               V("WW", "Sauvignon Blanc 2022", "Weingut Beispiel, Pfalz", "9.5"),
               V("WW", "Chardonnay 2023", "Domaine Exemple, Burgund", "9.8")],
         right=[R("Roséwein"),
                V("RO", "Rosé|Zweigelt 2025", None, "8.9"),
                R("Rotwein"),
                V("RW", "Pinot Noir 2024 (klassisch)", "Weingut Muster, Graubünden", "9.5"),
                V("RW", "Primitivo 2025", "Cantina Esempio, Italien", "7.9"),
                V("RW", "Tempranillo 2022", "Bodega Ejemplo, Rioja, Spanien", "8.9"),
                R("Aus der Magnumflasche"),
                V("RW", "Amarone 2020", "Cantina Esempio", "14.5")]),
    dict(title="SCHWEIZ",
         left=[R("Weingut Muster", "Graubünden"),
               V("BU", "Brut Pinot Noir", None, "88"),
               V("WW", "Riesling x Sylvaner 2024", None, "72"),
               V("WW", "Pinot Blanc 2020|Weissburgunder", None, "80"),
               V("RW", "Pinot Noir", None, "72"),
               V("RW", "Pinot Noir|Alte Reben", None, "84")],
         right=[R("Weinbau Vorlage", "Wallis"),
                V("WW", "Petite Arvine 2023", None, "79"),
                V("RW", "Cornalin 2022", None, "92"),
                V("RW", "Syrah 2020", "Magnum 150 cl", "195")]),
    dict(title="FRANKREICH &|ITALIEN",
         left=[R("Maison Exemple, Champagne"),
               V("BU", "Champagne Brut", None, "94"),
               V("BU", "Blanc de Blancs", None, "145"),
               R("Domaine Exemple, Burgund"),
               V("RW", "Château Exemple 2023 – 1{er}|Cru", None, "124")],
         right=[R("Cantina Esempio, Veneto"),
                V("BU", "Prosecco Extra Dry|2025", None, "65"),
                V("RW", "Amarone 2020 –|Magnum 150 cl", None, "168"),
                V("RW", "Pinot Nero 3{rd} 2021", None, "100")]),
    dict(title="SPANIEN",
         left=[R("Bodega Ejemplo, Rioja"),
               V("RW", "Tempranillo 2022", None, "73"),
               V("RW", "Reserva 2019", None, "86")],
         right=[]),
]

def sectpr(kind, cols, refs="", footer_dist=709, titlepg=False, top=M_TOP):
    c = f'<w:cols w:num="2" w:space="{COL_GAP}"/>' if cols == 2 else f'<w:cols w:space="{COL_GAP}"/>'
    return (f'<w:sectPr>{refs}<w:type w:val="{kind}"/><w:pgSz w:w="{PG_W}" w:h="{PG_H}"/>'
            f'<w:pgMar w:top="{top}" w:right="{M_LR}" w:bottom="{M_BOT}" w:left="{M_LR}" '
            f'w:header="709" w:footer="{footer_dist}" w:gutter="0"/>{c}'
            + ('<w:titlePg/>' if titlepg else '') + '<w:docGrid w:linePitch="360"/></w:sectPr>')

body = []
# ---- page 1: cover ----
intro = ["Unsere Karte vereint Weine aus verschiedenen Regionen, Jahrgängen und Stilen, damit Sie zu "
         "jedem Gericht und jeder Stimmung das Passende finden.",
         "Jeden Wein auf unserer Karte haben wir selbst degustiert und mit Sorgfalt ausgewählt."]
body.append(para("TitelGross", [run("BISTRO")]))
body.append(para("Title", [run("WINE")], f'<w:spacing w:after="{T["p1_title_after"]}"/>'))
body.append(para("Begruessung", [run("Herzlich willkommen!")]))
refs1 = ('<w:footerReference w:type="default" r:id="rIdFooter1"/>'
         '<w:footerReference w:type="first" r:id="rIdFooter2"/>')
for j, t in enumerate(intro):
    ex = sectpr("nextPage", 1, refs1, footer_dist=160, titlepg=True, top=M_TOP - 160) if j == len(intro) - 1 else ""
    body.append(para("BegruessungText", lines(t), ex))

NOSPACE = '<w:spacing w:before="0"/>'
for i, pg in enumerate(pages):
    body.append(para("Title", lines(pg["title"]), sectpr("nextPage", 1)))
    out = []
    for colno, col in enumerate([pg["left"], pg["right"]]):
        first = True
        for item in col:
            for st, rs in item:
                ex = NOSPACE if first else ""
                if first and colno == 1:
                    rs = [run(COL)] + rs
                first = False
                out.append([st, rs, ex])
    if i < len(pages) - 1:
        out[-1][2] += sectpr("continuous", 2)
    for st, rs, ex in out:
        body.append(para(st, rs, ex))

final_sect = sectpr("continuous", 2)
w("word/document.xml", HDR + f'<w:document {NS}><w:body>' + "".join(body) + final_sect + '</w:body></w:document>')

# ---------- styles ----------
def tabs(*ts):
    return "<w:tabs>" + "".join(f'<w:tab w:val="{v}" w:pos="{p}"/>' for v, p in ts) + "</w:tabs>"

def sp(before=0, after=0, line=240, rule="auto"):
    return f'<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="{rule}"/>'

BUILTIN = ("Normal", "Title", "Subtitle", "Header", "Footer")
def pstyle(sid, name, based, nxt, ppr, rpr):
    return (f'<w:style w:type="paragraph" w:customStyle="{0 if sid in BUILTIN else 1}" w:styleId="{sid}">'
            f'<w:name w:val="{name}"/>' + (f'<w:basedOn w:val="{based}"/>' if based else "")
            + (f'<w:next w:val="{nxt}"/>' if nxt else "") + '<w:qFormat/>'
            + f'<w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>')

def cstyle(sid, name, rpr):
    return (f'<w:style w:type="character" w:customStyle="1" w:styleId="{sid}"><w:name w:val="{name}"/>'
            f'<w:basedOn w:val="DefaultParagraphFont"/><w:qFormat/><w:rPr>{rpr}</w:rPr></w:style>')

SZ = lambda pt: f'<w:sz w:val="{int(pt*2)}"/><w:szCs w:val="{int(pt*2)}"/>'
WINE_TABS = tabs(("left", IND), ("right", TAB_PRICE))

styles = [
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/>'
    f'<w:pPr>{sp(0, 0, T["small_line"], "exact")}</w:pPr><w:rPr><w:kern w:val="16"/>{SZ(9)}<w14:numSpacing w14:val="tabular"/></w:rPr></w:style>',
    '<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont"><w:name w:val="Default Paragraph Font"/><w:uiPriority w:val="1"/><w:semiHidden/><w:unhideWhenUsed/></w:style>',
    '<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/><w:uiPriority w:val="99"/><w:semiHidden/><w:unhideWhenUsed/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="108" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>',
    '<w:style w:type="numbering" w:default="1" w:styleId="NoList"><w:name w:val="No List"/><w:uiPriority w:val="99"/><w:semiHidden/><w:unhideWhenUsed/></w:style>',
    pstyle("Title", "Title", "Normal", "Subtitle",
           f'<w:keepNext/>{sp(0, T["title_after"], T["title_line"], "exact")}<w:jc w:val="center"/><w:outlineLvl w:val="0"/>',
           f'<w:caps/>{SZ(40)}'),
    pstyle("TitelGross", "Titel gross", "Title", "Title", sp(0, T["gross_after"], T["gross_line"], "exact"), SZ(61)),
    pstyle("Subtitle", "Subtitle", None, "Wein",
           f'<w:keepNext/>{tabs(("right", TAB_PRICE))}{sp(T["sub_before"], 0, 280, "exact")}'
           f'<w:ind w:left="{IND}"/><w:outlineLvl w:val="1"/>',
           f'<w:b/><w:bCs/><w:spacing w:val="-2"/>{SZ(11)}<w14:numSpacing w14:val="tabular"/>'),
    pstyle("Wein", "Wein", "Normal", "Wein",
           f'<w:keepLines/>{WINE_TABS}<w:suppressAutoHyphens/>{sp(T["wine_before"], 0, T["wine_line"], "exact")}'
           f'<w:ind w:left="{IND}" w:hanging="{IND}"/>',
           f'<w:spacing w:val="-3"/>{SZ(14)}'),
    pstyle("Produzent", "Produzent", "Normal", "Wein",
           f'{tabs(("right", TAB_PRICE))}{sp(T["prod_before"], 0, T["small_line"], "exact")}<w:ind w:left="{IND}"/>', ''),
    pstyle("Begruessung", "Begrüssung", "Normal", "BegruessungText",
           f'{sp(0, T["welc_after"], T["welc_line"], "exact")}<w:jc w:val="center"/>', f'<w:spacing w:val="-3"/>{SZ(14)}'),
    pstyle("BegruessungText", "Begrüssung Text", "Normal", "BegruessungText",
           f'{sp(0, T["wtext_after"], T["wtext_line"], "exact")}<w:ind w:left="1480" w:right="1480"/><w:jc w:val="center"/>', ''),
    pstyle("Legende", "Legende", "Normal", "Legende", sp(0, 0, T["small_line"], "exact"), ''),
    pstyle("HinweisZentriert", "Hinweis zentriert", "Normal", "HinweisZentriert",
           f'{sp(0, 0, T["small_line"], "exact")}<w:jc w:val="center"/>', ''),
    pstyle("HinweisPreise", "Hinweis Preise", "Normal", "HinweisPreise",
           f'{sp(0, 0, 200, "exact")}<w:ind w:left="{283 - M_LR}"/>', SZ(7)),
    pstyle("Header", "header", "Normal", None, sp(), ''),
    pstyle("Footer", "footer", "Normal", None, sp(), ''),
    cstyle("TextKlein", "Text Klein", f'<w:spacing w:val="0"/>{SZ(9)}'),
]
w("word/styles.xml", HDR +
  '<w:styles xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
  'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
  'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
  'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" mc:Ignorable="w14">'
  '<w:docDefaults><w:rPrDefault><w:rPr>'
  f'<w:rFonts w:ascii="{FONT_NAME}" w:eastAsia="{FONT_NAME}" w:hAnsi="{FONT_NAME}" w:cs="{FONT_NAME}"/>'
  f'<w:color w:val="{INK}"/>{SZ(9)}'
  '<w:lang w:val="de-CH" w:eastAsia="en-US" w:bidi="ar-SA"/></w:rPr></w:rPrDefault>'
  '<w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
  '</w:docDefaults>' + "".join(styles) + '</w:styles>')

# ---------- AutoText entries (glossary) for the four symbols ----------
import uuid
os.makedirs(f"{W}/word/glossary/_rels", exist_ok=True)
parts = ""
for code, label in [("RW", "Rot"), ("WW", "Weiss"), ("RO", "Rosé"), ("BU", "Schaumwein")]:
    parts += (f'<w:docPart><w:docPartPr><w:name w:val="Symbol {label}"/>'
              f'<w:category><w:name w:val="Weinkarte"/><w:gallery w:val="autoTxt"/></w:category>'
              f'<w:behaviors><w:behavior w:val="content"/></w:behaviors>'
              f'<w:description w:val="Weinsymbol {label}"/>'
              f'<w:guid w:val="{{{str(uuid.uuid5(uuid.NAMESPACE_URL, "weinsymbol-" + code)).upper()}}}"/></w:docPartPr>'
              f'<w:docPartBody><w:p>{sym(code)}</w:p></w:docPartBody></w:docPart>')
w("word/glossary/document.xml", HDR + f'<w:glossaryDocument {NS}><w:docParts>{parts}</w:docParts></w:glossaryDocument>')
shutil.copy(f"{W}/word/styles.xml", f"{W}/word/glossary/styles.xml")
w("word/glossary/_rels/document.xml.rels", HDR +
  '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
  '<Relationship Id="rIdGStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
  + SYM_RELS.format(base="../") + '</Relationships>')
for c in ("RW", "WW", "RO", "BU"):
    for ext in ("png", "svg"):
        shutil.copy(f"{ASSETS}/sym/wein-{c}.{ext}", f"{W}/word/media/wein-{c}.{ext}")

# ---------- footers ----------
EMU = 12700
lw, lh, ly = round(58.80 * EMU), round(53.858 * EMU), round(771.03 * EMU)
def logo(pid):
    return (f'<w:r><w:drawing><wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="2" '
            f'behindDoc="0" locked="1" layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/>'
            f'<wp:positionH relativeFrom="page"><wp:align>center</wp:align></wp:positionH>'
            f'<wp:positionV relativeFrom="page"><wp:posOffset>{ly}</wp:posOffset></wp:positionV>'
            f'<wp:extent cx="{lw}" cy="{lh}"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapNone/>'
            f'<wp:docPr id="{pid}" name="Logo" descr="Logo"/><wp:cNvGraphicFramePr>'
            f'<a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>'
            f'<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">'
            f'<pic:pic><pic:nvPicPr><pic:cNvPr id="{pid}" name="Logo"/><pic:cNvPicPr/></pic:nvPicPr>'
            f'<pic:blipFill><a:blip r:embed="rIdLogoPng"><a:extLst><a:ext uri="{{96DAC541-7B7A-43D3-8B79-37D633B846F1}}">'
            f'<asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" r:embed="rIdLogoSvg"/>'
            f'</a:ext></a:extLst></a:blip><a:stretch><a:fillRect/></a:stretch></pic:blipFill>'
            f'<pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{lw}" cy="{lh}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>'
            f'</wp:anchor></w:drawing></w:r>')

w("word/footer1.xml", HDR + f'<w:ftr {NS}><w:p><w:pPr><w:pStyle w:val="Footer"/></w:pPr>{logo(10)}</w:p></w:ftr>')

# legend: symbol tab stops (relative to text area) measured from the PDF
SYM = [1770, 2500, 3500, 5226, 6954]   # placeholder, replaced below
sym_pos = [88.5, 175.0, 261.3, 347.7]
legend_tabs = []
for p in sym_pos:
    legend_tabs += [("left", round(p * 20)), ("left", round((p + 11.5) * 20))]
BORDER_T = '<w:top w:val="single" w:sz="6" w:space="20" w:color="000000"/>'
BORDER_B = '<w:bottom w:val="single" w:sz="6" w:space="20" w:color="000000"/>'
leg_ppr = f'<w:pBdr>{BORDER_T}{BORDER_B}</w:pBdr>{tabs(*legend_tabs)}'
L9 = SZ(9)
def leg_line(items, with_sym):
    rs = []
    for code, word in items:
        rs.append(run(TAB))
        if with_sym:
            rs.append(sym(code, 9))
        rs.append(run(TAB))
        rs.append(run(word))
    return para("Legende", rs, leg_ppr)
codes = [("RW", "Rot"), ("WW", "Weiss"), ("RO", "Rosé"), ("BU", "Schaumwein")]
legend = leg_line(codes, True)
note = (para("HinweisZentriert", [run("Alle Flaschenpreise In CHF Inkl. MwSt."), run(BR),
                                  run("75 cl, sofern nicht anders angegeben.")],
             '<w:spacing w:before="430"/>')
        .replace("</w:p>", logo(11) + "</w:p>"))
preise = para("HinweisPreise", [run("Preise in CHF inkl. MwSt.")], f'<w:spacing w:before="{T["preise_before"]}"/>')
w("word/footer2.xml", HDR + f'<w:ftr {NS}>{legend}{note}{preise}</w:ftr>')

shutil.copy(f"{ASSETS}/logo_black.png", f"{W}/word/media/logo.png")
shutil.copy(f"{ASSETS}/logo_black.svg", f"{W}/word/media/logo.svg")
for n in (1, 2):
    w(f"word/_rels/footer{n}.xml.rels", HDR +
      '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
      '<Relationship Id="rIdLogoPng" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/logo.png"/>'
      '<Relationship Id="rIdLogoSvg" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/logo.svg"/>'
      + SYM_RELS.format(base="") + '</Relationships>')

w("word/settings.xml", HDR +
  '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
  'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
  '<w:zoom w:percent="100"/><w:defaultTabStop w:val="709"/><w:autoHyphenation/>'
  '<w:consecutiveHyphenLimit w:val="2"/><w:hyphenationZone w:val="425"/>'
  '<w:characterSpacingControl w:val="doNotCompress"/>'
  '<w:compat><w:suppressSpBfAfterPgBrk/>'
  '<w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>'
  '<w:compatSetting w:name="overrideTableStyleFontSizeAndJustification" w:uri="http://schemas.microsoft.com/office/word" w:val="1"/>'
  '<w:compatSetting w:name="enableOpenTypeFeatures" w:uri="http://schemas.microsoft.com/office/word" w:val="1"/>'
  '<w:compatSetting w:name="doNotFlipMirrorIndents" w:uri="http://schemas.microsoft.com/office/word" w:val="1"/>'
  '</w:compat><w:themeFontLang w:val="de-CH"/><w:decimalSymbol w:val="."/><w:listSeparator w:val=";"/>'
  '</w:settings>')
w("word/fontTable.xml", HDR +
  '<w:fonts xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
  '<w:font w:name="Example Sans"><w:charset w:val="00"/><w:family w:val="swiss"/><w:pitch w:val="variable"/></w:font>'
  '</w:fonts>')
w("word/_rels/document.xml.rels", HDR +
  '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
  '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
  '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
  '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/fontTable" Target="fontTable.xml"/>'
  '<Relationship Id="rIdFooter1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>'
  '<Relationship Id="rIdFooter2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer2.xml"/>'
  '<Relationship Id="rIdGlossary" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/glossaryDocument" Target="glossary/document.xml"/>'
  + SYM_RELS.format(base="") +
  '</Relationships>')
main_ct = ("application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml"
           if OUT.endswith(".dotx") else
           "application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml")
w("[Content_Types].xml", HDR +
  '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
  '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
  '<Default Extension="xml" ContentType="application/xml"/>'
  '<Default Extension="png" ContentType="image/png"/>'
  '<Default Extension="svg" ContentType="image/svg+xml"/>'
  f'<Override PartName="/word/document.xml" ContentType="{main_ct}"/>'
  '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
  '<Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>'
  '<Override PartName="/word/fontTable.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.fontTable+xml"/>'
  '<Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
  '<Override PartName="/word/footer2.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
  '<Override PartName="/word/glossary/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.glossary+xml"/>'
  '<Override PartName="/word/glossary/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
  '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
  '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
  '</Types>')
w("_rels/.rels", HDR +
  '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
  '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
  '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
  '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
  '</Relationships>')
w("docProps/core.xml", HDR +
  '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
  'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
  'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
  '<dc:title>Weinkarte A4 – Vorlage</dc:title><dc:creator>Example</dc:creator><dc:language>de-CH</dc:language>'
  '<dcterms:created xsi:type="dcterms:W3CDTF">2026-11-09T00:00:00Z</dcterms:created>'
  '<dcterms:modified xsi:type="dcterms:W3CDTF">2026-11-09T00:00:00Z</dcterms:modified>'
  '</cp:coreProperties>')
w("docProps/app.xml", HDR +
  '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
  'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
  '<Template>Normal.dotm</Template><Application>Microsoft Office Word</Application></Properties>')

if os.path.exists(OUT):
    os.remove(OUT)
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(f"{W}/[Content_Types].xml", "[Content_Types].xml")
    for root, _, files in os.walk(W):
        for f in files:
            full = os.path.join(root, f)
            arc = os.path.relpath(full, W)
            if arc != "[Content_Types].xml":
                z.write(full, arc)
print("wrote", OUT)

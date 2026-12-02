# Reference implementation: restaurant menu template builder.
# Project-specific paths must be adapted.
# Shows: several footer variants per page group, boxed items via paragraph borders,
# two rows of 2-column sections on one page, small price note near the page edge,
# Title/Subtitle built-in styles, per-section top margins.
# Usage: uv run --no-project python example-builder-menu.py out.dotx [assets-dir]

import os, shutil, tempfile, zipfile, sys
from xml.sax.saxutils import escape

OUT = sys.argv[1]
W = tempfile.mkdtemp(prefix="pkg_menu_")
ASSETS = sys.argv[2] if len(sys.argv) > 2 else "assets"  # logos, symbol SVG/PNG + info json
shutil.rmtree(W, ignore_errors=True)
for d in ["_rels", "docProps", "word/_rels", "word/media"]:
    os.makedirs(f"{W}/{d}", exist_ok=True)

PG_W, PG_H = 11906, 16838
M_TOP, M_BOT, M_LR = 2100, 1701, 907
COL_GAP = 907
TAB_MID = 3855      # 192.76 pt right tab (info / allergens)
TAB_PRICE = 4592    # column edge (price)
INK = "000000"

T = dict(
    title_line=980, title_after=890,
    gross_line=1500, gross_after=560, small_line=600, small_after=640,
    sub_before=800, sub_line=280,
    dish_before=200, dish_line=340,
    desc_before=50, desc_line=220,
    opt_line=280, note_before=340,
    welc_line=340, welc_after=240,
    wtext_line=280, wtext_after=280, intro_last_after=600,
    box_top=1, box_bottom=2,
)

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

# ---------- runs & paragraphs ----------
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

def lines(text, rstyle=None, extra=""):
    out = []
    for i, part in enumerate(text.split("|")):
        if i:
            out.append(run(BR, rstyle, extra))
        out.append(run(part, rstyle, extra))
    return out

def para(style, runs, ppr_extra=""):
    return (f'<w:p><w:pPr><w:pStyle w:val="{style}"/>{ppr_extra}</w:pPr>'
            + "".join(runs) + "</w:p>")

def tail(mid, price, klein=True):
    rs = "TextKlein" if klein else None
    out = []
    if mid is None and price is None:
        return out
    out.append(run(TAB, rs))
    if mid is not None:
        out.append(run(mid, rs))
    if price is not None:
        out.append(run(TAB, rs))
        out.append(run(price, rs))
    return out

# content builders -> (style, runs, ppr_extra)
def R(text, right=None):
    rs = lines(text)
    if right:
        rs += [run(TAB), run(right, "TextKlein")]
    return ["Subtitle", rs]

def G(name, mid=None, price=None, klein=True, eng=False, track=None):
    ex = f'<w:spacing w:val="{track}"/>' if track is not None else ""
    return ["GerichtEng" if eng else "Gericht", lines(name, None, ex) + tail(mid, price, klein)]

def E(name, mid=None, price=None, klein=True, line=None, before=None):
    g = G(name, mid, price, klein, eng=True)
    if line or before:
        b = f' w:before="{before}"' if before else ""
        l = f' w:line="{line}" w:lineRule="exact"' if line else ""
        g.append(f'<w:spacing{b}{l}/>')
    return g

def B(text, mid=None, price=None):
    return ["Beschreibung", lines(text) + tail(mid, price, False)]

def Z(text, price):
    return ["Zusatz", lines(text) + [run(TAB), run(TAB), run(price)]]

def H(text):
    return ["Hinweis", lines(text)]

def L(abbr, text):
    return ["Legende", [run(abbr), run(TAB), run(text)]]


def GB(name, mid=None, price=None):
    g = G(name, mid, price); g[0] = "GerichtBox"; return g

def BB(text, mid=None, price=None):
    b = B(text, mid, price); b[0] = "BeschreibungBox"; return b

# ---------- content ----------
# Fictional sample content; the structure matches the real job this builder was written for.
WIENERLI = Z("wahlweise mit Paar Wienerli", "+4")
TEE = [G(t, None, "5.5") for t in ["Pfefferminze", "Ingwer-Zitrone", "Alpenkräuter", "Verveine", "Schwarztee"]]
pages = [
    dict(gross="BISTRO", small="MENU", footer="logo_preise",
         intro=dict(head="Herzlich willkommen!", paras=[
             "Wir kochen mit Produkten aus der Region und danken unseren Partnern aus Landwirtschaft, "
             "Bäckerei und Käserei für die gute Zusammenarbeit.",
             "Viele Gerichte gibt es als Vorspeise und als Hauptgang. So können Sie Ihr Menu frei "
             "zusammenstellen.",
             "En Guete! Deklaration & Allergene",
             "Ihre Gastgeberin|& das ganze Team"]),
         secs=[([R("Aus dem Suppentopf"),
                 G("Gerstensuppe", "L, G", "15 / 19"), WIENERLI,
                 G("Hausgemachte Flädlisuppe", "V, G", "12 / 16", track=-8),
                 G("Kürbissuppe", "V, G", "14 / 18"), WIENERLI,
                 H("Zu allen Suppen servieren wir Brot|aus unserer Dorfbäckerei.")],
                [R("Salate"),
                 G("Nüsslisalat"), B("mit Speck, Ei und Croûtons", "G", "12 / 17"),
                 G("Grüner Blattsalat", "V, G", "7"), B("pur oder als Panaché"),
                 G("Burrata"), B("mit lauwarmen|Cherry-Tomaten und Basilikum", "V", "8"),
                 G("Alle Salate sind auch als|Fitnessteller mit Pouletbrust|erhältlich", None, "+11"),
                 H("Zu allen Salaten servieren wir Brot|aus unserer Dorfbäckerei.")])]),
    dict(title="MENU",
         secs=[([R("Plättli"),
                 G("Trockenfleisch-Teller|aus der Region", "120g / 180g", "29 / 39"),
                 B("mit Salsiz, Trockenfleisch, Rohschinken und Essiggemüse"),
                 G("Käse-Teller|von der Alp", None, "29 / 38"),
                 B("mit Hartkäse, Bergkäse, Weichkäse und Blauschimmelkäse, "
                   "dazu Früchtebrot und Feigensenf"),
                 G("Halb-Halb", None, "39"),
                 B("Trockenfleisch und|Alpkäse in Kombination"),
                 H("Zu allen Plättli servieren wir Brot|aus unserer Dorfbäckerei."),
                 R("Tatar"),
                 GB("Rinds-Tatar", "75g / 130g", "27 / 38"),
                 BB("Schweizer Rindfleisch, klassisch gewürzt|mit grilliertem Brioche"),
                 G("Kalbs-Tatar", "75g / 130g", "32 / 58"),
                 B("Grob geschnittenes Kalbfleisch mit|Kräutern und grilliertem Brioche")],
                [R("Spezialitäten"),
                 GB("Hausgemachte|Spätzli-Pfanne", "L, G", "27 / 32"),
                 BB("mit Mangold, Bergkäse, Speck, Rahmsauce und Röstzwiebeln|"
                    "Vegetarische Variante möglich."),
                 G("Maluns", "L, G", "29 / 36"), B("mit Apfelmus und Alpkäse"),
                 G("Älplermagronen", "L, G", "28 / 33"),
                 B("klassisch, mit Kartoffeln, Bergkäse|und Speck, dazu Apfelmus|Vegetarische Variante möglich."),
                 R("Vom Metzger"),
                 GB("Geschmorte Rindsbäggli", None, "39"),
                 BB("mit Kartoffelstock,|glasierten Rüebli und Jus"),
                 G("Rindsgeschnetzeltes|«Stroganoff»", "G\u2002\u2002200g", "39"),
                 B("mit Kartoffelstock und glasierten Rüebli"),
                 G("Hausgemachter Hackbraten", None, "33"),
                 B("mit Kartoffelstock, glasierten Rüebli und Jus"),
                 G("Kalbsbratwurst", None, "26"), B("mit Zwiebelsauce und Pommes Frites"),
                 G("Burger", "200g", "34"),
                 Z("Mit Salatblatt, Tomate, Essiggurke", "+2"), Z("Als Cheeseburger", "+2"),
                 Z("Mit Trüffel-Pommes", "+7")])]),
    dict(title="DESSERTS", footer="none",
         secs=[([R("Desserts"),
                 G("Tiramisù", None, "14.5"),
                 G("Schoggikuchen", None, "13"), B("mit einer Kugel Vanilleglace"),
                 G("Affogato al caffè", None, "9.5"), B("eine Kugel Vanilleglace mit einem|Espresso übergossen"),
                 G("Apfel-Streuselkuchen", None, "13"), B("mit einer Kugel Vanilleglace")],
                [R("Glace"),
                 H("Hausgemachte Glace aus regionalen Zutaten:"),
                 G("Fior di Latte", "L", klein=False), E("Haselnuss", "L", klein=False),
                 E("Kaffee", "L", klein=False), E("Pistazie", "L", klein=False),
                 E("Schokolade", "L", klein=False), E("Vanille", "L", klein=False),
                 G("Sorbet", "VG", klein=False), E("Erdbeere"), E("Zitrone"),
                 G("Preis pro Kugel", None, "5.5"), E("Wahlweise mit Rahm", None, "+2")]),
               ([R("Kaffee"),
                 G("Espresso", None, "5.5"), G("Doppelter Espresso", None, "7"),
                 G("Cappuccino, Schale", None, "6.5"), G("Café crème", None, "5.5"),
                 H("Kaffee servieren wir wahlweise mit Kuhmilch oder Hafermilch.")],
                [R("Tee")] + TEE)]),
    dict(title="DEKLARATION",
         secs=[([R("Deklaration"),
                 G("Rindfleisch, Schweinefleisch,|Kalbfleisch, Poulet:"), B("Schweiz"),
                 G("Trockenfleisch:"), B("Schweiz, Italien"),
                 G("Käse:"), B("Schweiz"),
                 G("Brot und Backwaren:"), B("Dorfbäckerei")],
                [R("Allergene"),
                 L("V", "Vegetarisch"), L("VG", "Vegan"), L("L", "Enthält Laktose"), L("G", "Enthält Gluten"),
                 H("Für weitere Auskünfte dürfen|Sie sich gerne an uns wenden.")])]),
    dict(title="GETRÄNKE", footer="logo",
         secs=[([R("Schaumwein"),
                 G("Prosecco Extra Dry", None, "9.9"), B("Veneto"),
                 G("Prosecco Rosé", None, "11.5"), B("Veneto"),
                 G("Champagne Brut", None, "18.5"), B("Champagne"),
                 R("Apéro"),
                 G("Weisswein gespritzt", None, "10"), B("süss oder sauer"),
                 G("Hugo", None, "14"),
                 G("Spritz", None, "14"), B("mit & ohne Alkohol")],
                [R("Wasser & Süssgetränke"),
                 G("Mineralwasser", "75 cl", "7"), B("mit und ohne Kohlensäure"),
                 G("Cola & Cola Zero", "33 cl", "6.5"), E("Orangenlimonade", line=360), E("Zitronenlimonade", line=360),
                 E("Apfelschorle", line=360),
                 E("Mate", None, "7", line=360, before=360), E("Energy Drink", None, "7", line=360),
                 R("Bier & Most"),
                 G("Lager", "33 cl / 50 cl", "6.5 / 9.5"), B("pur oder als Panaché"),
                 G("Lager alkoholfrei", "33 cl", "7"),
                 G("Weizenbier", "50 cl", "9"),
                 G("Apfelmost vom Fass", "50 cl", "9")])]),
]

# ---------- sections ----------
FOOTER_RID = {"logo_preise": "rIdFooterA", "none": "rIdFooterB", "logo": "rIdFooterC"}
FOOTER_DIST = {"logo_preise": 160, "none": 709, "logo": 709}

def sectpr(kind, cols, footer=None, fdist=709, top=M_TOP):
    refs = f'<w:footerReference w:type="default" r:id="{FOOTER_RID[footer]}"/>' if footer else ""
    c = f'<w:cols w:num="2" w:space="{COL_GAP}"/>' if cols == 2 else f'<w:cols w:space="{COL_GAP}"/>'
    return (f'<w:sectPr>{refs}<w:type w:val="{kind}"/><w:pgSz w:w="{PG_W}" w:h="{PG_H}"/>'
            f'<w:pgMar w:top="{top}" w:right="{M_LR}" w:bottom="{M_BOT}" w:left="{M_LR}" '
            f'w:header="709" w:footer="{fdist}" w:gutter="0"/>{c}<w:docGrid w:linePitch="360"/></w:sectPr>')

body = []
NOSPACE = '<w:spacing w:before="0"/>'
cur_footer = None
for i, pg in enumerate(pages):
    if pg.get("footer"):
        cur_footer = pg["footer"]
        ref = cur_footer
    else:
        ref = None
    fd = FOOTER_DIST[cur_footer]
    tparas = []
    if pg.get("gross"):
        tparas.append(["TitelGross", [run(pg["gross"])], ""])
    if pg.get("small"):
        tparas.append(["TitelKlein", [run(pg["small"])], ""])
    if pg.get("title"):
        tparas.append(["Title", lines(pg["title"]), ""])
    if pg.get("intro"):
        tparas.append(["Begruessung", [run(pg["intro"]["head"])], ""])
        ps = pg["intro"]["paras"]
        for j, t in enumerate(ps):
            extra = f'<w:spacing w:after="{T["intro_last_after"]}"/>' if j == len(ps) - 1 else ""
            tparas.append(["BegruessungText", lines(t), extra])
    tparas[-1][2] += sectpr("nextPage", 1, ref, fd, M_TOP - 160 if pg.get("gross") else M_TOP)
    for st, rs, ex in tparas:
        body.append(para(st, rs, ex))

    for k, (left, right) in enumerate(pg["secs"]):
        out = []
        for colno, col in enumerate([left, right]):
            first = True
            for it in col:
                st, rs = it[0], it[1]
                local = it[2] if len(it) > 2 else ""
                # first paragraph of a column at the top of the page: no space above
                ex = NOSPACE if (first and k == 0) else local
                if first and colno == 1:
                    rs = [run(COL)] + rs
                first = False
                out.append([st, rs, ex])
        is_last = i == len(pages) - 1 and k == len(pg["secs"]) - 1
        if not is_last:
            out[-1][2] += sectpr("continuous", 2, None, fd)
        for st, rs, ex in out:
            body.append(para(st, rs, ex))

final_sect = sectpr("continuous", 2, None, FOOTER_DIST[cur_footer])
w("word/document.xml", HDR + f'<w:document {NS}><w:body>' + "".join(body) + final_sect + '</w:body></w:document>')

# ---------- styles ----------
def tabs(*ts):
    return "<w:tabs>" + "".join(f'<w:tab w:val="{v}" w:pos="{p}"/>' for v, p in ts) + "</w:tabs>"

STD_TABS = tabs(("right", TAB_MID), ("right", TAB_PRICE))
BUILTIN = ("Normal", "Title", "Subtitle", "Header", "Footer")

def pstyle(sid, name, based, nxt, ppr, rpr):
    return (f'<w:style w:type="paragraph" w:customStyle="{0 if sid in BUILTIN else 1}" w:styleId="{sid}">'
            f'<w:name w:val="{name}"/>' + (f'<w:basedOn w:val="{based}"/>' if based else "")
            + (f'<w:next w:val="{nxt}"/>' if nxt else "") + '<w:qFormat/>'
            + f'<w:pPr>{ppr}</w:pPr><w:rPr>{rpr}</w:rPr></w:style>')

def sp(before=0, after=0, line=None):
    l = f' w:line="{line}" w:lineRule="exact"' if line else ""
    return f'<w:spacing w:before="{before}" w:after="{after}"{l}/>'

SZ = lambda pt: f'<w:sz w:val="{int(pt*2)}"/><w:szCs w:val="{int(pt*2)}"/>'
BOX = (f'<w:pBdr><w:top w:val="single" w:sz="8" w:space="{T["box_top"]}" w:color="000000"/>'
       f'<w:left w:val="single" w:sz="8" w:space="5" w:color="000000"/>'
       f'<w:bottom w:val="single" w:sz="8" w:space="{T["box_bottom"]}" w:color="000000"/>'
       f'<w:right w:val="single" w:sz="8" w:space="5" w:color="000000"/></w:pBdr>')

styles = [
    '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/>'
    f'<w:pPr>{sp(0, 0, 220)}</w:pPr><w:rPr><w:kern w:val="16"/>{SZ(9)}</w:rPr></w:style>',
    '<w:style w:type="character" w:default="1" w:styleId="DefaultParagraphFont"><w:name w:val="Default Paragraph Font"/><w:uiPriority w:val="1"/><w:semiHidden/><w:unhideWhenUsed/></w:style>',
    '<w:style w:type="table" w:default="1" w:styleId="TableNormal"><w:name w:val="Normal Table"/><w:uiPriority w:val="99"/><w:semiHidden/><w:unhideWhenUsed/><w:tblPr><w:tblInd w:w="0" w:type="dxa"/><w:tblCellMar><w:top w:w="0" w:type="dxa"/><w:left w:w="108" w:type="dxa"/><w:bottom w:w="0" w:type="dxa"/><w:right w:w="108" w:type="dxa"/></w:tblCellMar></w:tblPr></w:style>',
    '<w:style w:type="numbering" w:default="1" w:styleId="NoList"><w:name w:val="No List"/><w:uiPriority w:val="99"/><w:semiHidden/><w:unhideWhenUsed/></w:style>',
    pstyle("Title", "Title", "Normal", "Subtitle",
           f'<w:keepNext/>{sp(0, T["title_after"], T["title_line"])}<w:jc w:val="center"/><w:outlineLvl w:val="0"/>',
           f'<w:caps/>{SZ(40)}'),
    pstyle("TitelGross", "Titel gross", "Title", "TitelKlein", sp(0, T["gross_after"], T["gross_line"]), SZ(61)),
    pstyle("TitelKlein", "Titel klein", "Title", "Begruessung", sp(0, T["small_after"], T["small_line"]), SZ(24)),
    # Subtitle: Example Sans Bold; deliberately not based on Normal so it carries no kerning
    pstyle("Subtitle", "Subtitle", None, "Gericht",
           f'<w:keepNext/>{tabs(("right", TAB_PRICE))}{sp(T["sub_before"], 0, T["sub_line"])}<w:outlineLvl w:val="1"/>',
           f'<w:b/><w:bCs/><w:spacing w:val="-2"/>{SZ(11)}'),
    pstyle("Gericht", "Gericht", "Normal", "Beschreibung",
           f'<w:keepLines/>{STD_TABS}<w:suppressAutoHyphens/>{sp(T["dish_before"], 0, T["dish_line"])}',
           f'<w:spacing w:val="-3"/>{SZ(14)}'),
    pstyle("GerichtEng", "Gericht eng", "Gericht", "GerichtEng", sp(0, 0, T["dish_line"]), ''),
    pstyle("Beschreibung", "Beschreibung", "Normal", "Gericht",
           f'{STD_TABS}{sp(T["desc_before"], 0, T["desc_line"])}', ''),
    pstyle("GerichtBox", "Gericht Box", "Gericht", "BeschreibungBox",
           f'<w:keepNext/>{BOX}{sp(T["dish_before"] - 20 * (T["box_top"] + 1), 0, T["dish_line"])}', ''),
    pstyle("BeschreibungBox", "Beschreibung Box", "Beschreibung", "Gericht", BOX, ''),
    pstyle("Zusatz", "Zusatz", "Beschreibung", "Zusatz", sp(0, 0, T["opt_line"]), ''),
    pstyle("Hinweis", "Hinweis", "Beschreibung", "Subtitle", sp(T["note_before"], 0, T["desc_line"]), ''),
    pstyle("Legende", "Legende", "Gericht", "Legende", tabs(("left", 560)), ''),
    pstyle("Begruessung", "Begrüssung", "Normal", "BegruessungText",
           f'{sp(0, T["welc_after"], T["welc_line"])}<w:jc w:val="center"/>', f'<w:spacing w:val="-3"/>{SZ(14)}'),
    pstyle("BegruessungText", "Begrüssung Text", "Normal", "BegruessungText",
           f'{sp(0, T["wtext_after"], T["wtext_line"])}<w:ind w:left="1480" w:right="1480"/><w:jc w:val="center"/>', ''),
    pstyle("HinweisPreise", "Hinweis Preise", "Normal", "HinweisPreise",
           f'{sp(0, 0, 200)}<w:ind w:left="{283 - M_LR}"/>', SZ(7)),
    pstyle("Header", "header", "Normal", None, sp(0, 0, 200), ''),
    pstyle("Footer", "footer", "Normal", None, sp(0, 0, 200), ''),
    '<w:style w:type="character" w:customStyle="1" w:styleId="TextKlein"><w:name w:val="Text Klein"/>'
    f'<w:basedOn w:val="DefaultParagraphFont"/><w:qFormat/><w:rPr><w:spacing w:val="0"/>{SZ(9)}</w:rPr></w:style>',
]
w("word/styles.xml", HDR + '<w:styles xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
  'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
  'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
  'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" mc:Ignorable="w14">'
  '<w:docDefaults><w:rPrDefault><w:rPr>'
  '<w:rFonts w:ascii="Example Sans" w:eastAsia="Example Sans" w:hAnsi="Example Sans" w:cs="Example Sans"/>'
  f'<w:color w:val="{INK}"/>{SZ(9)}'
  '<w:lang w:val="de-CH" w:eastAsia="en-US" w:bidi="ar-SA"/></w:rPr></w:rPrDefault>'
  '<w:pPrDefault><w:pPr><w:spacing w:after="0" w:line="240" w:lineRule="auto"/></w:pPr></w:pPrDefault>'
  '</w:docDefaults>' + "".join(styles) + '</w:styles>')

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

def footer(content):
    return HDR + f'<w:ftr {NS}>{content}</w:ftr>'
preise = f'<w:p><w:pPr><w:pStyle w:val="HinweisPreise"/></w:pPr>{logo(11)}<w:r><w:t xml:space="preserve">Preise in CHF inkl. MwSt.</w:t></w:r></w:p>'
w("word/footerA.xml", footer(preise))
w("word/footerB.xml", footer('<w:p><w:pPr><w:pStyle w:val="Footer"/></w:pPr></w:p>'))
w("word/footerC.xml", footer(f'<w:p><w:pPr><w:pStyle w:val="Footer"/></w:pPr>{logo(12)}</w:p>'))
shutil.copy(f"{ASSETS}/logo_black.png", f"{W}/word/media/logo.png")
shutil.copy(f"{ASSETS}/logo_black.svg", f"{W}/word/media/logo.svg")
LOGO_RELS = (HDR + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
  '<Relationship Id="rIdLogoPng" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/logo.png"/>'
  '<Relationship Id="rIdLogoSvg" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/logo.svg"/>'
  '</Relationships>')
w("word/_rels/footerA.xml.rels", LOGO_RELS)
w("word/_rels/footerC.xml.rels", LOGO_RELS)

# ---------- settings, fonts, rels, content types, props ----------
w("word/settings.xml", HDR +
  '<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
  'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
  '<w:zoom w:percent="100"/><w:defaultTabStop w:val="709"/><w:autoHyphenation/>'
  '<w:consecutiveHyphenLimit w:val="2"/><w:hyphenationZone w:val="425"/>'
  '<w:characterSpacingControl w:val="doNotCompress"/>'
  '<w:compat>'
  '<w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>'
  '<w:compatSetting w:name="overrideTableStyleFontSizeAndJustification" w:uri="http://schemas.microsoft.com/office/word" w:val="1"/>'
  '<w:compatSetting w:name="enableOpenTypeFeatures" w:uri="http://schemas.microsoft.com/office/word" w:val="1"/>'
  '<w:compatSetting w:name="doNotFlipMirrorIndents" w:uri="http://schemas.microsoft.com/office/word" w:val="1"/>'
  '</w:compat><w:themeFontLang w:val="de-CH"/><w:decimalSymbol w:val="."/><w:listSeparator w:val=";"/>'
  '</w:settings>')

w("word/fontTable.xml", HDR +
  '<w:fonts xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
  '<w:font w:name="Example Sans"><w:charset w:val="00"/><w:family w:val="swiss"/><w:pitch w:val="variable"/></w:font>'
  '<w:font w:name="Inter"><w:charset w:val="00"/><w:family w:val="swiss"/><w:pitch w:val="variable"/></w:font>'
  '</w:fonts>')

w("word/_rels/document.xml.rels", HDR +
  '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
  '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
  '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>'
  '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/fontTable" Target="fontTable.xml"/>'
  '<Relationship Id="rIdFooterA" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footerA.xml"/>'
  '<Relationship Id="rIdFooterB" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footerB.xml"/>'
  '<Relationship Id="rIdFooterC" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footerC.xml"/>'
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
  '<Override PartName="/word/footerA.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
  '<Override PartName="/word/footerB.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
  '<Override PartName="/word/footerC.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>'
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
  '<dc:title>Speisekarte A4 – Vorlage</dc:title><dc:creator>Example</dc:creator><dc:language>de-CH</dc:language>'
  '<dcterms:created xsi:type="dcterms:W3CDTF">2026-11-26T00:00:00Z</dcterms:created>'
  '<dcterms:modified xsi:type="dcterms:W3CDTF">2026-11-26T00:00:00Z</dcterms:modified>'
  '</cp:coreProperties>')
w("docProps/app.xml", HDR +
  '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
  'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
  '<Template>Normal.dotm</Template><Application>Microsoft Office Word</Application></Properties>')

# ---------- zip ----------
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

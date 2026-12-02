"""Page layout for rebuilding a PDF line by line on the grid of an original.

Coordinates are PDF points with y measured from the bottom of the page, exactly as inspect_pdf.py
reports them, so a baseline copied from the original lands on the same spot. Pages are drawn as SVG
and printed by headless Chrome: that gives baseline-exact placement together with real kerning and
OpenType features, which a plain PDF library does not.

Needs fontTools and Chrome or Chromium (set CHROME to its path if it is not found).
"""

import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
from html import escape
from pathlib import Path

from fontTools.ttLib import TTFont

CHROME_CANDIDATES = (
    '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
    '/Applications/Chromium.app/Contents/MacOS/Chromium',
    'google-chrome',
    'google-chrome-stable',
    'chromium',
    'chromium-browser',
    'chrome',
)


def find_chrome():
    candidates = (os.environ.get('CHROME'), *CHROME_CANDIDATES)
    for candidate in filter(None, candidates):
        path = candidate if Path(candidate).exists() else shutil.which(candidate)
        if path:
            return path
    raise SystemExit('Chrome or Chromium not found; set the CHROME environment variable to its path.')


def _face(key):
    """A face is a weight (400) or a (weight, 'italic') pair."""
    return key if isinstance(key, tuple) else (key, 'normal')


class Document:
    """Fonts, grid and typographic settings shared by all pages.

    fonts     face -> font file; a face is a weight such as 400, or (400, 'italic')
    size      page width and height in points
    cols      column name -> (left edge of the text, right-aligned quantity tab or None, right edge)
    sizes     font sizes of the text roles the helpers use: title, name, desc, head
    tracking  font size -> letter-spacing in points, for sizes the original sets tight or loose
    features  face -> OpenType feature tags to switch on, e.g. {400: ['tnum']}
    vectors   JSON written by inspect_pdf.py with the original's logos and icons as paths
    """

    def __init__(
        self,
        fonts,
        size=(595.32, 841.92),
        cols=None,
        sizes=None,
        tracking=None,
        features=None,
        vectors=None,
        family='Document',
        lang='en',
    ):
        self.fonts = {_face(key): Path(path) for key, path in fonts.items()}
        self.width, self.height = size
        self.cols = cols or {}
        self.sizes = {'title': 40.0, 'name': 14.0, 'desc': 9.0, 'head': 11.0, **(sizes or {})}
        self.tracking = tracking or {}
        self.features = {_face(key): list(tags) for key, tags in (features or {}).items()}
        self.vectors = json.loads(Path(vectors).read_text()) if vectors else {}
        self.family = family
        self.lang = lang
        self.pages = []
        # Gap between a name and its small suffix; measure it in the original (inspect_pdf.py reports it).
        self.suffix_gap = 3.6
        # Room wanted before a price or quantity. Less than this is reported as tight, not as an error.
        self.min_gap = 5.0
        # Widths are measured without kerning, so a line may read this much too wide and still fit.
        self.fit_tolerance = 1.0
        self._metrics = {}

    def _font(self, face):
        if face not in self._metrics:
            font = TTFont(self.fonts[face])
            substitutions = {}
            if 'GSUB' in font:
                gsub = font['GSUB'].table
                for record in gsub.FeatureList.FeatureRecord:
                    if record.FeatureTag in self.features.get(face, ()):
                        for index in record.Feature.LookupListIndex:
                            for subtable in gsub.LookupList.Lookup[index].SubTable:
                                mapping = getattr(getattr(subtable, 'ExtSubTable', subtable), 'mapping', {})
                                substitutions.update(mapping)
            self._metrics[face] = (
                font.getBestCmap(),
                font['hmtx'].metrics,
                font['head'].unitsPerEm,
                substitutions,
            )
        return self._metrics[face]

    def text_width(self, text, size, weight=400):
        """Unkerned advance width, an upper bound for the kerned line."""
        cmap, hmtx, upm, substitutions = self._font(_face(weight))
        missing = sorted({ch for ch in text if ord(ch) not in cmap})
        if missing:
            raise SystemExit(f'The font for {weight} has no glyph for {missing!r} (in {text!r}).')
        glyphs = [cmap[ord(ch)] for ch in text]
        glyphs = [substitutions.get(glyph, glyph) for glyph in glyphs]
        return sum(hmtx[glyph][0] for glyph in glyphs) * size / upm + self.tracking.get(size, 0) * len(text)

    def measure(self, col, content, size=None, suffix=None, qty=None, price=None, qty_shift=0):
        """Room a wording leaves on a row, in points; negative means it runs into the price or the edge.

        Takes what name() and desc() take and draws nothing, so candidate wordings can be tried in a loop.
        """
        x, tab, edge = self.cols[col]
        small = self.sizes['desc']
        size = size or self.sizes['name']
        spans = [(content, size, 400, 0)] if isinstance(content, str) else list(content)
        if suffix:
            spans.append((suffix, small, 400, self.suffix_gap))
        width = sum(self.text_width(span[0], span[1], span[2]) + span[3] for span in spans)
        limit = edge
        if price:
            limit = edge - self.text_width(price, small)
        if qty:
            limit = tab + qty_shift - self.text_width(qty, small)
        return limit - x - width

    def _font_face(self, face):
        weight, style = face
        path = self.fonts[face]
        kind = {'.otf': 'opentype', '.woff': 'woff', '.woff2': 'woff2'}.get(path.suffix.lower(), 'truetype')
        data = base64.b64encode(path.read_bytes()).decode()
        return (
            f"@font-face {{ font-family: '{self.family}'; font-weight: {weight}; font-style: {style}; "
            f"src: url(data:font/{path.suffix.lower().lstrip('.')};base64,{data}) format('{kind}'); }}"
        )

    def render(self, out, title=''):
        """Writes the pages to a PDF and reports the lines that do not fit their column."""
        problems = [f'page {i}: {msg}' for i, page in enumerate(self.pages, 1) for msg in page.problems]
        tight = [f'page {i}: {msg}' for i, page in enumerate(self.pages, 1) for msg in page.tight]
        html = f"""<!doctype html>
<html lang="{self.lang}">
<head>
<meta charset="utf-8">
<title>{escape(title)}</title>
<style>
{chr(10).join(self._font_face(face) for face in self.fonts)}
@page {{ size: {self.width}pt {self.height}pt; margin: 0; }}
html, body {{ margin: 0; padding: 0; }}
svg {{ display: block; width: {self.width}pt; height: {self.height}pt; break-after: page; }}
svg:last-child {{ break-after: auto; }}
text {{ font-family: '{self.family}'; font-kerning: normal; white-space: pre; }}
</style>
</head>
<body>{''.join(page.svg() for page in self.pages)}</body>
</html>"""
        out = Path(out).resolve()
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / 'page.html'
            source.write_text(html, encoding='utf-8')
            subprocess.run(
                [
                    find_chrome(),
                    '--headless=new',
                    '--disable-gpu',
                    '--no-pdf-header-footer',
                    f'--user-data-dir={tmp}/profile',
                    f'--print-to-pdf={out}',
                    source.as_uri(),
                ],
                check=True,
                capture_output=True,
            )
        print(f'wrote {out}')
        if tight:
            print('tight, built anyway (compare with the room the original leaves):\n' + '\n'.join(tight))
        if problems:
            print('does not fit:\n' + '\n'.join(problems))
            sys.exit(1)


class Page:
    """One page. Subclass it to add helpers of your own (a wine row with its icon, say)."""

    def __init__(self, doc):
        self.doc = doc
        self.items = []
        self.problems = []
        self.tight = []
        doc.pages.append(self)

    def text(self, x, y, content, size, weight=400, anchor='start', fill='#000'):
        """Places text with its baseline at y and returns its estimated width.

        content is a string or a list of (text, size, weight, dx[, rise[, kerned]]) spans:
        dx is extra space before the span, rise lifts it (superscripts), kerned=False sets it without kerning.
        """
        spans = [(content, size, weight, 0)] if isinstance(content, str) else content
        inner, width, risen = '', 0, 0
        for text, span_size, span_weight, dx, *rest in spans:
            if not text:
                continue
            rise = rest[0] if rest else 0
            kerned = rest[1] if len(rest) > 1 else True
            face_weight, face_style = _face(span_weight)
            tracking = self.doc.tracking.get(span_size)
            style = []
            if self.doc.features.get((face_weight, face_style)):
                tags = ', '.join(f"'{tag}'" for tag in self.doc.features[(face_weight, face_style)])
                style.append(f'font-feature-settings: {tags}')
            if not kerned:
                style.append('font-kerning: none')
            inner += (
                f'<tspan font-size="{span_size}" font-weight="{face_weight}"'
                + (' font-style="italic"' if face_style == 'italic' else '')
                + (f' dx="{dx}"' if dx else '')
                + (f' dy="{risen - rise:.2f}"' if rise != risen else '')
                + (f' letter-spacing="{tracking}"' if tracking else '')
                + (f' style="{"; ".join(style)}"' if style else '')
                + f'>{escape(text)}</tspan>'
            )
            risen = rise
            width += self.doc.text_width(text, span_size, span_weight) + dx
        self.items.append(
            f'<text x="{x:.2f}" y="{self.doc.height - y:.2f}" text-anchor="{anchor}" fill="{fill}">{inner}</text>'
        )
        return width

    def title(self, y, content, size=None, weight=400):
        """Text centred on the page, checked against the text area."""
        width = self.text(self.doc.width / 2, y, content, size or self.doc.sizes['title'], weight, anchor='middle')
        self._check(content, width, self._text_area())

    def centered(self, y, content, size=None, max_width=None):
        """A centred line of running text, checked against the text area."""
        size = size or self.doc.sizes['desc']
        width = self.text(self.doc.width / 2, y, content, size, anchor='middle')
        self._check(content, width, max_width or self._text_area())

    def head(self, col, y, content, right=None, suffix=None, unkerned=0, weight=700):
        """Section heading; suffix continues it in regular, right is a small unit at the column edge.

        The first `unkerned` characters skip kerning, for a pair the font kerns into a collision.
        """
        x, _, edge = self.doc.cols[col]
        size = self.doc.sizes['head']
        spans = [(content[:unkerned], size, weight, 0, 0, False), (content[unkerned:], size, weight, 0)]
        if suffix:
            spans.append((' ' + suffix, size, 400, 0))
        width = self.text(x, y, spans, size)
        if right:
            self.text(edge, y, right, self.doc.sizes['desc'], weight, 'end')
        self._check(content, width, edge - x)

    def row(self, col, y, content, size, suffix=None, qty=None, price=None, qty_shift=0):
        """One line: text, optional small suffix, quantity at the tab, price at the right edge."""
        x, tab, edge = self.doc.cols[col]
        small = self.doc.sizes['desc']
        spans = [(content, size, 400, 0)] if isinstance(content, str) else list(content)
        if suffix:
            spans.append((suffix, small, 400, self.doc.suffix_gap))
        width = self.text(x, y, spans, size)
        limit = edge
        if price:
            self.text(edge, y, price, small, anchor='end')
            limit = edge - self.doc.text_width(price, small)
        if qty:
            tab += qty_shift
            self.text(tab, y, qty, small, anchor='end')
            limit = tab - self.doc.text_width(qty, small)
        self._check(spans, width, limit - x, self.doc.min_gap if price or qty else 0)

    def name(self, col, y, content, suffix=None, qty=None, price=None, qty_shift=0):
        self.row(col, y, content, self.doc.sizes['name'], suffix, qty, price, qty_shift)

    def desc(self, col, y, content, suffix=None, qty=None, price=None):
        self.row(col, y, content, self.doc.sizes['desc'], suffix, qty, price)

    def box(self, col, top, bottom, pad=7.44, line=0.96):
        """Frame around a block of a column; top and bottom are the outer edges."""
        x, _, edge = self.doc.cols[col]
        self.items.append(
            f'<rect x="{x - pad + line / 2:.2f}" y="{self.doc.height - top + line / 2:.2f}" '
            f'width="{edge - x + 2 * pad - line:.2f}" height="{top - bottom - line:.2f}" '
            f'fill="none" stroke="#000" stroke-width="{line}"/>'
        )

    def rect(self, x, y, width, height, fill='#000'):
        """Filled rectangle with its lower left corner at x, y; a rule is a flat one."""
        self.items.append(
            f'<rect x="{x}" y="{self.doc.height - y - height:.2f}" width="{width}" height="{height}" fill="{fill}"/>'
        )

    def vector(self, name, x, y, width, height, fill='#000'):
        """A logo or icon from the vectors file, with its lower left corner at x, y."""
        shape = self.doc.vectors[name]
        box_width, box_height = shape['box']
        self.items.append(
            f'<path transform="translate({x} {self.doc.height - y:.2f}) '
            f'scale({width / box_width:.5f} {-height / box_height:.5f})" d="{shape["d"]}" fill="{fill}"'
            + (' fill-rule="evenodd"' if shape.get('evenodd') else '')
            + '/>'
        )

    def image(self, path, x, y, width, height):
        """A raster image, embedded, with its lower left corner at x, y."""
        path = Path(path)
        kind = {'.jpg': 'jpeg', '.jpeg': 'jpeg', '.svg': 'svg+xml'}.get(path.suffix.lower(), path.suffix.lower()[1:])
        data = base64.b64encode(path.read_bytes()).decode()
        self.items.append(
            f'<image x="{x}" y="{self.doc.height - y - height:.2f}" width="{width}" height="{height}" '
            f'preserveAspectRatio="none" href="data:image/{kind};base64,{data}"/>'
        )

    def _text_area(self):
        margin = min((col[0] for col in self.doc.cols.values()), default=0)
        return self.doc.width - 2 * margin

    def _check(self, content, width, available, gap=0):
        """available is the hard limit (the price, the column edge); gap is the room wanted before it."""
        label = content if isinstance(content, str) else ''.join(span[0] for span in content)
        if width > available + self.doc.fit_tolerance:
            self.problems.append(f'{width - available:5.1f}pt too wide: {label}')
        elif gap and width > available - gap:
            self.tight.append(f'{max(0, available - width):5.1f}pt of room, {gap:g} wanted: {label}')

    def svg(self):
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.doc.width} {self.doc.height}">'
            f'{"".join(self.items)}</svg>'
        )

"""Extracts everything needed to rebuild a PDF on its own grid.

Usage: python inspect_pdf.py original.pdf outdir [--font Regular.ttf --font Bold.ttf ...]

Writes into outdir:
  pages/p-N.png   page previews to look at
  text.txt        the text with spaces intact (take wording from here)
  layout.txt      per page: every text line with x, baseline y, size and weight; rules and frames;
                  where logos, icons and images sit; the left and right edges text aligns to
  vectors.json    logos and icons as SVG paths, ready for layout.Document(vectors=...)
  images/         embedded raster images
With --font it also reports which OpenType features the original uses (tabular figures, small caps, ...).

All coordinates are PDF points with y from the bottom of the page. Needs pypdf, fontTools and poppler.
"""

import argparse
import json
import re
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from pypdf import PdfReader
from pypdf.generic import ContentStream

IDENTITY = (1, 0, 0, 1, 0, 0)
PAINT = {'f': 'fill', 'F': 'fill', 'f*': 'fill', 'S': 'stroke', 's': 'stroke', 'B': 'fill+stroke', 'B*': 'fill+stroke'}


def multiply(m, n):
    """m applied first, then n (PDF row-vector convention)."""
    return (
        m[0] * n[0] + m[1] * n[2],
        m[0] * n[1] + m[1] * n[3],
        m[2] * n[0] + m[3] * n[2],
        m[2] * n[1] + m[3] * n[3],
        m[4] * n[0] + m[5] * n[2] + n[4],
        m[4] * n[1] + m[5] * n[3] + n[5],
    )


def bounds(matrix, x, y, w, h):
    points = [
        (px * matrix[0] + py * matrix[2] + matrix[4], px * matrix[1] + py * matrix[3] + matrix[5])
        for px, py in ((x, y), (x + w, y), (x, y + h), (x + w, y + h))
    ]
    xs, ys = [p[0] for p in points], [p[1] for p in points]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)


def run(*command):
    return subprocess.run(command, capture_output=True, text=True).stdout


def text_lines(page):
    """Text runs merged into lines: [x, baseline y, size, bold, text]."""
    runs = []

    def visit(text, cm, tm, font, size):
        if text and text.strip():
            matrix = multiply(tm, cm)
            name = str((font or {}).get('/BaseFont', ''))
            scale = (matrix[0] ** 2 + matrix[1] ** 2) ** 0.5
            runs.append([round(matrix[4], 2), round(matrix[5], 2), round(size * scale, 2), name, text])

    page.extract_text(visitor_text=visit)
    lines = []
    for x, y, size, font, text in runs:
        last = lines[-1] if lines else None
        if last and last[1] == y and last[2] == size and last[3] == font and last[0] < x < last[5] + size * 1.5:
            last[4] += text
            last[5] = x + len(text) * size * 0.5
        else:
            lines.append([x, y, size, font, text, x + len(text) * size * 0.5])
    return lines


def graphics(page, reader):
    """Painted rectangles and lines, and where each XObject (logo, icon, image) is drawn."""
    rects, lines, placements = [], [], []
    resources = page.get('/Resources', {})
    xobjects = resources.get('/XObject', {}) if resources else {}
    contents = page.get_contents()
    if contents is None:
        return rects, lines, placements
    ctm, stack, path, line_width = IDENTITY, [], [], 1.0
    for operands, operator in ContentStream(contents, reader).operations:
        op = operator.decode() if isinstance(operator, bytes) else operator
        if op == 'q':
            stack.append((ctm, line_width))
        elif op == 'Q' and stack:
            ctm, line_width = stack.pop()
        elif op == 'cm':
            ctm = multiply(tuple(float(v) for v in operands), ctm)
        elif op == 'w':
            line_width = float(operands[0])
        elif op == 're':
            path.append(('rect', bounds(ctm, *(float(v) for v in operands))))
        elif op in ('m', 'l'):
            px, py = float(operands[0]), float(operands[1])
            path.append((op, (px * ctm[0] + py * ctm[2] + ctm[4], px * ctm[1] + py * ctm[3] + ctm[5])))
        elif op in PAINT:
            for kind, value in path:
                if kind == 'rect':
                    rects.append((*value, PAINT[op], line_width))
            points = [value for kind, value in path if kind in ('m', 'l')]
            if 'stroke' in PAINT[op] and len(points) == 2:
                lines.append((*points[0], *points[1], line_width))
            path = []
        elif op in ('n', 'W', 'W*'):
            if op == 'n':
                path = []
        elif op == 'Do':
            name = str(operands[0])
            target = xobjects[name].get_object() if name in xobjects else {}
            if target.get('/Subtype') == '/Form':
                box = [float(v) for v in target.get('/BBox', [0, 0, 1, 1])]
                matrix = multiply(tuple(float(v) for v in target.get('/Matrix', IDENTITY)), ctm)
                placements.append((name[1:], 'vector', *bounds(matrix, box[0], box[1], box[2] - box[0], box[3] - box[1])))
            else:
                placements.append((name[1:], 'image', *bounds(ctm, 0, 0, 1, 1)))
    return rects, lines, placements


def form_path(form, reader):
    """A form XObject's outline as SVG path data in its own BBox space, plus anything it could not convert."""
    box = [float(v) for v in form.get('/BBox', [0, 0, 1, 1])]
    parts, pending, unsupported, evenodd, current = [], [], set(), False, (0.0, 0.0)
    for operands, operator in ContentStream(form, reader).operations:
        op = operator.decode() if isinstance(operator, bytes) else operator
        values = [float(v) - box[i % 2] for i, v in enumerate(operands)] if op in ('m', 'l', 'c', 'v', 'y') else []
        fmt = ' '.join(f'{v:g}' for v in values)
        if op == 'm':
            pending.append('M' + fmt)
            current = tuple(values)
        elif op == 'l':
            pending.append('L' + fmt)
            current = tuple(values)
        elif op == 'c':
            pending.append('C' + fmt)
            current = tuple(values[4:])
        elif op == 'v':
            pending.append('C' + ' '.join(f'{v:g}' for v in (*current, *values)))
            current = tuple(values[2:])
        elif op == 'y':
            pending.append('C' + ' '.join(f'{v:g}' for v in (*values, *values[2:])))
            current = tuple(values[2:])
        elif op == 'h':
            pending.append('Z')
        elif op == 're':
            x, y, w, h = (float(v) for v in operands)
            x, y = x - box[0], y - box[1]
            pending.append(f'M{x:g} {y:g} L{x + w:g} {y:g} L{x + w:g} {y + h:g} L{x:g} {y + h:g} Z')
        elif op in ('f', 'F', 'f*'):
            evenodd = evenodd or op == 'f*'
            parts += pending
            pending = []
        elif op == 'n':
            # A path ended without paint is a clip, not part of the drawing.
            pending = []
        elif op not in ('W', 'W*', 'q', 'Q', 'g', 'G', 'rg', 'RG', 'gs', 'w', 'j', 'J', 'M', 'd', 'i', 'ri'):
            # Strokes, nested transforms, text, shadings and images are not carried over.
            unsupported.add(op)
            pending = []
    return {
        'box': [round(box[2] - box[0], 4), round(box[3] - box[1], 4)],
        'd': ' '.join(parts),
        **({'evenodd': True} if evenodd else {}),
        **({'unsupported': sorted(unsupported)} if unsupported else {}),
    }


NUMBER = re.compile(r'[\d.,+\-–/%]+|\d+[A-Za-z]{1,2}')
UNITS = {'cl', 'dl', 'ml', 'l', 'g', 'kg', 'CHF', 'EUR', '€', 'Fr.'}


def edge_clusters(pdf):
    """Per page: left edges text starts at, right edges of free-standing numbers, gaps before small suffixes.

    The first two are the columns and tab stops; the third is the space between an item name and
    the small text right after it (allergen codes, a grape), for Document.suffix_gap.
    """
    html = run('pdftotext', '-bbox', str(pdf), '-')
    pages = []
    for chunk in html.split('<page ')[1:]:
        words = [
            (float(a), float(b), float(c), float(d), w)
            for a, b, c, d, w in re.findall(
                r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', chunk
            )
        ]
        rows = []
        for word in sorted(words, key=lambda w: w[3]):
            if rows and word[3] - rows[-1][-1][3] <= 1.5:
                rows[-1].append(word)
            else:
                rows.append([word])
        starts, right, suffix = Counter(), Counter(), Counter()
        for row in rows:
            row.sort()
            runs = [[row[0]]]
            for before, after in zip(row, row[1:]):
                height_before, height_after = before[3] - before[1], after[3] - after[1]
                gap = after[0] - before[2]
                if gap > max(8, 0.6 * height_after):
                    runs.append([after])
                else:
                    runs[-1].append(after)
                    if height_before - height_after > 1.5 and 0 < gap < 8:
                        suffix[round(gap, 1)] += 1
            for words_in_run in runs:
                texts = [w[4] for w in words_in_run]
                numeric = all(NUMBER.fullmatch(t) or t in UNITS for t in texts) and any(c.isdigit() for c in ''.join(texts))
                if numeric:
                    # A quantity and a price can stand close together: each ends at its own tab.
                    for before, after in zip(words_in_run, words_in_run[1:]):
                        if after[0] - before[2] > 4:
                            right[round(before[2], 1)] += 1
                    right[round(words_in_run[-1][2], 1)] += 1
                else:
                    starts[round(words_in_run[0][0], 1)] += 1
        pages.append((starts, right, suffix))
    return pages


def feature_usage(reader, font_paths):
    """Which OpenType substitutions the original's glyphs come from, per font and size."""
    from fontTools.ttLib import TTFont

    fonts = {}
    for path in font_paths:
        font = TTFont(path)
        produced, replaces = defaultdict(set), {}
        # Glyphs a plain character maps to are the default forms, whichever feature could also yield them.
        # Private-use code points do not count: fonts often give their alternates one.
        default = {g for cp, g in font.getBestCmap().items() if not (0xE000 <= cp <= 0xF8FF or cp >= 0xF0000)}
        if 'GSUB' in font:
            gsub = font['GSUB'].table
            for record in gsub.FeatureList.FeatureRecord:
                for index in record.Feature.LookupListIndex:
                    for subtable in gsub.LookupList.Lookup[index].SubTable:
                        mapping = getattr(getattr(subtable, 'ExtSubTable', subtable), 'mapping', None)
                        if isinstance(mapping, dict):
                            for source, glyph in mapping.items():
                                if glyph not in default and isinstance(glyph, str):
                                    produced[glyph].add(record.FeatureTag)
                                    replaces[(glyph, record.FeatureTag)] = source
        widths = font['hmtx'].metrics
        fonts[font['name'].getDebugName(6)] = (font.getGlyphOrder(), produced, Path(path).name, replaces, widths)

    usage, warnings, narrow = defaultdict(Counter), set(), defaultdict(dict)
    for page in reader.pages:
        resources = page.get('/Resources', {})
        page_fonts = resources.get('/Font', {}) if resources else {}
        contents = page.get_contents()
        if contents is None:
            continue
        current = None
        for operands, operator in ContentStream(contents, reader).operations:
            op = operator.decode() if isinstance(operator, bytes) else operator
            if op == 'Tf':
                current = (str(operands[0]), float(operands[1]))
            elif op in ('Tj', 'TJ') and current and current[0] in page_fonts:
                pdf_font = page_fonts[current[0]].get_object()
                base = str(pdf_font.get('/BaseFont', '')).lstrip('/').split('+')[-1]
                if pdf_font.get('/Subtype') != '/Type0' or base not in fonts:
                    continue
                order, produced, file_name, replaces, widths = fonts[base]
                strings = operands[0] if op == 'TJ' else [operands[0]]
                for item in strings:
                    raw = getattr(item, 'original_bytes', None)
                    if raw is None:
                        continue
                    for i in range(0, len(raw) - 1, 2):
                        gid = raw[i] << 8 | raw[i + 1]
                        if gid >= len(order):
                            warnings.add(f'{file_name} has fewer glyphs than the embedded {base}: wrong font version?')
                            continue
                        glyph = order[gid]
                        for tag in produced.get(glyph, ()):
                            if tag not in ('aalt', 'locl', 'ccmp'):
                                usage[(base, current[1])][tag] += 1
                                source = replaces[(glyph, tag)]
                                before, after = widths[source][0], widths[glyph][0]
                                if before and after < 0.6 * before:
                                    narrow[(base, tag)][source] = (before, after)
    # A variant far narrower than the glyph it replaces is rarely intended: the feature is likely
    # unfinished in that weight, and the original will show it (collapsed spaces, squeezed digits).
    for (base, tag), glyphs in sorted(narrow.items()):
        examples = ', '.join(f'{name} {before} -> {after}' for name, (before, after) in sorted(glyphs.items())[:4])
        warnings.add(
            f"'{tag}' looks broken in {base}: {len(glyphs)} of the glyphs it swaps in are under 60% of the width "
            f'they replace ({examples} units). Leave it off for this face and compare the original at 300 dpi.'
        )
    return usage, warnings


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('pdf', type=Path)
    parser.add_argument('outdir', type=Path)
    parser.add_argument('--font', action='append', default=[], help='font file used by the PDF (repeatable)')
    parser.add_argument('--dpi', type=int, default=80)
    args = parser.parse_args()

    out = args.outdir
    (out / 'pages').mkdir(parents=True, exist_ok=True)
    (out / 'images').mkdir(exist_ok=True)
    print(run('pdfinfo', str(args.pdf)).strip())
    print(run('pdffonts', str(args.pdf)).strip())
    run('pdftoppm', '-r', str(args.dpi), '-png', str(args.pdf), str(out / 'pages' / 'p'))
    (out / 'text.txt').write_text(run('pdftotext', '-layout', str(args.pdf), '-'))
    run('pdfimages', '-png', '-p', str(args.pdf), str(out / 'images' / 'img'))

    reader = PdfReader(args.pdf)
    edges = edge_clusters(args.pdf)
    vectors, report = {}, []
    all_graphics = [graphics(page, reader) for page in reader.pages]
    vector_spots = {(name, round(x, 1), w) for _, _, placed in all_graphics for name, kind, x, _, w, _ in placed if kind == 'vector'}
    for number, page in enumerate(reader.pages, 1):
        box = page.mediabox
        report.append(f'=== page {number}  {float(box.width):.2f} x {float(box.height):.2f}')
        report.append('--- text: x, baseline y, size, B=bold, text (spacing unreliable here; wording is in text.txt)')
        for x, y, size, font, text, _ in text_lines(page):
            bold = 'B' if re.search(r'bold|black|heavy|semi', font, re.I) else ' '
            italic = 'I' if re.search(r'italic|oblique', font, re.I) else ' '
            report.append(f'{x:8.2f} {y:8.2f} {size:6.2f} {bold}{italic} {text!r}')
        rects, lines, placements = all_graphics[number - 1]
        page_area = float(box.width) * float(box.height)
        shown = sorted({r for r in rects if r[2] * r[3] < page_area * 0.9})
        if shown:
            report.append('--- rectangles: x, y (lower left), width, height, paint, line width')
            report += [f'{x:8.2f} {y:8.2f} {w:8.2f} {h:8.2f}  {paint} {lw:g}' for x, y, w, h, paint, lw in shown]
        if lines:
            report.append('--- lines: x1, y1, x2, y2, line width')
            report += [f'{a:8.2f} {b:8.2f} {c:8.2f} {d:8.2f}  {lw:g}' for a, b, c, d, lw in lines]
        if placements:
            report.append('--- logos, icons, images: name, kind, x, y (lower left), width, height')
            for name, kind, x, y, w, h in placements:
                note = ''
                if kind == 'image':
                    twins = sorted({v for v, vx, vw in vector_spots if abs(vx - x) < 1.5 and abs(vw - w) < 0.25 * w})
                    if twins:
                        note = f'   sits where {", ".join(twins)} sit: probably one of them pasted as a picture'
                report.append(f'{name:12s} {kind:6s} {x:8.2f} {y:8.2f} {w:8.2f} {h:8.2f}{note}')
        starts, right, suffix = edges[number - 1] if number <= len(edges) else ({}, {}, {})
        common = [f'{x:g} ({n}x)' for x, n in sorted(starts.items()) if n >= 3]
        if common:
            report.append('--- left edges text starts at: ' + ', '.join(common))
        common = [f'{x:g} ({n}x)' for x, n in sorted(right.items()) if n >= 2]
        if common:
            report.append('--- right edges free-standing numbers end at: ' + ', '.join(common))
        common = [f'{x:g} ({n}x)' for x, n in sorted(suffix.items()) if n >= 2]
        if common:
            report.append('--- gap between a name and the small text after it: ' + ', '.join(common))
        resources = page.get('/Resources', {})
        for name, ref in (resources.get('/XObject', {}) if resources else {}).items():
            target = ref.get_object()
            if target.get('/Subtype') == '/Form' and name[1:] not in vectors:
                vectors[name[1:]] = form_path(target, reader)
    (out / 'layout.txt').write_text('\n'.join(report) + '\n')
    (out / 'vectors.json').write_text(json.dumps(vectors, indent=1))

    print(f'\n{len(reader.pages)} pages -> {out}/pages, layout.txt, text.txt')
    for name, shape in vectors.items():
        note = f"  NOT fully converted, uses {shape['unsupported']}" if shape.get('unsupported') else ''
        print(f'vector {name}: box {shape["box"]}, {len(shape["d"])} chars of path{note}')
    if args.font:
        usage, warnings = feature_usage(reader, args.font)
        for (base, size), tags in sorted(usage.items()):
            print(f'features in {base} at {size:g}pt: ' + ', '.join(f'{tag} ({n} glyphs)' for tag, n in tags.most_common()))
        if not usage:
            print('no OpenType feature glyphs found (or the fonts do not match the embedded ones)')
        for warning in sorted(warnings):
            print('WARNING', warning)


if __name__ == '__main__':
    main()

"""Checks a rebuilt PDF against the original it was rebuilt from.

Usage: python compare_pdf.py original.pdf rebuilt.pdf [--out dir] [--tolerance 0.8]

Text that did not change in translation (names, numbers, prices) should sit exactly where it sat
before, so those pieces are the measuring stick: the script pairs every run of words that is
identical in both files and reports how far apart they are, with the largest offset to quote in the
hand-over. It also estimates letter-spacing the original applies per kind of text, lists words that
reach past the original's right edge, and with --out writes side-by-side page images to look at.
Needs poppler; Pillow for --out.
"""

import argparse
import re
import subprocess
from collections import defaultdict
from html import unescape
from pathlib import Path

WORD = re.compile(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>')


def load(pdf):
    """Per page: runs of words, a run ending where the gap is wider than a word space could be."""
    html = subprocess.run(['pdftotext', '-bbox', str(pdf), '-'], capture_output=True, text=True).stdout
    pages = []
    for chunk in html.split('<page ')[1:]:
        words = [(float(a), float(b), float(c), float(d), unescape(w)) for a, b, c, d, w in WORD.findall(chunk)]
        # Words of one line share a baseline but not a box bottom (a small suffix after a large name
        # ends higher), so lines are gathered with a tolerance rather than by equal bottoms.
        rows = []
        for word in sorted(words, key=lambda w: w[3]):
            if rows and word[3] - rows[-1][-1][3] <= 1.5:
                rows[-1].append(word)
            else:
                rows.append([word])
        runs = []
        for row in rows:
            row.sort()
            current = [row[0]]
            for word in row[1:]:
                gap = word[0] - current[-1][2]
                if gap > 1.2 * (word[3] - word[1]):
                    runs.append(current)
                    current = [word]
                else:
                    current.append(word)
            runs.append(current)
        pages.append({'words': words, 'runs': runs})
    return pages


def text_of(run):
    return ' '.join(word[4] for word in run)


def side_by_side(original, rebuilt, out, dpi):
    from PIL import Image

    out.mkdir(parents=True, exist_ok=True)
    for name, pdf in (('o', original), ('n', rebuilt)):
        subprocess.run(['pdftoppm', '-r', str(dpi), '-png', str(pdf), str(out / name)], check=True)
    for left in sorted(out.glob('o-*.png')):
        right = out / left.name.replace('o-', 'n-', 1)
        if not right.exists():
            continue
        a, b = Image.open(left), Image.open(right)
        sheet = Image.new('RGB', (a.width * 2 + 12, a.height), '#d00')
        sheet.paste(a, (0, 0))
        sheet.paste(b, (a.width + 12, 0))
        sheet.save(out / left.name.replace('o-', 'side-', 1))
        left.unlink()
        right.unlink()
    print(f'side-by-side pages (original left, rebuilt right): {out}/side-*.png')


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('original', type=Path)
    parser.add_argument('rebuilt', type=Path)
    parser.add_argument('--out', type=Path, help='directory for side-by-side page images')
    parser.add_argument('--tolerance', type=float, default=0.8, help='allowed offset in points')
    parser.add_argument('--dpi', type=int, default=100)
    args = parser.parse_args()

    old, new = load(args.original), load(args.rebuilt)
    print(f'pages: original {len(old)}, rebuilt {len(new)}')
    if len(old) != len(new):
        print('PAGE COUNT DIFFERS')

    compared, changed, offsets, drift, past_edge = 0, 0, [], defaultdict(list), []
    limit = max((word[2] for page in old for word in page['words']), default=0) + 1
    for number, (page_old, page_new) in enumerate(zip(old, new), 1):
        by_text = defaultdict(list)
        for run in page_old['runs']:
            by_text[text_of(run)].append(run)
        for run in page_new['runs']:
            candidates = [
                other
                for other in by_text.get(text_of(run), ())
                if abs(other[0][3] - run[0][3]) < 1.5 and abs(other[0][0] - run[0][0]) < 20
            ]
            if not candidates:
                changed += 1
                continue
            other = min(candidates, key=lambda o: abs(o[0][0] - run[0][0]) + abs(o[0][3] - run[0][3]))
            compared += 1
            for a, b in zip(run, other):
                dx_left, dx_right, dy = a[0] - b[0], a[2] - b[2], a[3] - b[3]
                offsets.append((max(abs(dx_left), abs(dx_right), abs(dy)), number, a[4], dx_left, dx_right, dy))
            characters = len(text_of(run))
            if characters >= 6:
                height = round(run[0][3] - run[0][1])
                per_character = ((run[-1][2] - run[0][0]) - (other[-1][2] - other[0][0])) / characters
                drift[height].append((per_character, text_of(run)))
        past_edge += [(number, word[4], word[2]) for word in page_new['words'] if word[2] > limit]

    print(f'unchanged runs of text compared: {compared}  (runs with new wording, not comparable: {changed})')
    if offsets:
        worst = max(offsets)
        print(f'largest offset among them: {worst[0]:.2f}pt ({worst[2]!r} on page {worst[1]})')
    offenders = [o for o in offsets if o[0] > args.tolerance]
    if offenders:
        print(f'words more than {args.tolerance}pt off (page, word, left dx, right dx, dy):')
        for _, number, word, dx_left, dx_right, dy in offenders[:60]:
            print(f'  p{number} {word!r:28} {dx_left:+6.2f} {dx_right:+6.2f} {dy:+6.2f}')
        if len(offenders) > 60:
            print(f'  ... and {len(offenders) - 60} more')
    elif offsets:
        print(f'all of them within {args.tolerance}pt')

    for height, samples in sorted(drift.items()):
        per_character = sum(value for value, _ in samples) / len(samples)
        if len(samples) < 3 or abs(per_character) <= 0.03:
            continue
        example = max(samples, key=lambda sample: len(sample[1]))[1]
        print(
            f'lines like {example!r} (boxes about {height}pt tall) are {abs(per_character):.2f}pt per character '
            f'{"wider" if per_character > 0 else "narrower"} than the original: change the tracking of that '
            f'font size by {-per_character:+.2f}, or check its OpenType features'
        )
    if past_edge:
        print(f'words reaching past {limit:.1f}, the right edge of the original text (page, word, right edge):')
        for number, word, edge in past_edge[:30]:
            print(f'  p{number} {word!r} {edge:.1f}')
    if args.out:
        side_by_side(args.original, args.rebuilt, args.out, args.dpi)


if __name__ == '__main__':
    main()

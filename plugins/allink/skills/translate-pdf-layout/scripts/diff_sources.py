"""Shows what changed between two versions of an original, for updating a translation that exists.

Usage: python diff_sources.py old.pdf new.pdf

Prints, per page, the pieces of text that were removed, added (with the x and baseline y to build
them at) and moved (with the distance, so the baseline in the build script can be shifted by it).
A text-diff tool shows the first two only: a line added in a column pushes everything below it,
and those moved lines need new positions in the translation too.
Coordinates are PDF points with y from the bottom. Needs pypdf and poppler.
"""

import argparse
from collections import defaultdict
from pathlib import Path

from pypdf import PdfReader

from compare_pdf import load, text_of
from inspect_pdf import text_lines


def baselines(pdf):
    """Per page: (x, baseline y) of every text line, to turn a box from pdftotext into a baseline."""
    reader = PdfReader(pdf)
    return [(float(page.mediabox.height), [(line[0], line[1]) for line in text_lines(page)]) for page in reader.pages]


def baseline_of(run, page_height, lines):
    """The baseline of a run of words: the text line that starts at its left edge inside its box."""
    x, top, bottom = run[0][0], page_height - run[0][1], page_height - run[0][3]
    inside = [y for line_x, y in lines if abs(line_x - x) < 1.5 and bottom - 0.5 <= y <= top]
    return max(inside) if inside else bottom


def main():
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('old', type=Path)
    parser.add_argument('new', type=Path)
    parser.add_argument('--tolerance', type=float, default=0.3, help='movement below this is ignored')
    args = parser.parse_args()

    old, new = load(args.old), load(args.new)
    lines_old, lines_new = baselines(args.old), baselines(args.new)
    if len(old) != len(new):
        print(f'PAGE COUNT CHANGED: {len(old)} -> {len(new)}; pages are compared in order')
    changes = 0
    for number, (page_old, page_new) in enumerate(zip(old, new), 1):
        height_old, base_old = lines_old[number - 1]
        height_new, base_new = lines_new[number - 1]
        before, after = defaultdict(list), defaultdict(list)
        for run in page_old['runs']:
            before[text_of(run)].append(run)
        for run in page_new['runs']:
            after[text_of(run)].append(run)
        report = []
        for text in sorted(set(before) | set(after)):
            # Identical pieces are paired top to bottom within a column, so three equal lines stay three.
            key = lambda run: (round(run[0][0] / 20), run[0][3])
            runs_old, runs_new = sorted(before.get(text, []), key=key), sorted(after.get(text, []), key=key)
            for a, b in zip(runs_old, runs_new):
                dx, dy = b[0][0] - a[0][0], -(b[0][3] - a[0][3])
                if max(abs(dx), abs(dy)) > args.tolerance:
                    y = baseline_of(b, height_new, base_new)
                    shift = f'y {dy:+.2f}' + (f', x {dx:+.2f}' if abs(dx) > args.tolerance else '')
                    report.append((-y, f'  moved    {shift:16s} now at x {b[0][0]:7.2f}  y {y:7.2f}  {text!r}'))
            for run in runs_old[len(runs_new) :]:
                y = baseline_of(run, height_old, base_old)
                report.append((-y, f'  removed  {"":16s} was at x {run[0][0]:7.2f}  y {y:7.2f}  {text!r}'))
            for run in runs_new[len(runs_old) :]:
                y = baseline_of(run, height_new, base_new)
                report.append((-y, f'  added    {"":16s}        x {run[0][0]:7.2f}  y {y:7.2f}  {text!r}'))
        if report:
            changes += len(report)
            print(f'page {number}')
            print('\n'.join(line for _, line in sorted(report)))
    print(f'{changes} changes' if changes else 'no changes in wording or position')


if __name__ == '__main__':
    main()

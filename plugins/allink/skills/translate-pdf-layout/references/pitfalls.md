# Pitfalls from real jobs

Each of these cost time once. Read the one that matches what the comparison shows.

## An OpenType feature is on in the original

Symptom: unchanged lines drift further right or left with every word or digit, or prices do not
line up the way they do in the original.

`inspect_pdf.py --font ...` reports features by looking at which glyph variants the PDF uses (it can
do this because Word and Chrome keep the font's glyph numbering in the subset). `tnum` means tabular
figures: digits, and in some fonts also the space, comma and full stop, switch to fixed-width
variants. Switch it on with `Document(features={400: ['tnum']})` and the widths match again.

The report only works with the same font version the PDF was made with. A warning about the glyph
count, or feature names that make no sense, means you have a different build of the font.

## A feature is broken in one weight

Symptom: after switching a feature on, one weight looks wrong (headings with collapsed spaces,
squeezed digits), or the original itself looks wrong there.

Fonts in development often have a feature finished in Regular and not in Bold. Compare the glyph
widths in both weights with fontTools (`font['hmtx'].metrics['space']` against the substituted
glyph's). If one weight's variants are clearly too narrow, the original PDF is showing that defect:
leave the feature off for that face, set the text normally, and report the font defect to the user
with the numbers. Do not reproduce a defect because it is "what the original has".

## Kerning collides around an apostrophe or quote

Symptom: an apostrophe sits on top of its neighbours in a heading (L’A, d’A), usually in bold.

The font kerns letter+apostrophe and apostrophe+letter separately and the two add up. Word often
does not apply these pairs, so the original looks fine. Use `head(..., unkerned=n)` for the first n
characters, or a span with `kerned=False` inside any line (example in `layout-api.md`), and check
the spot at 300 dpi. Translations add apostrophes the original never had (French l’, d’, Italian
l’, dell’), so look at every bold one.

## One text style is set tight or loose

Symptom: `compare_pdf.py` says text of one height is consistently wider or narrower per character
while other sizes match.

That is letter-spacing in the template. Add it to `Document(tracking={size: value})` using the
measured font size, rebuild and adjust once more. Sizes that match within a few hundredths of a
point need nothing.

## A quantity or price sits off the tab

Symptom: one row's quantity collides with a wide price ("33 cl / 50 cl" next to "6.5 / 9.5").

The original moved that one by hand. Use `qty_shift` on that row with the difference between its
right edge in `layout.txt` and the tab.

## The original is inconsistent

Prices on the description line for some items and on the name line for others, a block two points
higher than its neighbour, different gaps before allergen codes, one price set with tighter spaces
than all the others (it then shows as a single word about a point off; leave it). Keep positions as they are, because
the two language versions will be compared side by side, but do normalise things that are invisible
as a decision and visible as noise (the gap before a small suffix). Mention the inconsistencies you
kept; the user may want them fixed in both versions.

## Small things

- Chrome rounds the page to whole pixels, so A4 comes out 0.1 mm narrower than Word's. Mention it if
  the file goes to print with trim; otherwise it does not matter.
- Chrome needs its own `--user-data-dir` when the user's Chrome is running; `layout.py` handles it.
- Fonts are embedded in the HTML as data URIs, because a `file://` font beside a `file://` page is
  blocked in some setups.
- A character the font does not have stops the build with a message naming it. Typographic
  apostrophes (’) and guillemets are usually there; check before substituting.
- Text set in a vector shape (a wordmark) is a path, not text. It comes over in `vectors.json` and
  stays in the original language, which is right for logos.
- Two-line titles are two `title` calls at the two original baselines.
- If a page has more lines after translation than before, rework the wording first. Only when that
  fails, move the block: shift every baseline below it by the same amount and say so.

---
name: indesign-to-word-template
description: Convert an InDesign layout (IDML + PDF export, plus fonts and linked assets) into a Word template (.dotx) that non-designers can edit, such as restaurant menus, wine lists, price lists and multi-column print documents. Use this skill whenever the user uploads .idml/.indd files, an InDesign PDF, or font files and wants a Word template, Word version, .dotx or "editable in Word" version of the layout, or wants to update a template they made this way. Also use it when the user reports Word problems with a custom font (clipped letters, merged letters, wrong spacing, OpenType features not working).
---

# InDesign → Word template (.dotx)

This skill captures a workflow that was worked out over a real project (restaurant menu + wine list
for a Swiss client). It produces a `.dotx` built from raw WordprocessingML with Python, verified by
rendering it with LibreOffice and comparing it against the InDesign PDF page by page.

Load the `docx` skill first (in Claude Code usually `anthropic-skills:docx`) for validation and
rendering commands; its folder holds `scripts/office/validate.py`. Then read this file fully. Read `references/ooxml-snippets.md` before writing XML, and
look at the two complete working builders when you start coding: `references/example-builder-wine.py` (symbols, AutoText, first-page footer) and `references/example-builder-menu.py` (boxes, footer variants, two section rows on one page).

## What the user typically uploads
- `.idml` (the one you can actually read; `.indd` is binary — ignore it)
- PDF export (the visual reference)
- Font files (`.otf`/`.ttf`), `AdobeFnt*.lst` (font list, not needed), linked images/logos (`.ai` files are PDFs)

The user often **does not have Word**. Previews (macOS Quick Look, browser/app previews) ignore
installed fonts and many Word features, so they are not a valid test. Say this early, and when a
real check is needed, build a small test `.docx` for them to open in desktop Word (see "Testing").

Tools needed: LibreOffice (`soffice`; on macOS `scripts/compare_pages.sh` also finds it in
`/Applications`, or set `SOFFICE`), poppler (`pdftoppm`, `pdfinfo`) and `uv`. Check them before
starting; if one is missing, install it with Homebrew (`brew install poppler uv`,
`brew install --cask libreoffice`) or ask the user to.

Run every Python script through `uv`, which fetches the packages on first use, so nothing is
installed into a Python environment:

```bash
uv run --no-project --with fonttools --with freetype-py --with pillow --with uharfbuzz python scripts/<script>.py ...
```

The builders need only the standard library (`uv run --no-project python builder.py out.dotx`).
The docx skill's validator needs `--with defusedxml --with lxml`.

## Workflow

1. **Inspect** — run `scripts/inspect_idml.py <unzipped-idml-dir>`. It prints page geometry
   (margins, columns), paragraph/character styles, local overrides, OpenType settings, stroked frames
   (boxes) and text frames placed off-page. Render the PDF (`pdftoppm -r 80`) and look at every page.
2. **Font QA** — install the fonts (macOS: `~/Library/Fonts`; Linux: `~/.fonts`, then `fc-cache -f`) and run `scripts/font_qa.py <font files>`.
   Report problems to the user as concrete, actionable notes for the type designer (see "Font problems").
3. **Decide the Word structure** (see "Layout mapping") and write the builder, starting from the
   closest example in `references/`.
4. **Render and compare** — build a `.docx` copy (same content, document content type) for
   LibreOffice, convert to PDF, and make side-by-side images against the original
   (`scripts/compare_pages.sh built.docx original.pdf prefix`). Tune spacing until positions match within a few points. Check page count.
5. **Deliver** the `.dotx` (content type `...wordprocessingml.template.main+xml`), validated with the
   docx skill's `validate.py`. Summarise in plain language: what maps to what, how staff use it,
   which fonts to install, and any font/content issues found.
6. **Content QA** — while transcribing, collect typos and inconsistencies but **do not fix them**
   unless asked; the user forwards them to their client. Offer the list (in German if the client is
   Swiss/German-speaking; Swiss spelling uses "ss", never "ß").

## Layout mapping (InDesign → Word)

| InDesign | Word |
|---|---|
| Master page margins/columns | Section `pgMar` + `cols` (A4: 11906×16838 twips; 1 pt = 20 twips) |
| Title frame spanning both columns | One-column section (`nextPage`), then a `continuous` two-column section on the same page |
| Two separate text frames (left/right) | Column break (`<w:br w:type="column"/>`) at the start of the first right-column paragraph |
| Two rows of column pairs on one page (e.g. Desserts/Glacé, then Kaffee/Tee aligned) | Two consecutive 2-column sections separated by a `continuous` break |
| Paragraph styles | Word styles with the same names where sensible; use built-in `Title`/`Subtitle` (they show as "Titel"/"Untertitel" in German Word) |
| Character style for small prices/info | Character style (e.g. "Text Klein", 9 pt) |
| Tab stops / right-indent tab | Real tab stops; price at a right tab exactly at the column edge |
| Logo on the master | Floating picture in the footer, positioned relative to the page (SVG + PNG fallback) |
| Background colour | Full-page rectangle in the header (behind text) — not `w:background`, which doesn't print by default |
| Content pinned to the bottom of page 1 (legends, notes) | First-page footer (`titlePg`) |
| Stroked rectangles around items | Paragraph borders (`pBdr`) on dedicated styles ("Gericht Box", "Beschreibung Box"); identical borders on consecutive paragraphs merge into one box |
| Different footers per page group (logo on some pages only) | Separate footer parts referenced from the first section of each page group (later sections inherit) |
| Small text frames hanging off the page edge | Ask/flag; if kept, move ≥ 5 mm inside the edge so office printers don't clip it |

Rules that save time:
- Give the **first paragraph at the top of each column `w:before="0"` directly**; Word doesn't
  reliably suppress space before after a continuous section break.
- Only use `<w:suppressSpBfAfterPgBrk/>` if no page has a second row of 2-column sections; otherwise
  remove it and rely on the explicit `before=0` rule above (otherwise aligned rows drift).
- Use manual line breaks (`<w:br/>`, Shift+Enter) for two-line item names, exactly where InDesign breaks them.
- Set `<w:next>` on styles so Enter produces the right next style (dish → description → dish …).
- Keep all formatting in styles; local overrides only where the original has them (e.g. tighter tracking on one long name).
- Text colour on coloured paper: pure black `000000` (prints with K only on office printers).
- Language `de-CH` for Swiss clients; enable auto-hyphenation but `suppressAutoHyphens` on item names.

## Line spacing — the most important lesson

InDesign uses fixed leading (e.g. 14 pt on 14 pt type). Word decides where the baseline sits from
the font's vertical metrics, and clips glyphs that stick out of the line box. Consequences:

- **Never copy InDesign's leading 1:1 as "exactly" spacing.** With exact spacing ≈ font size, capital
  umlauts (Ä Ö Ü) get clipped at the top in Word.
- Choose exact line heights ≈ **1.2 × font size** (14 pt → 17 pt, 9 pt → 11 pt, 40 pt → 49 pt,
  61 pt → 75 pt). Check with `scripts/font_qa.py`, which prints the minimum safe exact line height
  for the font's current metrics.
- Exact spacing (not "single") keeps the layout stable when the designer later fixes the font's metrics.
- Compensate the looser lines with smaller "space before" so single-line item pitch matches the PDF.
  Multi-line names will be slightly more open than in InDesign — tell the user, it's unavoidable.

## Font problems to detect and report

Run `scripts/font_qa.py` and translate findings into plain notes for the type designer:

1. **Descent too small** (`usWinDescent`/`hhea descender` smaller than real descenders, e.g. 171 vs
   g/p/y at 216): Word cuts off the bottom of g, p, y, regardless of line spacing. Fix in the font:
   set win/hhea/typo descender ≥ the deepest Latin glyph (~250). Cannot be fixed in Word.
2. **Huge metrics** (e.g. winAscent+winDescent ≈ 2.5 em, typical of Inter-derived fonts): Word's
   "single" spacing becomes enormous → must use exact spacing (see above).
3. **Kerning not scaled** after changing units-per-em (e.g. pairs copied from a 2048-UPM source into a
   1000-UPM font → twice too strong; symptom: apostrophe merging into "A" in "L'Atelier"). InDesign
   documents using *Optical* kerning hide this; Word always uses the font's pairs. Workaround: turn
   kerning off for that weight (make that style *not* based on Normal and leave out `w:kern`). Fix:
   scale kerning by newUPM/oldUPM.
4. **Wrong space width** in one weight (e.g. Bold space 0.485 em vs Regular 0.281 em) → gappy words.
5. **Symbols only reachable via OpenType** (e.g. `dlig` turning "(RW)" into a wine glyph, no Unicode
   codepoint) — see "Symbols".

## Symbols (icons inside text)

Options, in order of robustness:
1. **Small inline vector images** cut from the font's glyph outlines (`scripts/glyph_to_svg.py`),
   SVG with PNG fallback, sized like the glyph at the text size. Works in every Word version,
   Word for the web and previews. Store each symbol as an **AutoText** entry (glossary part) so staff
   can insert it (Mac: Insert › AutoText; Windows: Insert › Quick Parts › AutoText); copy/paste also works.
   This is what the client chose in the end.
2. Unicode/PUA characters in the font — works wherever the font is installed.
3. OpenType ligatures (`<w14:ligatures w14:val="all"/>`) — works in desktop Word only; fails in
   previews/web/old font versions, and when it fails the wider text breaks the tab layout. In one test
   it worked as direct formatting but not via the template's styles; cause was never isolated.

## Testing when the user has no Word

Build tiny diagnostic `.docx` files with numbered rows, each row varying one factor, and ask for a
screenshot from desktop Word. Examples used before: symbol variants (ligature / Unicode / image);
ligature setting via direct formatting vs character style vs paragraph style vs kerning on vs
letter-spacing vs language. Include a "font check" line so you can see whether the real font is used.

## Things that went wrong before (avoid)

- Forgot to write the final files before running out of steps → always write them into the user's
  folder early and present the files *before* writing the long summary.
- Assumed a preview showed real Word rendering → it didn't (fonts substituted, features ignored).
- Normalised client content (removed stray lines, fixed typos) → the user wanted content untouched; list issues instead.
- `rPr`/`pPr` child order: the validator catches `pPr` order errors (e.g. `tabs` must come before
  `suppressAutoHyphens`, `spacing` before `jc`). Keep `rPr` in schema order too (`rFonts, b, …, spacing, w, kern, position, sz, szCs, …, lang`, then `w14:*`).

## Deliverable checklist
- [ ] `.dotx` validates; page count matches the PDF
- [ ] Side-by-side comparison of every page looked at
- [ ] Fonts listed for installation (exact files/versions)
- [ ] Font issues written as designer-ready notes
- [ ] How-to for staff: styles, Tab rules (Name ⇥ Info ⇥ Price; two tabs if no info), Shift+Enter, symbols/AutoText, footers
- [ ] Content issues listed separately, not fixed

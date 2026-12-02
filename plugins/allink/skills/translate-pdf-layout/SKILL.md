---
name: translate-pdf-layout
description: Translate a designed PDF into another language and rebuild it as a new PDF on the same grid, with the same fonts, logo, icons and spacing, so the two versions can sit side by side. Made for restaurant menus, wine cards, drinks and price lists, and works for any text-led print PDF exported from Word or InDesign (flyers, one-pagers, programmes, house rules). Use this skill whenever the user gives a PDF and asks to translate and recreate it, wants an English/French/Italian/German version of a menu or card "in the same layout", asks for a language version of a print document they only have as PDF, or wants to change the wording of such a PDF without the layout moving. Use it even when they only say "translate this PDF" and the file is a designed layout rather than running text. Also use it when a new version of an original arrives ("they changed the menu", "v2 of the wine card") and a translation made this way has to follow.
---

# Translate a PDF and rebuild it on its own grid

The result is a new PDF in the target language where every line sits on the baseline it had in the
original, set in the original fonts, with logos and icons carried over as vectors. Next to it you
leave a small build script, because copy changes after a translation are certain and each one should
be a one-line edit.

The approach in one sentence: read exact positions out of the original, write each translated line
at those positions as SVG text, print the pages to PDF with headless Chrome, then measure the result
against the original.

Why this way: a translated line is a different length, so editing the original PDF in place does not
work, and reflowing the text in Word or HTML moves everything. Placing lines by baseline keeps the
grid. SVG through Chrome is used rather than a PDF library because it positions by baseline *and*
applies the font's kerning and OpenType features, which is what makes the type look like the original.

## What you need

- The original PDF with real text (check `pdffonts`; a scan with no fonts needs OCR first and will
  not reach this quality, say so).
- The font files (`.ttf`/`.otf`). The fonts embedded in a PDF are subsets holding only the letters the
  original used, so new wording cannot be set from them. If the user says the fonts are installed,
  look in `~/Library/Fonts`, `/Library/Fonts`, `~/.fonts`; if you find several copies, compare them
  (`md5`, name table version) and use the one the user pointed to. If you cannot find them, ask.
- `uv`, poppler (`pdftotext`, `pdftoppm`, `pdfinfo`, `pdffonts`, `pdfimages`) and Chrome or
  Chromium. Check them before starting; if one is missing, install it with Homebrew
  (`brew install uv poppler`, `brew install --cask google-chrome`) or ask the user to. If Chrome
  cannot be installed, run `uvx playwright install chromium` and point the `CHROME` environment
  variable at that binary; if that is not possible either, tell the user this needs a machine with
  Chrome.
- Run every Python script, the build script included, through `uv`, which fetches the packages on
  first use, so nothing is installed into a Python environment:
  `uv run --no-project --with pypdf --with fonttools --with pillow python <script> ...`

The target language is usually obvious from the request or the project (a site's second language).
Ask only when it is not.

## Workflow

### 1. Inspect

```bash
uv run --no-project --with pypdf --with fonttools --with pillow python scripts/inspect_pdf.py original.pdf work/ --font Regular.ttf --font Bold.ttf
```

Then **look at every page image** in `work/pages/`. The numbers tell you where things are; only the
pictures tell you what they are (a legend, a framed special, an icon in front of a row).

From `work/layout.txt` and the console output, write down before translating:

- **The grid**: the left edge of each column and the right edges free-standing numbers end at
  (prices, quantity tabs). They are listed per page; the real ones repeat across pages.
- **The gap before small suffixes** (allergen codes or a grape right after a name), also listed per
  page. Set `doc.suffix_gap` to the most common value; where the original uses several, pick one and
  say so.
- **The text roles and their sizes**: page title, section heading, item name, description, footer.
  Word exports sizes like 13.98 for 14; keep the measured value.
- **Frames and rules**: Word draws a frame as a stack of thin filled rectangles; take the outer
  edges from their minimum and maximum.
- **Logos and icons**: every vector shape is in `work/vectors.json` under the name the PDF gave it,
  with its position and size on each page in `layout.txt`. Work out which is which from the page
  images. A shape reported as "NOT fully converted" uses strokes, gradients or text: ask the user for
  the SVG, or place a high-resolution crop with `Page.image`.
- **Raster images**: small ones are often an icon that was pasted as a picture while its siblings
  are vectors; `layout.txt` says so when one sits where vector icons sit. Crop it at 600 dpi to see
  which icon it is, use the vector for all of them, and mention it.
- **OpenType features** the original uses (tabular figures, small caps), reported per font and size.
  A warning that a feature "looks broken" in one weight means the original shows a font defect
  there: see `references/pitfalls.md` before deciding what to reproduce.

Take wording from `work/text.txt`. The text in `layout.txt` is for finding lines; it loses spaces.

### 2. Translate

Translate like someone who knows the trade, not word for word, and keep the page's line structure.

- **Keep the number of lines.** Each original line becomes one translated line at the same baseline,
  so paragraphs are re-broken by hand into the same count. If the translation is much shorter, still
  spread it over the same lines so the block keeps its shape.
- **Leave names alone**: producers, brands, product names, grape varieties, appellations, dialect dish
  names that are the dish's identity. Add a short gloss only where a reader would otherwise not know
  what they are ordering, and only if the line has room.
- **Translate what carries meaning**: section headings, descriptions, countries, regions that have an
  established name in the target language. Wine regions often keep the name on the label.
- **Never change numbers**: prices, quantities, vintages, allergen codes, phone numbers.
- **When a line does not fit**, shorten the wording before touching the layout, and remember what you
  dropped so you can tell the user.
- **Source mistakes are not yours to fix silently.** Carry over typos, inconsistent spellings and
  doubtful facts as they are, and list them for the user, who usually has to pass them on so the
  original gets the same fix. Fix them when the user says so.
- **Set the target language's typography, not just its words.** Decide the locale and say which you
  chose (en-GB or en-US, fr-CH or fr-FR, Swiss German "ss"). French takes a narrow no-break space
  (U+202F) before ! ? ; : and inside « »; check that the font has the characters you add.
- **Region and place names that are too long** in the target language: keep the name used on the
  label or in the original, and do the same for its neighbours so the list stays consistent.
- **Do not end a line with a comma right before a suffix** ("tièdes, L, G"); re-break the lines so
  the suffix follows a word.

### 3. Build

Every translation is a job folder in a `translations/` folder, named
`<client>-<document>-<language>` (`bistro-menu-en`). Use the `translations/` at the root of the current
project if there is one; otherwise ask the user where they keep translations and create it there with
`git init` and a `.gitignore` holding `work/`. It is a local git repository with no remote, because it
holds client material; look at its existing jobs and `git log` before starting.
A job folder holds the original as received (`source-<language>.pdf`), `build.py`, `layout.py`,
`vectors.json` and the built PDF. Intermediate files go in `work/`, which is not committed.

Create the job folder, copy the original, `scripts/layout.py` and `work/vectors.json` into it, and
write a build script that imports `layout`. Leave the fonts where the user keeps them and point the script at that folder:
fonts are licensed, and a font still in development will be replaced. Name the PDF after the
original with the language added (`menu-fr.pdf`), translate the title you pass to `render`, and set
`lang` to the locale.

Start from the closer of the two complete examples:

- `references/example-build-menu.py`: two-column food menu with allergen suffixes, quantity tab,
  prices, framed dishes, bold words inside a line.
- `references/example-build-wine.py`: wine card with a type icon in front of each row, a legend,
  rules, tabular figures, a superscript, a `Page` subclass with its own row helper.

Both are real build scripts for two specific documents. Take their structure; take your numbers
(grid, sizes, tracking, positions of frames and icons) from `layout.txt` and the compare report,
because theirs fit only those documents.

`references/layout-api.md` lists every method. The shape of a build script:

```python
from layout import Document, Page

doc = Document(
    fonts={400: 'Regular.ttf', 700: 'Bold.ttf'},
    cols={'l': (45.36, 238.15, 275.0), 'r': (320.32, 513.15, 549.96)},  # text x, quantity tab, right edge
    sizes={'title': 40.02, 'name': 13.98, 'desc': 9.0, 'head': 10.98},
    vectors='vectors.json',
    lang='en-GB',
)

def page_2():
    p = Page(doc)
    p.vector('Meta9', 268.25, 17.07, 58.79, 53.85)          # logo, where layout.txt has it
    p.title(697.66, 'MENU')
    p.head('l', 664.66, 'From the soup pot')
    p.name('l', 638.32, 'Barley soup', 'L, G', price='17 / 21')  # y is the original baseline
    p.desc('l', 623.68, 'optionally with a pair of sausages', price='+5')

page_2()
doc.render('menu-en.pdf', title='Menu')
```

One function per page, one call per line, every `y` copied from the original line it replaces. That
keeps the script readable as the document, which is what makes later edits safe.

`render` estimates each line's width from the font and reports two things. Lines listed under
"does not fit" run into the price or past the column edge: shorten them and rebuild until none are
left (the build exits with an error while there are any). Lines listed as "tight" fit but leave
less than `doc.min_gap` before the price; the original often has such lines too, so compare with
the room it leaves before shortening anything. The estimate ignores kerning, so it errs on the safe
side.

To try several wordings without rebuilding, `doc.measure('l', 'Wording', suffix='L, G',
price='29 / 34')` returns the room left in points, negative when it does not fit.

### 4. Verify

```bash
uv run --no-project --with pypdf --with fonttools --with pillow python scripts/compare_pdf.py original.pdf rebuilt.pdf --out work/compare
```

Text that did not change (names, numbers, prices) must sit where it sat before, so it is the
measuring stick. Aim for every unchanged run within the tolerance, and note the largest offset the
script prints: that is the figure for the hand-over. Then **look at the side-by-side images** for
all pages and zoom into anything doubtful with `pdftoppm -r 300 -x -y -W -H`.

Read the report like this:

- *Lines like '...' are wider/narrower per character*: the original sets that kind of text with
  letter-spacing. The script quotes an example line so you can tell which font size it means; put
  the suggested value into `Document(tracking={size: value})`, rebuild, and fine-tune once. Word
  templates often tighten one text style by a hundredth of an em.
- *Words drift by a growing amount along a line*: spaces or figures have a different width, which
  means an OpenType feature is on in the original (see `references/pitfalls.md`).
- *Offsets only in one role, such as headings*: compare that role at 300 dpi in both files before
  "fixing" your side; the original may be the faulty one.
- *Words past the right edge*: a line overflows the page's text area.

Also confirm page count, and `pdffonts rebuilt.pdf` (the real fonts, embedded).

`references/pitfalls.md` collects the things that went wrong on real jobs: features that are broken
in one weight, kerning that collides around an apostrophe, quantities that need their own position.
Read it when the comparison shows something you cannot explain.

### 5. Hand over

Send the PDF and say, briefly and concretely:

- where the PDF and its build script are, where the script reads the fonts from, and that text
  changes are one-line edits there, rebuilt with `uv run --no-project --with fonttools python build.py`;
- how close it is (the largest offset of unchanged text) and anything that deliberately differs
  from the original, with the reason;
- the translation choices a reader might question: what stayed in the original language, what got a
  gloss, what was shortened to fit and what was dropped;
- the mistakes and inconsistencies found in the source, carried over unchanged;
- defects found in the original's fonts or template, worded so the user can forward them;
- that the translation should be proofread by a native speaker or the client before printing.

Then commit the job: the original, the build script, `layout.py`, `vectors.json` and the PDF in one
commit named `<job>: source v1 (<date of the original>)`, tagged `<job>/v1`. Commit messages are
short and carry no attribution trailers. Do not commit fonts.

A second document from the same family (the wine card after the menu) is its own job folder; start
its build script from the first one's.

## When the original changes

Clients revise menus constantly, so most later requests are updates. The translation that exists
has been read and corrected by the user; the job is to carry over what changed and leave every
other line exactly as it is. Do not retranslate, and do not rebuild from scratch.

1. **Diff the originals**, the committed one against the new one:

   ```bash
   uv run --no-project --with pypdf --with fonttools --with pillow python scripts/diff_sources.py translations/<job>/source-de.pdf new.pdf
   ```

   It lists what was removed, added and moved, per page. Trust it over a text-diff screenshot from
   the user: a line added in a column pushes everything below it, and a text diff does not show
   that. If the user named changes the script does not show, or the other way round, say so.

2. **Edit only those lines in `build.py`.** A removed piece loses its call. An added piece is
   translated and gets a call at the x and y the script gives. A moved piece keeps its wording and
   takes the y after "now at". Follow the choices the existing translation already made (how a
   product name is treated, the locale, the tone), so new lines read like the old ones.

3. **Replace `source-<language>.pdf` with the new original, rebuild, and run `compare_pdf.py`**
   against it. The largest offset should be what it was before the update. Look at the changed
   areas side by side.

4. **Commit** the new original, the script and the PDF together as `<job>: source v2, <what
   changed>` and tag `<job>/v2`. The diff of `build.py` between two tags is the diff of the wording.

5. **Tell the user** what changed, as original wording next to translated wording, plus anything
   that moved, any new source mistakes, and any wording you were unsure of.

If pages were added or the layout was rearranged, run `inspect_pdf.py` on the new original for the
affected pages, but still keep the wording of every line that did not change.

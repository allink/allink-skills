# layout.py reference

All coordinates are PDF points, y from the bottom of the page, as `inspect_pdf.py` prints them.
Text is placed by its **baseline**; rectangles, vectors and images by their **lower left corner**.

## Document

```python
Document(fonts, size=(595.32, 841.92), cols=None, sizes=None, tracking=None,
         features=None, vectors=None, family='Document', lang='en')
```

| Argument | Meaning |
|---|---|
| `fonts` | face → font file. A face is a weight (`400`, `700`) or a pair such as `(400, 'italic')`. |
| `size` | page width and height. Take it from the first line of each page in `layout.txt`. |
| `cols` | column name → `(left edge of the text, quantity tab or None, right edge)`. The row helpers place text at the left edge, quantities right-aligned at the tab and prices right-aligned at the right edge. |
| `sizes` | font sizes of the roles the helpers use: `title`, `name`, `desc`, `head`. |
| `tracking` | font size → letter-spacing in points, e.g. `{13.98: -0.14}`. Applies to every span of that size. |
| `features` | face → OpenType feature tags, e.g. `{400: ['tnum']}`. Set per face because a feature can be broken in one weight. |
| `vectors` | path to the `vectors.json` from `inspect_pdf.py`. |
| `family`, `lang` | font family name used inside the file, and the document language (`en-GB`). |

Attributes you can change after creating it: `suffix_gap` (3.6, space between a name and its small
suffix; `layout.txt` reports the original's), `min_gap` (5.0, room wanted before a price or
quantity), `fit_tolerance` (1.0).

`doc.render(out, title='')` writes the PDF and prints two lists: lines that do not fit (they run
into the price or past the edge; the script then exits with status 1) and lines that are tight (they
fit with less than `min_gap` to spare; no error).

`doc.measure(col, content, size=None, suffix=None, qty=None, price=None)` returns the room a wording
leaves on a row in points, negative when it does not fit, without drawing anything. Use it to try
candidate wordings in a loop. `doc.text_width(text, size, weight=400)` gives the unkerned width of a
string.

## Page

`Page(doc)` adds a page. Subclass it for helpers of your own (see `WinePage` in
`example-build-wine.py`).

| Method | Use |
|---|---|
| `text(x, y, content, size, weight=400, anchor='start', fill='#000')` | Free text. `anchor` is `start`, `middle` or `end`. Returns the estimated width. |
| `title(y, content, size=None, weight=400)` | Centred on the page, in the `title` size, checked against the text area. |
| `centered(y, content, size=None, max_width=None)` | A centred line of running text (intro paragraphs), checked for fit. |
| `head(col, y, content, right=None, suffix=None, unkerned=0, weight=700)` | Section heading. `right` puts a small bold unit at the column's right edge ("4 cl"); `suffix` continues the heading in regular weight; `unkerned=n` sets the first n characters without kerning. |
| `name(col, y, content, suffix=None, qty=None, price=None, qty_shift=0)` | Item line in the `name` size. `suffix` is small text right after the name (allergens, a grape), `qty` goes to the tab, `price` to the right edge. `qty_shift` moves one quantity off the tab. |
| `desc(col, y, content, suffix=None, qty=None, price=None)` | The same in the `desc` size. |
| `row(col, y, content, size, ...)` | What `name` and `desc` call; use it for any other size. |
| `box(col, top, bottom, pad=7.44, line=0.96)` | Frame around part of a column; `top` and `bottom` are the outer edges. |
| `rect(x, y, width, height, fill='#000')` | Filled rectangle; a rule is a flat one. |
| `vector(name, x, y, width, height, fill='#000')` | A shape from `vectors.json` at the size `layout.txt` reports. |
| `image(path, x, y, width, height)` | An embedded raster image or SVG file. |

## Spans

Wherever a method takes `content`, it takes a string or a list of spans for mixed styling in one
line:

```python
(text, size, weight, dx)                 # dx: extra space before the span, in points
(text, size, weight, dx, rise)           # rise: lift above the baseline (superscript)
(text, size, weight, dx, rise, kerned)   # kerned=False: no kerning inside this span
```

```python
# bold words inside a description
p.desc('r', 118.14, [('As a ', 9, 400, 0), ('cheeseburger', 9, 700, 0), (' with cheddar', 9, 400, 0)], price='+3')

# superscript
p.name('r', 556.06, [('Pinot Nero 3', 13.98, 400, 0), ('rd', 8.52, 400, 0, 4.98), (' 2021', 13.98, 400, 0)], price='100')
```

```python
# a bold word whose apostrophe the font kerns into its neighbours: those three characters unkerned
p.desc('r', 90.12, [('Avec ', 9, 400, 0), ('frites à ', 9, 700, 0), ('l’A', 9, 700, 0, 0, False),
                    ('romat', 9, 700, 0), (' à la place des frites', 9, 400, 0)], price='+2')
```

The fit check measures the whole line and reports it with the text of all its spans.

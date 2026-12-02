"""Complete builder: the English version of a two-column food menu that was exported from Word.

Usage: uv run --no-project --with fonttools python build.py [font dir]

This is a real build script with its menu text replaced by fictional content. Its numbers (grid,
tracking, positions of frames and icons) belong to the one document it was written for.

Shows: dish rows with allergen suffix, quantity tab and price; framed dishes; bold words inside a
line; a quantity that needs its own position; tight tracking on the dish names.
"""

import sys
from pathlib import Path

from layout import Document, Page

HERE = Path(__file__).parent
# The fonts stay where the user keeps them; another folder can be passed as the first argument.
FONT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / 'Library' / 'Fonts'
OUT = HERE / 'bistro-menu-en.pdf'

NAME, DESC, HEAD = 13.98, 9.0, 10.98

doc = Document(
    fonts={400: FONT_DIR / 'ExampleSans-Regular.ttf', 700: FONT_DIR / 'ExampleSans-Bold.ttf'},
    # Column: left edge of the text, right-aligned quantity tab, right edge (prices).
    cols={'l': (45.36, 238.15, 275.0), 'r': (320.32, 513.15, 549.96)},
    sizes={'title': 40.02, 'name': NAME, 'desc': DESC, 'head': HEAD},
    # Found with compare_pdf.py: the original sets the dish names slightly tight.
    tracking={NAME: -0.14},
    vectors=HERE / 'vectors.json',
    family='Example Sans',
    lang='en-GB',
)


def new_page(logo=True, footer=False):
    p = Page(doc)
    if logo:
        p.vector('Meta9', 268.25, 17.07, 58.79, 53.85)
    if footer:
        p.text(14.16, 9.96, 'Prices in CHF incl. VAT.', 7.02)
    return p


def bold(before, strong, after):
    return [(before, DESC, 400, 0), (strong, DESC, 700, 0), (after, DESC, 400, 0)]


def tea(p, col, top):
    for i, label in enumerate(('Peppermint', 'Ginger and lemon', 'Alpine herbs', 'Verbena', 'Black tea')):
        p.name(col, top - 27.0 * i, label, price='5.5')


def page_1():
    p = new_page(footer=True)
    p.title(684.88, 'BISTRO', 61.02)
    p.title(617.92, 'MENU', 24)
    p.centered(566.26, 'Welcome!', NAME)
    p.centered(539.68, 'We cook with produce from the region and thank our partners')
    p.centered(525.70, 'in farming, baking and cheesemaking for working with us.')
    p.centered(455.68, 'Many of our dishes are available as a starter or as a main course,')
    p.centered(441.70, 'giving you more ways to combine them when choosing your menu.')
    p.centered(413.66, 'Enjoy your meal!')
    p.centered(385.64, 'Your host')
    p.centered(371.66, '& the whole team')

    p.head('l', 327.68, 'From the soup pot')
    p.name('l', 301.28, 'Barley soup', 'L, G', price='17 / 21')
    p.desc('l', 286.64, 'optionally with a pair of Wienerli sausages', price='+5')
    p.name('l', 260.30, 'Pancake strip soup', 'L, G', price='14 / 18')
    p.desc('l', 245.66, 'optionally with a pair of Wienerli sausages', price='+5')
    p.desc('l', 176.12, 'All soups are served with bread')
    p.desc('l', 165.08, 'from our village bakery.')

    p.head('r', 327.68, 'Salads')
    p.name('r', 301.28, 'Lamb’s lettuce salad')
    p.desc('r', 286.58, 'with bacon, egg and croutons', 'G', price='22 / 26')
    p.name('r', 260.78, 'Mixed salad', 'L', price='16 / 21')
    p.desc('r', 233.78, 'With your choice of Italian or French dressing.')
    p.name('r', 179.30, 'Burrata')
    p.desc('r', 164.60, 'with warm confit cherry tomatoes,', 'L, G', price='28')
    p.desc('r', 153.56, 'basil and brioche')
    return p


def page_2():
    p = new_page(footer=True)
    p.title(697.66, 'MENU')

    p.head('l', 664.66, 'Platters')
    p.name('l', 638.32, 'Air-dried meat platter')
    p.name('l', 621.28, 'from the region', qty='120g / 180g', price='29 / 39')
    p.desc('l', 606.64, 'with salsiz, air-dried beef, cured ham, bacon')
    p.desc('l', 595.60, 'and pickled vegetables')
    p.name('l', 569.80, 'Cheese platter', 'L', qty='120g / 180g', price='29 / 39')
    p.desc('l', 555.10, 'hard cheese, mountain cheese, soft cheese,')
    p.desc('l', 544.06, 'with fruit bread and fig mustard')

    p.head('l', 376.22, 'Tartare')
    p.box('l', 365.36, 318.86)
    p.name('l', 349.82, 'Beef tartare', 'L, G', qty='75g / 130g', price='27 / 38')
    p.desc('l', 335.12, 'Swiss beef, classically seasoned,')
    p.desc('l', 324.08, 'with grilled brioche and butter')

    p.head('r', 664.66, 'Alpine specialities')
    p.box('r', 653.86, 579.40)
    p.name('r', 638.32, 'Homemade spätzli')
    p.name('r', 621.28, 'with mountain cheese', 'L, G', price='29 / 34')
    p.desc('r', 606.64, 'with chard, bacon, cream sauce')
    p.desc('r', 595.60, 'and crispy fried onions')
    p.desc('r', 584.56, 'Vegetarian option without bacon available.')

    p.head('r', 408.20, 'From the butcher')
    p.name('r', 381.80, 'Braised beef cheek', 'L, G', price='45')
    p.desc('r', 367.10, 'with mashed potato and glazed carrots')
    p.name('r', 177.80, 'Beef burger & fries', 'L, G', qty='160g', price='34')
    p.desc('r', 163.16, 'Swiss beef in a brioche bun,')
    p.desc('r', 149.16, 'with lettuce, tomato, gherkins')
    p.desc('r', 135.12, 'and our homemade sauce')
    p.desc('r', 118.14, bold('As a ', 'cheeseburger', ' with cheddar cheese'), price='+3')
    p.desc('r', 104.16, bold('With ', 'truffle fries', ' instead of fries'), price='+7')
    return p


def page_3():
    p = new_page(logo=False)
    p.title(697.72, 'DECLARATION')

    p.head('l', 632.20, 'Declaration of meat and bread')
    p.name('l', 605.80, 'Beef, pork, chicken')
    p.desc('l', 591.10, 'Switzerland')
    p.name('l', 565.30, 'Bread and baked goods')
    p.desc('l', 550.60, 'our village bakery')

    p.head('r', 632.20, 'Allergens')
    p.name('r', 605.80, 'L')
    p.text(348.34, 605.80, 'Contains lactose', NAME)
    p.name('r', 578.80, 'G')
    p.text(348.34, 578.80, 'Contains gluten', NAME)
    p.desc('r', 549.64, 'For further information,')
    p.desc('r', 538.60, 'please feel free to ask us.')
    return p


def page_4():
    p = new_page()
    p.title(697.72, 'DRINKS')

    p.head('l', 632.20, 'Long drinks', right='4 cl')
    p.name('l', 605.80, 'Gin Tonic', price='16')
    p.name('l', 578.80, 'Rum Cola', price='16')

    p.head('l', 503.20, 'Tea')
    tea(p, 'l', 476.80)

    p.head('r', 632.20, 'Beer & cider')
    # The original moved this quantity by hand; see qty_shift in pitfalls.md.
    p.name('r', 605.80, 'Lager', qty='33 cl / 50 cl', price='6.5 / 9.5', qty_shift=-4.17)
    p.desc('r', 591.10, 'on its own or as a shandy')
    p.name('r', 565.30, 'Wheat beer')
    p.desc('r', 550.60, 'alcohol-free', qty='50 cl', price='9')
    return p


def main():
    for build in (page_1, page_2, page_3, page_4):
        build()
    doc.render(OUT, 'Bistro Menu A4')


if __name__ == '__main__':
    main()

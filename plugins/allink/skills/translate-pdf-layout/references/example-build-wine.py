"""Complete builder: the English version of a wine card that was exported from Word.

Usage: uv run --no-project --with fonttools python build.py [font dir]

This is a real build script with its wine list replaced by fictional content. Its numbers (grid,
tracking, positions of frames and icons) belong to the one document it was written for.

Shows: a Page subclass with a row helper of its own (wine name with a type icon in front); icons
and a legend from the vectors file; rules; tabular figures on one weight only; a superscript;
a heading whose first characters skip kerning; a heading that continues in regular weight.
"""

import sys
from pathlib import Path

from layout import Document, Page

HERE = Path(__file__).parent
# The fonts stay where the user keeps them; another folder can be passed as the first argument.
FONT_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path.home() / 'Library' / 'Fonts'
OUT = HERE / 'bistro-wine-en.pdf'

NAME, DESC, HEAD = 13.98, 9.0, 10.98
# Names inspect_pdf.py gave the shapes; the logo is Meta18.
ICONS = {'red': 'Meta14', 'white': 'Meta15', 'rose': 'Meta16', 'sparkling': 'Meta17'}
ICON_OFFSET = 16.99
ICON_SIZES = {
    'red': (10.55, 10.69),
    'white': (10.49, 10.70),
    'rose': (10.49, 10.70),
    'sparkling': (11.81, 10.85),
}
LEGEND_SIZES = {'red': (6.80, 6.89), 'white': (6.75, 6.88), 'rose': (6.75, 6.88), 'sparkling': (7.60, 6.98)}

doc = Document(
    fonts={400: FONT_DIR / 'ExampleSans-Regular.ttf', 700: FONT_DIR / 'ExampleSans-Bold.ttf'},
    cols={'l': (62.34, None, 275.0), 'r': (337.30, None, 549.96)},
    sizes={'title': 40.02, 'name': NAME, 'desc': DESC, 'head': HEAD},
    tracking={NAME: -0.14},
    # The original has tabular figures everywhere, but the bold cut's tabular glyphs are half as
    # wide as they should be (its headings came out with collapsed spaces), so only regular gets them.
    features={400: ['tnum']},
    vectors=HERE / 'vectors.json',
    family='Example Sans',
    lang='en-GB',
)


class WinePage(Page):
    def __init__(self, footer=False):
        super().__init__(doc)
        self.vector('Meta18', 268.25, 17.07, 58.79, 53.85)
        if footer:
            self.text(14.16, 9.96, 'Prices in CHF incl. VAT.', 7.02)

    def wine(self, col, y, kind, content, suffix=None, price=None):
        """Wine name with its type icon in front."""
        self.vector(ICONS[kind], doc.cols[col][0] - ICON_OFFSET, y, *ICON_SIZES[kind])
        self.name(col, y, content, suffix, price=price)


def page_1():
    p = WinePage(footer=True)
    p.title(685.66, 'BISTRO', 61.02)
    p.title(611.44, 'WINE')
    p.centered(545.02, 'Welcome!', NAME)
    p.centered(520.42, 'Our list brings together wines from different regions, vintages and styles,')
    p.centered(506.44, 'so that you find the right one for every dish and every mood.')
    p.centered(478.42, 'We have tasted every wine on the list ourselves and chosen it with care.')

    p.rect(43.86, 165.68, 507.66, 0.72)
    for kind, icon_x, label_x, label in (
        ('red', 133.85, 145.40, 'Red'),
        ('white', 220.35, 231.86, 'White'),
        ('rose', 306.65, 318.22, 'Rosé'),
        ('sparkling', 393.05, 404.64, 'Sparkling wine'),
    ):
        p.vector(ICONS[kind], icon_x, 136.98, *LEGEND_SIZES[kind])
        p.text(label_x, 136.86, label, DESC)
    p.rect(43.86, 113.94, 507.66, 0.72)
    p.centered(83.70, '75 cl unless otherwise stated.')
    return p


def page_2():
    p = WinePage()
    p.title(698.44, 'BY THE GLASS')

    p.head('l', 632.92, 'Sparkling wine')
    p.wine('l', 605.08, 'sparkling', 'Prosecco Extra Dry')
    p.desc('l', 590.38, 'Cantina Esempio, Veneto, Italy', price='9.9')
    p.wine('l', 563.08, 'sparkling', 'Champagne Brut')
    p.desc('l', 548.38, 'Maison Exemple, Champagne, France', price='18.5')

    p.head('l', 450.46, 'White wine')
    p.wine('l', 422.54, 'white', 'Riesling x Sylvaner 2024')
    p.desc('l', 407.84, 'Weingut Muster, Graubünden', price='8.8')
    p.wine('l', 380.54, 'white', 'Riesling Kabinett 2024', 'off-dry')
    p.desc('l', 365.84, 'Weingut Beispiel, Mosel, Germany', price='10.5')

    p.head('r', 632.92, 'Red wine')
    p.wine('r', 605.08, 'red', 'Pinot Noir 2024 (classic)')
    p.desc('r', 590.38, 'Weingut Muster, Graubünden', price='9.5')
    p.wine('r', 563.08, 'red', 'Tempranillo 2022', 'Graciano')
    p.desc('r', 548.38, 'Bodega Ejemplo, Rioja, Spain', price='8.9')
    return p


def page_3():
    p = WinePage()
    p.title(698.44, 'GERMANY &')
    p.title(649.48, 'ITALY')

    p.head('l', 583.90, 'Weingut Beispiel, Mosel')
    third = [('Pinot Noir 3', NAME, 400, 0), ('rd', 8.52, 400, 0, 4.98), (' 2021', NAME, 400, 0)]
    p.wine('l', 556.06, 'red', third, price='100')
    p.desc('l', 539.02, 'Pinot Noir')

    p.head('r', 583.90, 'L’Antica Cantina, Veneto', unkerned=3)
    p.wine('r', 556.06, 'sparkling', 'Prosecco 2025', price='69')
    p.wine('r', 527.56, 'red', 'Amarone 2020 –')
    p.name('r', 510.52, 'Magnum 150 cl', price='168')

    p.head('r', 453.46, 'Cantina Esempio, Piedmont', suffix='(sweet wine)')
    p.wine('r', 425.56, 'sparkling', 'Moscato d’Asti 2025', price='66')
    return p


def main():
    for build in (page_1, page_2, page_3):
        build()
    doc.render(OUT, 'Bistro Wine Card A4')


if __name__ == '__main__':
    main()

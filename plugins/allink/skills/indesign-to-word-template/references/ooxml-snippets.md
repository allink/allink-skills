# OOXML snippets that worked (Word 365 Mac/Windows, LibreOffice)

Units: 1 pt = 20 twips (spacing, indents, tabs, margins) = 12700 EMU (drawings). Border `w:sz` is in
1/8 pt, border `w:space` in pt (max 31). Font size `w:sz` is in half-points.

## Package
- Build the parts yourself (document, styles, settings, fontTable, footers, rels, [Content_Types], docProps).
- `.dotx`: `<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.template.main+xml"/>`.
  For LibreOffice test renders, write the same package as `.docx` with `...document.main+xml`.
- Validate with the docx skill's `scripts/office/validate.py file.dotx` (accepts .dotx).
- Declare `xmlns:w14` and `mc:Ignorable="w14 wp14"` on document, styles, header/footer roots.

## Sections: title across the page, then two columns
The `sectPr` sits in the pPr of the LAST paragraph of the section it describes; `w:type` says how
THAT section starts. Sections without header/footer references inherit them from the previous one.
```xml
<!-- last title paragraph: one-column section starting a new page -->
<w:p><w:pPr><w:pStyle w:val="Title"/>
  <w:sectPr><w:footerReference w:type="default" r:id="rIdFooterA"/>  <!-- only where the footer changes -->
    <w:type w:val="nextPage"/><w:pgSz w:w="11906" w:h="16838"/>
    <w:pgMar w:top="2085" w:right="907" w:bottom="1701" w:left="907" w:header="709" w:footer="709" w:gutter="0"/>
    <w:cols w:space="907"/></w:sectPr></w:pPr><w:r><w:t>MENU</w:t></w:r></w:p>
<!-- ...column paragraphs...; last one carries the 2-column section -->
  <w:sectPr><w:type w:val="continuous"/>...<w:cols w:num="2" w:space="907"/></w:sectPr>
```
Right column starts with a column break inside its first paragraph:
`<w:r><w:br w:type="column"/></w:r><w:r><w:t>Salate</w:t></w:r>`.
The final section's `sectPr` goes directly in `w:body`.

First-page-only footer: add `<w:titlePg/>` (after `w:cols`) and a `w:footerReference w:type="first"`
to that section only. Footer distance (`w:footer`) is per section.

## Exact line spacing
`<w:spacing w:before="230" w:after="0" w:line="340" w:lineRule="exact"/>` (17 pt line).

## Tabs: name ⇥ info ⇥ price
```xml
<w:tabs><w:tab w:val="right" w:pos="3855"/><w:tab w:val="right" w:pos="4592"/></w:tabs>
```
Hanging symbol column (wine list): `<w:ind w:left="340" w:hanging="340"/>` + `left 340` tab.
`pPr` child order matters: keepNext, keepLines, pBdr, tabs, suppressAutoHyphens, spacing, ind, jc, outlineLvl, rPr, sectPr.

## Box around a dish (dish + description merge into one box)
```xml
<w:pBdr>
  <w:top w:val="single" w:sz="8" w:space="1" w:color="000000"/>
  <w:left w:val="single" w:sz="8" w:space="5" w:color="000000"/>
  <w:bottom w:val="single" w:sz="8" w:space="2" w:color="000000"/>
  <w:right w:val="single" w:sz="8" w:space="5" w:color="000000"/>
</w:pBdr>
```
Put the identical pBdr in two styles ("Gericht Box", "Beschreibung Box"); Word merges consecutive
paragraphs with identical borders and indents. Left/right `space` makes the box stick out 5 pt past the column.

## Legend between two rules
Paragraph with top+bottom borders (`w:space="20"`) and left tab stops for symbol and label.

## Inline image (symbol) with SVG + PNG fallback
```xml
<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0">
  <wp:extent cx="134620" cy="136398"/><wp:effectExtent l="0" t="0" r="0" b="0"/>
  <wp:docPr id="101" name="Symbol Rotwein" descr="Rotwein"/>
  <wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>
  <a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic>
    <pic:nvPicPr><pic:cNvPr id="101" name="Symbol Rotwein"/><pic:cNvPicPr/></pic:nvPicPr>
    <pic:blipFill><a:blip r:embed="rIdPRW"><a:extLst><a:ext uri="{96DAC541-7B7A-43D3-8B79-37D633B846F1}">
      <asvg:svgBlip xmlns:asvg="http://schemas.microsoft.com/office/drawing/2016/SVG/main" r:embed="rIdSRW"/>
    </a:ext></a:extLst></a:blip><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
    <pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="134620" cy="136398"/></a:xfrm>
      <a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic>
</wp:inline></w:drawing></w:r>
```
Size = glyph bbox (font units) / UPM × font size in pt × 12700. `docPr id` must be unique per part.
Rels from every part that uses the image (document, footers, glossary with `../media/`).

## Floating logo in the footer (centred, fixed distance from the page top)
`wp:anchor` with `<wp:positionH relativeFrom="page"><wp:align>center</wp:align></wp:positionH>`,
`<wp:positionV relativeFrom="page"><wp:posOffset>9792081</wp:posOffset></wp:positionV>`, `<wp:wrapNone/>`.
Convert `.ai` logos with `pdftocairo -svg` / `pdftocairo -png -transp -r 600` and recolour fills.

## Full-page background colour
Rectangle in the header: `wp:anchor behindDoc="1"`, position page 0/0 minus 3 mm bleed, a
`wps:wsp` with `a:prstGeom prst="rect"`, `a:solidFill`, `a:ln/a:noFill`. Use the colour as InDesign
displays it: convert CMYK with the PDF's output intent ICC (pikepdf → `OutputIntents[0].DestOutputProfile`,
then PIL ImageCms, relative colorimetric + BPC).

## Style without kerning (for a font weight with broken kerning)
Give the style no `w:basedOn` (so it doesn't inherit `w:kern` from Normal), put `w:kern` only in Normal's rPr,
and none in docDefaults.

## AutoText entries (glossary part)
Main rels: `Type=".../relationships/glossaryDocument" Target="glossary/document.xml"`;
content type `application/vnd.openxmlformats-officedocument.wordprocessingml.document.glossary+xml`.
```xml
<w:glossaryDocument ...><w:docParts><w:docPart><w:docPartPr>
  <w:name w:val="Symbol Rot"/>
  <w:category><w:name w:val="Weinkarte"/><w:gallery w:val="autoTxt"/></w:category>
  <w:behaviors><w:behavior w:val="content"/></w:behaviors>
  <w:description w:val="Weinsymbol Rot"/><w:guid w:val="{…}"/>
</w:docPartPr><w:docPartBody><w:p>…inline image run…</w:p></w:docPartBody></w:docPart></w:docParts></w:glossaryDocument>
```
Give the glossary its own `styles.xml` (copy) and rels. Use names that never occur in normal text
(AutoComplete would otherwise pop up while typing headings).

## OpenType features (only if images aren't wanted)
`<w14:ligatures w14:val="all"/>`, `<w14:numSpacing w14:val="tabular"/>`, `<w14:stylisticSets><w14:styleSet w14:id="7"/></w14:stylisticSets>`
at the end of rPr; needs `compatibilityMode` 15. LibreOffice ignores these — it can't verify them.

"""Formatting helpers for the black book (python-docx)."""
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Mm, Pt, RGBColor
from PIL import Image

FONT = "Times New Roman"
TEXT_WIDTH_IN = 5.7
MAX_IMG_H_IN = 7.6


def _set_font(style_or_run, size=None, bold=None, italic=None):
    f = style_or_run.font
    f.name = FONT
    if size is not None:
        f.size = Pt(size)
    if bold is not None:
        f.bold = bold
    if italic is not None:
        f.italic = italic
    el = style_or_run.element
    rpr = el.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:eastAsia", "w:cs"):
        rfonts.set(qn(attr), FONT)
    for attr in ("w:asciiTheme", "w:hAnsiTheme", "w:eastAsiaTheme", "w:cstheme"):
        if rfonts.get(qn(attr)) is not None:
            del rfonts.attrib[qn(attr)]


def new_document():
    doc = Document()
    styles = doc.styles

    normal = styles["Normal"]
    _set_font(normal, 12)
    pf = normal.paragraph_format
    pf.line_spacing = 1.5
    pf.space_after = Pt(6)
    pf.space_before = Pt(0)
    pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for name, size, align, before, after in (
        ("Heading 1", 16, WD_ALIGN_PARAGRAPH.CENTER, 0, 18),
        ("Heading 2", 14, WD_ALIGN_PARAGRAPH.LEFT, 12, 6),
        ("Heading 3", 12, WD_ALIGN_PARAGRAPH.LEFT, 10, 4),
    ):
        st = styles[name]
        _set_font(st, size, bold=True, italic=False)
        st.font.color.rgb = RGBColor(0, 0, 0)
        st.paragraph_format.alignment = align
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.keep_with_next = True

    for name in ("Figure Caption", "Table Caption"):
        st = styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        st.base_style = normal
        _set_font(st, 11, bold=True)
        st.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
        st.paragraph_format.space_before = Pt(4)
        st.paragraph_format.space_after = Pt(10)
        st.paragraph_format.line_spacing = 1.0
    styles["Table Caption"].paragraph_format.keep_with_next = True
    styles["Table Caption"].paragraph_format.space_before = Pt(10)
    styles["Table Caption"].paragraph_format.space_after = Pt(4)

    cell = styles.add_style("Cell", WD_STYLE_TYPE.PARAGRAPH)
    cell.base_style = normal
    _set_font(cell, 10.5)
    cell.paragraph_format.line_spacing = 1.0
    cell.paragraph_format.space_after = Pt(1)
    cell.paragraph_format.space_before = Pt(1)
    cell.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    code = styles.add_style("Code", WD_STYLE_TYPE.PARAGRAPH)
    code.base_style = normal
    code.font.name = "Consolas"
    code.font.size = Pt(9)
    rpr = code.element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        rfonts.set(qn(attr), "Consolas")
    code.paragraph_format.line_spacing = 1.0
    code.paragraph_format.space_after = Pt(0)
    code.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT

    for lst in ("List Bullet", "List Number"):
        st = styles[lst]
        _set_font(st, 12)
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.space_after = Pt(2)

    for toc_level in (1, 2, 3):
        try:
            st = styles[f"TOC {toc_level}"]
        except KeyError:
            st = styles.add_style(f"TOC {toc_level}", WD_STYLE_TYPE.PARAGRAPH)
            st.base_style = normal
        _set_font(st, 12, bold=(toc_level == 1))
        st.paragraph_format.line_spacing = 1.15
        st.paragraph_format.space_after = Pt(2)
        st.paragraph_format.left_indent = Inches(0.3 * (toc_level - 1))
    try:
        tof = styles["Table of Figures"]
    except KeyError:
        tof = styles.add_style("Table of Figures", WD_STYLE_TYPE.PARAGRAPH)
        tof.base_style = normal
    _set_font(tof, 12, bold=False)
    tof.paragraph_format.line_spacing = 1.15
    tof.paragraph_format.space_after = Pt(2)

    sec = doc.sections[0]
    sec.page_width, sec.page_height = Mm(210), Mm(297)
    sec.left_margin = Inches(1.5)
    sec.right_margin = sec.top_margin = sec.bottom_margin = Inches(1.0)
    sec.header_distance = sec.footer_distance = Inches(0.5)
    return doc


# ---------- fields ----------

def add_field(paragraph, instr, placeholder=""):
    run = paragraph.add_run()
    b = OxmlElement("w:fldChar")
    b.set(qn("w:fldCharType"), "begin")
    b.set(qn("w:dirty"), "true")
    run._r.append(b)
    run2 = paragraph.add_run()
    t = OxmlElement("w:instrText")
    t.set(qn("xml:space"), "preserve")
    t.text = f" {instr} "
    run2._r.append(t)
    run3 = paragraph.add_run()
    s = OxmlElement("w:fldChar")
    s.set(qn("w:fldCharType"), "separate")
    run3._r.append(s)
    paragraph.add_run(placeholder)
    run5 = paragraph.add_run()
    e = OxmlElement("w:fldChar")
    e.set(qn("w:fldCharType"), "end")
    run5._r.append(e)


def set_page_numbering(section, fmt, start=1):
    sect_pr = section._sectPr
    pg = sect_pr.find(qn("w:pgNumType"))
    if pg is None:
        pg = OxmlElement("w:pgNumType")
        anchor = None
        for tag in ("w:cols", "w:formProt", "w:vAlign", "w:noEndnote", "w:titlePg", "w:textDirection",
                    "w:bidi", "w:rtlGutter", "w:docGrid"):
            anchor = sect_pr.find(qn(tag))
            if anchor is not None:
                break
        if anchor is not None:
            anchor.addprevious(pg)
        else:
            sect_pr.append(pg)
    pg.set(qn("w:fmt"), fmt)
    pg.set(qn("w:start"), str(start))


def footer_page_number(section):
    section.footer.is_linked_to_previous = False
    p = section.footer.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(p, "PAGE", "1")
    for r in p.runs:
        _set_font(r, 12)


def header_text(section, text):
    section.header.is_linked_to_previous = False
    p = section.header.paragraphs[0]
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run(text)
    _set_font(r, 10, italic=True)
    pbdr = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "4")
    bottom.set(qn("w:space"), "1")
    bottom.set(qn("w:color"), "000000")
    pbdr.append(bottom)
    p._p.get_or_add_pPr().append(pbdr)


def new_section(doc):
    return doc.add_section(WD_SECTION.NEW_PAGE)


# ---------- text ----------

def para(doc, text="", bold=False, italic=False, size=None, align=None, space_after=None, keep_next=False, style=None):
    p = doc.add_paragraph(style=style)
    if text:
        add_rich(p, text, bold=bold, italic=italic, size=size)
    if align is not None:
        p.alignment = align
    if space_after is not None:
        p.paragraph_format.space_after = Pt(space_after)
    if keep_next:
        p.paragraph_format.keep_with_next = True
    return p


def add_rich(p, text, bold=False, italic=False, size=None):
    """Add text where **bold** segments are emphasised."""
    parts = text.split("**")
    for i, part in enumerate(parts):
        if not part:
            continue
        r = p.add_run(part)
        r.bold = bold or (i % 2 == 1)
        r.italic = italic
        if size:
            r.font.size = Pt(size)
    return p


def bullets(doc, items, style="List Bullet"):
    for it in items:
        p = doc.add_paragraph(style=style)
        add_rich(p, it)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def page_break(doc):
    doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)


def code_block(doc, text):
    tbl = doc.add_table(rows=1, cols=1)
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = tbl.rows[0].cells[0]
    shade(c, "F2F2F2")
    c.paragraphs[0].style = "Code"
    lines = text.rstrip("\n").split("\n")
    c.paragraphs[0].text = lines[0]
    for ln in lines[1:]:
        c.add_paragraph(ln, style="Code")
    doc.add_paragraph().paragraph_format.space_after = Pt(0)


# ---------- tables ----------

def shade(cell, hex_fill):
    tcpr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hex_fill)
    tcpr.append(shd)


def repeat_header(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:tblHeader")
    el.set(qn("w:val"), "true")
    trpr.append(el)


def no_split(row):
    trpr = row._tr.get_or_add_trPr()
    el = OxmlElement("w:cantSplit")
    el.set(qn("w:val"), "true")
    trpr.append(el)


def table(doc, headers, rows, widths=None, caption=None):
    if caption:
        doc.add_paragraph(caption, style="Table Caption")
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0]
    repeat_header(hdr)
    for i, h in enumerate(headers):
        c = hdr.cells[i]
        c.paragraphs[0].style = "Cell"
        r = c.paragraphs[0].add_run(h)
        r.bold = True
        shade(c, "D9D9D9")
    for row in rows:
        cells = t.add_row()
        no_split(cells)
        for i, val in enumerate(row):
            c = cells.cells[i]
            c.paragraphs[0].style = "Cell"
            add_rich(c.paragraphs[0], str(val))
    if widths:
        for row in t.rows:
            for i, w in enumerate(widths):
                row.cells[i].width = Inches(w)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(2)
    spacer.paragraph_format.line_spacing = 1.0
    return t


# ---------- images ----------

def image(doc, path, caption, max_w=TEXT_WIDTH_IN, max_h=MAX_IMG_H_IN):
    with Image.open(path) as im:
        w, h = im.size
    width = max_w
    if width * h / w > max_h:
        width = max_h * w / h
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.paragraph_format.line_spacing = 1.0
    p.add_run().add_picture(path, width=Inches(width))
    doc.add_paragraph(caption, style="Figure Caption")


def placeholder(doc, caption, note):
    t = doc.add_table(rows=1, cols=1)
    t.style = "Table Grid"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = t.rows[0].cells[0]
    c.width = Inches(5.2)
    shade(c, "F7F7F7")
    p = c.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(60)
    p.paragraph_format.space_after = Pt(60)
    r = p.add_run(f"[SCREENSHOT PLACEHOLDER]\n{note}")
    r.italic = True
    doc.add_paragraph(caption, style="Figure Caption")

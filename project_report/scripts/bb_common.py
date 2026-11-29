"""Shared helpers for black-book content modules."""
from pathlib import Path

from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Inches, Pt

import docx_helpers as H

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "figures"
SHOT = ROOT / "screenshots"
TITLE = "ShopKart: A Multi-Vendor E-Commerce Web Application"


class Num:
    def __init__(self):
        self.f, self.t = {}, {}

    def fig(self, ch, title):
        self.f[ch] = self.f.get(ch, 0) + 1
        return f"Figure {ch}.{self.f[ch]}: {title}"

    def tab(self, ch, title):
        self.t[ch] = self.t.get(ch, 0) + 1
        return f"Table {ch}.{self.t[ch]}: {title}"


N = Num()


def ref(caption):
    """'Figure 4.1: xyz' -> 'Figure 4.1'."""
    return caption.split(":")[0]


def chapter(doc, n, title):
    p = doc.add_paragraph()
    p.paragraph_format.page_break_before = True
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    r = p.add_run(f"CHAPTER {n}")
    r.bold = True
    r.font.size = Pt(16)
    doc.add_heading(f"{n}. {title.upper()}", level=1)


def h2(doc, text):
    doc.add_heading(text, level=2)


def h3(doc, text):
    doc.add_heading(text, level=3)


def p(doc, text, **kw):
    return H.para(doc, text, **kw)


def steps(doc, items):
    for i, it in enumerate(items, 1):
        q = doc.add_paragraph()
        q.paragraph_format.left_indent = Inches(0.35)
        q.paragraph_format.first_line_indent = Inches(-0.25)
        q.paragraph_format.space_after = Pt(2)
        H.add_rich(q, f"{i}.  {it}")


def bl(doc, items):
    H.bullets(doc, items)


def fig(doc, ch, file, title, folder=FIG, **kw):
    cap = N.fig(ch, title)
    H.image(doc, str(folder / file), cap, **kw)
    return cap


def shot(doc, ch, file, title, **kw):
    return fig(doc, ch, file, title, folder=SHOT, **kw)


def placeholder(doc, ch, title, note):
    cap = N.fig(ch, title)
    H.placeholder(doc, cap, note)
    return cap


def tab(doc, ch, title, headers, rows, widths=None):
    return H.table(doc, headers, rows, widths, caption=N.tab(ch, title))


def module(doc, num, title, purpose, process, inputs, processing, outputs, db, status=None):
    h3(doc, f"{num} {title}")
    if status:
        p(doc, f"**Implementation status:** {status}")
    p(doc, f"**Purpose:** {purpose}")
    if process:
        p(doc, "**Working process:**", keep_next=True, space_after=2)
        steps(doc, process)
    for label, items in (("Inputs", inputs), ("Processing", processing), ("Outputs", outputs),
                         ("Database interaction", db)):
        if items:
            p(doc, f"**{label}:**", keep_next=True, space_after=2)
            bl(doc, items)

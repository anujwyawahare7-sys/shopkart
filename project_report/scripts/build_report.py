"""Assemble the black book DOCX, then use Word to update fields and export the PDF."""
import sys
from pathlib import Path

import docx_helpers as H
import bb_front
from bb_common import ROOT, TITLE
from bb_ch1_4 import ch1, ch2, ch3, ch4
from bb_ch5 import ch5
from bb_ch6_10 import ch6, ch7, ch8, ch9, ch10

RAW = ROOT / "ShopKart_Black_Book_raw.docx"
DOCX = ROOT / "ShopKart_Black_Book.docx"
PDF = ROOT / "ShopKart_Black_Book.pdf"


def build_docx():
    doc = H.new_document()
    doc.core_properties.title = TITLE
    doc.core_properties.author = "[ENTER NAME]"
    doc.core_properties.subject = "B.E. Computer Engineering Project Report"
    doc.core_properties.comments = ""

    bb_front.build(doc)

    body = H.new_section(doc)
    front = doc.sections[0]

    H.set_page_numbering(front, "lowerRoman", 1)
    front.different_first_page_header_footer = True
    H.footer_page_number(front)
    front.header.is_linked_to_previous = False

    H.set_page_numbering(body, "decimal", 1)
    body.different_first_page_header_footer = False
    H.footer_page_number(body)
    H.header_text(body, TITLE)

    first_chapter_index = len(doc.paragraphs)
    for fn in (ch1, ch2, ch3, ch4, ch5, ch6, ch7, ch8, ch9, ch10):
        fn(doc)
    # The section break already starts a new page; avoid a blank page before Chapter 1.
    doc.paragraphs[first_chapter_index].paragraph_format.page_break_before = False

    doc.save(RAW)
    print("Saved", RAW)


def word_finalise():
    import win32com.client as win32

    word = win32.DispatchEx("Word.Application")
    word.Visible = False
    word.DisplayAlerts = 0
    word.Options.BackgroundSave = False
    d = None
    try:
        d = word.Documents.Open(str(RAW), ReadOnly=False, AddToRecentFiles=False)
        for _ in range(3):
            print("Fields.Update ->", d.Fields.Update())
        # Lists of figures/tables should not inherit the bold "TOC 1" look.
        n_toc = d.TablesOfContents.Count
        for i in range(2, n_toc + 1):
            d.TablesOfContents.Item(i).Range.Font.Bold = False
        print("TOC fields:", n_toc, "Pages:", d.ComputeStatistics(2))
        d.ExportAsFixedFormat(str(PDF), 17, OpenAfterExport=False, OptimizeFor=0, CreateBookmarks=1,
                              DocStructureTags=True)
        print("Saved", PDF)
        # Word on this machine cannot save documents through automation, so the updated document is taken
        # from WordOpenXML (Flat OPC) and repackaged as a .docx.
        flat_opc_to_docx(d.WordOpenXML, DOCX)
        d.Close(0)
        d = None
        print("Saved", DOCX)
    finally:
        if d is not None:
            d.Close(0)
        word.Quit(0)


def flat_opc_to_docx(xml_text, out_path):
    import base64
    import zipfile
    from lxml import etree

    PKG = "http://schemas.microsoft.com/office/2006/xmlPackage"
    root = etree.fromstring(xml_text.encode("utf-8"))
    ct = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">']
    parts = []
    for part in root.findall(f"{{{PKG}}}part"):
        name = part.get(f"{{{PKG}}}name")
        ctype = part.get(f"{{{PKG}}}contentType")
        xml_data = part.find(f"{{{PKG}}}xmlData")
        if xml_data is not None:
            payload = etree.tostring(xml_data[0], xml_declaration=True, encoding="UTF-8", standalone=True)
            payload = payload.replace(b' w:dirty="true"', b"")
        else:
            payload = base64.b64decode(part.find(f"{{{PKG}}}binaryData").text)
        parts.append((name, payload))
        ct.append(f'<Override PartName="{name}" ContentType="{ctype}"/>')
    ct.append("</Types>")
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "".join(ct))
        for name, payload in parts:
            z.writestr(name.lstrip("/"), payload)


if __name__ == "__main__":
    build_docx()
    if "--no-word" not in sys.argv:
        word_finalise()

"""Preliminary pages: cover, certificate, declaration, acknowledgement, abstract, lists."""
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Pt

import docx_helpers as H
from bb_common import TITLE

C = WD_ALIGN_PARAGRAPH.CENTER


def _front_style(doc):
    st = doc.styles.add_style("Front Heading", WD_STYLE_TYPE.PARAGRAPH)
    st.base_style = doc.styles["Normal"]
    H._set_font(st, 16, bold=True)
    st.paragraph_format.alignment = C
    st.paragraph_format.space_after = Pt(18)
    st.paragraph_format.page_break_before = True
    st.paragraph_format.keep_with_next = True


def front_heading(doc, text):
    doc.add_paragraph(text, style="Front Heading")


def c(doc, text, size=12, bold=False, italic=False, after=6):
    q = H.para(doc, text, bold=bold, italic=italic, size=size, align=C, space_after=after)
    q.paragraph_format.line_spacing = 1.15
    return q


def cover(doc):
    c(doc, "A PROJECT REPORT", 14, True, after=2)
    c(doc, "ON", 12, True, after=10)
    c(doc, TITLE.upper(), 18, True, after=16)
    c(doc, "Submitted in partial fulfilment of the requirements for the award of the degree of", 12, italic=True,
      after=8)
    c(doc, "BACHELOR OF ENGINEERING", 14, True, after=2)
    c(doc, "in", 12, after=2)
    c(doc, "COMPUTER ENGINEERING", 14, True, after=16)
    c(doc, "Submitted by", 12, italic=True, after=4)
    c(doc, "[ENTER NAME]", 13, True, after=2)
    c(doc, "(Enrollment No.: [ENTER NUMBER])", 12, after=14)
    c(doc, "Under the guidance of", 12, italic=True, after=4)
    c(doc, "[ENTER GUIDE]", 13, True, after=18)
    c(doc, "[COLLEGE LOGO]", 12, italic=True, after=18)
    c(doc, "DEPARTMENT OF COMPUTER ENGINEERING", 13, True, after=2)
    c(doc, "[ENTER COLLEGE]", 13, True, after=8)
    c(doc, "SANT GADGE BABA AMRAVATI UNIVERSITY, AMRAVATI", 13, True, after=8)
    c(doc, "ACADEMIC YEAR [ENTER YEAR]", 12, True, after=0)


def certificate(doc):
    front_heading(doc, "CERTIFICATE")
    c(doc, "[COLLEGE LOGO]", 11, italic=True, after=4)
    c(doc, "[ENTER COLLEGE]", 13, True, after=2)
    c(doc, "Department of Computer Engineering", 12, after=14)
    H.para(doc, (
        f"This is to certify that the project report entitled **\u201c{TITLE}\u201d** submitted by "
        "**[ENTER NAME]** (Enrollment No. [ENTER NUMBER]) in partial fulfilment of the requirements for the award "
        "of the degree of **Bachelor of Engineering in Computer Engineering** of **Sant Gadge Baba Amravati "
        "University, Amravati** is a bonafide record of the work carried out by the student under our supervision "
        "and guidance during the academic year [ENTER YEAR]. The work presented in this report has not been "
        "submitted to any other university or institution for the award of any degree or diploma."))
    H.para(doc, "")
    H.para(doc, "")
    sig = doc.add_table(rows=2, cols=2)
    sig.alignment = 1
    labels = [("[ENTER GUIDE]", "Project Guide"), ("[ENTER HOD]", "Head of Department"),
              ("External Examiner", "Date:"), ("[ENTER PRINCIPAL]", "Principal")]
    for i, (name, role) in enumerate(labels):
        cell = sig.rows[i // 2].cells[i % 2]
        q = cell.paragraphs[0]
        q.style = "Cell"
        q.alignment = C
        q.paragraph_format.space_before = Pt(36)
        q.add_run("______________________\n")
        q.add_run(name + "\n").bold = True
        q.add_run(role)
    H.para(doc, "")
    H.para(doc, "Place: [ENTER PLACE]\nDate: ____________", align=WD_ALIGN_PARAGRAPH.LEFT)


def declaration(doc):
    front_heading(doc, "DECLARATION")
    H.para(doc, (
        f"I hereby declare that the project report entitled **\u201c{TITLE}\u201d**, submitted to the Department of "
        "Computer Engineering, [ENTER COLLEGE], affiliated to Sant Gadge Baba Amravati University, Amravati, in "
        "partial fulfilment of the requirements for the award of the degree of Bachelor of Engineering in Computer "
        "Engineering, is a record of original work carried out by me under the guidance of [ENTER GUIDE]."))
    H.para(doc, (
        "I further declare that the work reported in this project has not been submitted, either in part or in "
        "full, for the award of any other degree or diploma of this or any other university. All sources of "
        "information used in this report have been duly acknowledged in the references."))
    H.para(doc, "")
    H.para(doc, "")
    H.para(doc, "Place: [ENTER PLACE]\nDate: ____________", align=WD_ALIGN_PARAGRAPH.LEFT)
    H.para(doc, "______________________\n[ENTER NAME]\nEnrollment No.: [ENTER NUMBER]",
           align=WD_ALIGN_PARAGRAPH.RIGHT, bold=True)


def acknowledgement(doc):
    front_heading(doc, "ACKNOWLEDGEMENT")
    for t in (
        "I take this opportunity to express my sincere gratitude to my project guide, **[ENTER GUIDE]**, for the "
        "valuable guidance, constant encouragement and constructive suggestions provided throughout the course of "
        "this project.",
        "I am thankful to **[ENTER HOD]**, Head of the Department of Computer Engineering, for providing the "
        "necessary facilities and a supportive environment for carrying out this work.",
        "I am grateful to **[ENTER PRINCIPAL]**, Principal, [ENTER COLLEGE], for the encouragement and the "
        "infrastructure made available to students.",
        "I also thank all the teaching and non-teaching staff of the Department of Computer Engineering for their "
        "help and co-operation, and my friends and family for their continuous support and motivation during the "
        "completion of this project.",
    ):
        H.para(doc, t)
    H.para(doc, "")
    H.para(doc, "[ENTER NAME]\nB.E. (Computer Engineering)", align=WD_ALIGN_PARAGRAPH.RIGHT, bold=True)


def abstract(doc):
    front_heading(doc, "ABSTRACT")
    for t in (
        "Online marketplaces allow many independent sellers to reach customers through a single storefront, but "
        "building such a platform requires careful handling of user roles, inventory, payments, order fulfilment, "
        "refunds and administration. This project presents **ShopKart**, a multi-vendor e-commerce web "
        "application in which customers, sellers and an administrator interact through role-specific interfaces "
        "backed by a common REST API.",
        "The system is implemented as a single-page application built with **React 18** and **Vite** on the "
        "front end and a **FastAPI** (Python 3.12) back end that uses **SQLAlchemy 2.0** as the object-relational "
        "mapper over an **SQLite** database. Authentication uses JSON Web Tokens and bcrypt password hashing with "
        "role-based access control. Customers can browse and search a catalogue with filters and sorting, maintain "
        "a cart, wishlist and address book, apply coupons and pay through a built-in wallet, UPI, credit/debit "
        "card, net banking or cash on delivery using a simulated payment gateway. Orders can contain products from "
        "several sellers; each seller fulfils its own items, and the system maintains a status timeline, issues "
        "invoices, supports cancellation and a seven-day return window, and automatically routes refunds to the "
        "original payment method or the wallet. Sellers manage products with image upload, track orders and "
        "returns, view sales analytics, and receive earnings in their wallet when items are delivered. The "
        "administrator monitors platform statistics, manages users, products, orders and coupons, and broadcasts "
        "announcements.",
        "Data integrity is enforced through database constraints, atomic conditional updates for stock and wallet "
        "operations, and transactional checkout. The application is covered by 47 automated API tests, all of "
        "which pass, and can be deployed with Docker using Nginx and Uvicorn. The report describes the "
        "requirements, design, database, implementation, testing and results of the system, and identifies "
        "features such as platform commission, seller payouts, real payment gateway integration and intelligent "
        "recommendations as future scope.",
    ):
        H.para(doc, t)
    H.para(doc, "**Keywords:** E-commerce, Multi-vendor marketplace, FastAPI, React, REST API, JWT, SQLite, "
                "Online payments")


def toc(doc):
    q = H.para(doc, "TABLE OF CONTENTS", bold=True, size=16, align=C, space_after=18)
    q.paragraph_format.page_break_before = True
    H.add_field(doc.add_paragraph(), 'TOC \\o "1-3" \\h \\z \\t "Front Heading,1"',
                "Right-click and choose Update Field to build the table of contents.")
    front_heading(doc, "LIST OF FIGURES")
    H.add_field(doc.add_paragraph(), 'TOC \\h \\z \\t "Figure Caption,1"', "Update field to build the list.")
    front_heading(doc, "LIST OF TABLES")
    H.add_field(doc.add_paragraph(), 'TOC \\h \\z \\t "Table Caption,1"', "Update field to build the list.")


ABBREV = [
    ("API", "Application Programming Interface"), ("ASGI", "Asynchronous Server Gateway Interface"),
    ("B2C", "Business to Consumer"), ("COD", "Cash on Delivery"), ("CORS", "Cross-Origin Resource Sharing"),
    ("CRUD", "Create, Read, Update, Delete"), ("CSS", "Cascading Style Sheets"), ("CVV", "Card Verification Value"),
    ("DFD", "Data Flow Diagram"), ("ER", "Entity Relationship"), ("FK", "Foreign Key"),
    ("HTTP", "Hypertext Transfer Protocol"), ("INR", "Indian Rupee"), ("JSON", "JavaScript Object Notation"),
    ("JWT", "JSON Web Token"), ("ORM", "Object Relational Mapper"), ("OWASP", "Open Worldwide Application Security Project"),
    ("PK", "Primary Key"), ("REST", "Representational State Transfer"), ("SPA", "Single Page Application"),
    ("SQL", "Structured Query Language"), ("UI", "User Interface"), ("UML", "Unified Modeling Language"),
    ("UPI", "Unified Payments Interface"), ("URL", "Uniform Resource Locator"), ("WAL", "Write-Ahead Logging"),
]


def abbreviations(doc):
    front_heading(doc, "LIST OF ABBREVIATIONS")
    t = doc.add_table(rows=0, cols=2)
    t.style = "Table Grid"
    t.alignment = 1
    for a, b in ABBREV:
        r = t.add_row().cells
        r[0].paragraphs[0].style = "Cell"
        r[0].paragraphs[0].add_run(a).bold = True
        r[1].paragraphs[0].style = "Cell"
        r[1].paragraphs[0].add_run(b)


def build(doc):
    _front_style(doc)
    cover(doc)
    certificate(doc)
    declaration(doc)
    acknowledgement(doc)
    abstract(doc)
    toc(doc)
    abbreviations(doc)

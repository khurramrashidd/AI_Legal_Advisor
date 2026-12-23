"""Word and PDF files. PDFs use fpdf2 with HarfBuzz shaping and Noto fonts, so Hindi and right-to-left
Urdu print correctly. Nothing is stored: the file is made and sent."""

from __future__ import annotations

import io

from fpdf import FPDF

from . import APP_NAME, COMPANY, FONTS, STATIC

NAVY, AMBER, INK, MUTED, RED, SOFT = (15, 71, 132), (242, 169, 59), (20, 35, 31), (91, 107, 122), (179, 38, 30), (238, 243, 250)
FONT_FILES = {"Latin": ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf"), "Deva": ("NotoSansDevanagari-Regular.ttf", "NotoSansDevanagari-Bold.ttf"), "Arab": ("NotoNaskhArabic-Regular.ttf", "NotoNaskhArabic-Bold.ttf")}


def has_arabic(text: str) -> bool:
    return any("\u0600" <= ch <= "\u06ff" or "\ufb50" <= ch <= "\ufeff" for ch in text or "")


def family(text: str) -> str:
    return "Arab" if has_arabic(text) else "Deva" if any("\u0900" <= ch <= "\u097f" for ch in text or "") else "Latin"


class Doc(FPDF):
    def __init__(self, fmt="A4", margin: float = 16, orientation: str = "P"):
        super().__init__(orientation=orientation, unit="mm", format=fmt)
        for fam, (reg, bold) in FONT_FILES.items():
            self.add_font(fam, "", str(FONTS / reg))
            self.add_font(fam, "B", str(FONTS / bold))
        self.set_fallback_fonts(["Latin", "Deva", "Arab"], exact_match=False)
        self.set_auto_page_break(True, margin=margin)
        self.set_margins(margin, margin, margin)

    def line_of(self, text: str, size: float = 11, bold: bool = False, color=INK, align: str = "L", h: float | None = None, x: float | None = None, w: float | None = None):
        rtl = has_arabic(text)
        self.set_text_shaping(True, direction="rtl" if rtl else "ltr")
        self.set_font(family(text), "B" if bold else "", size)
        self.set_text_color(*color)
        if x is not None:
            self.set_x(x)
        self.multi_cell(w or self.epw, h or size * 0.52, text, align="R" if rtl and align == "L" else align, new_x="LMARGIN", new_y="NEXT")

    def logo(self, x: float, y: float, w: float) -> None:
        self.image(str(STATIC / "img" / "icon-192.png"), x=x, y=y, w=w, h=w)


FOOT = {"en": "Made with NyayDost by Ibtidaa Tech. Check every word before you sign or send. Not legal advice.", "hi": "NyayDost (Ibtidaa Tech) से बनाया। हस्ताक्षर या भेजने से पहले हर शब्द जाँचिए। क़ानूनी सलाह नहीं।", "ur": "NyayDost (Ibtidaa Tech) سے بنایا۔ دستخط یا بھیجنے سے پہلے ہر لفظ جانچیں۔ قانونی مشورہ نہیں۔"}


class Letter(Doc):
    """A plain paper without any logo or colour, because offices and courts expect one."""

    lang = "en"

    def footer(self) -> None:
        self.set_y(-12)
        self.line_of(f"{self.page_no()}", 8, False, MUTED, "C")


def to_pdf(lines: list[tuple[str, str]], lang: str, title: str) -> bytes:
    pdf = Letter(margin=20)
    pdf.add_page()
    align = "R" if lang == "ur" else "L"
    for mark, text in lines:
        if not text:
            pdf.ln(3)
            continue
        if mark == "T":
            pdf.line_of(text, 14, True, INK, "C")
            pdf.ln(1.5)
        elif mark == "H":
            pdf.line_of(text, 11.5, True, INK, align)
            pdf.ln(1)
        elif mark == "R":
            pdf.line_of(text, 11.5, False, INK, "L" if lang == "ur" else "R")
        elif mark == "N":
            pdf.line_of(text, 11.5, False, INK, align)
            pdf.ln(1.4)
        else:
            pdf.line_of(text, 11.5, False, INK, align)
            pdf.ln(0.6)
    pdf.set_title(title)
    pdf.set_creator(f"{APP_NAME} by {COMPANY['name']}")
    return bytes(pdf.output())


def to_docx(lines: list[tuple[str, str]], lang: str, title: str) -> bytes:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt

    d = Document()
    for s in d.sections:
        s.page_width, s.page_height = Cm(21), Cm(29.7)
        s.left_margin = s.right_margin = Cm(2.3)
        s.top_margin = s.bottom_margin = Cm(2)
    font = {"en": "Calibri", "hi": "Nirmala UI", "ur": "Noto Naskh Arabic"}[lang]
    base = d.styles["Normal"]
    base.font.name, base.font.size = font, Pt(11.5)
    rf = base.element.get_or_add_rPr().get_or_add_rFonts()
    for k in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(k), font)
    base.paragraph_format.space_after = Pt(5)
    for mark, text in lines:
        if not text:
            continue
        p = d.add_paragraph()
        run = p.add_run(text)
        run.bold = mark in ("T", "H")
        if mark == "T":
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            run.font.size = Pt(14)
        elif mark == "R":
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        rpr = run._element.get_or_add_rPr()
        if mark in ("T", "H"):
            rpr.append(OxmlElement("w:bCs"))
        size = OxmlElement("w:szCs")
        size.set(qn("w:val"), "28" if mark == "T" else "23")
        rpr.append(size)
        if lang == "ur":  # right-to-left paragraph; Word then reads start and end the other way round
            p._p.get_or_add_pPr().insert_element_before(OxmlElement("w:bidi"), "w:adjustRightInd", "w:snapToGrid", "w:spacing", "w:ind", "w:contextualSpacing", "w:jc", "w:rPr")
            rpr.append(OxmlElement("w:rtl"))
    d.core_properties.title, d.core_properties.author = title, ""
    d.core_properties.comments = FOOT[lang]
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()

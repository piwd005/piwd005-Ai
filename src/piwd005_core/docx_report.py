"""Reusable styled .docx audit & UAT report builder (Navy #1B365D + status badges)."""

import os
import zipfile
from typing import Optional

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

NAVY = RGBColor(0x1B, 0x36, 0x5D)
SLATE = RGBColor(0x47, 0x55, 0x69)
DARK = RGBColor(0x1E, 0x29, 0x3B)

STATUS_BG = {
    "PASS": ("DCFCE7", RGBColor(0x16, 0x65, 0x34)),
    "FAIL": ("FEE2E2", RGBColor(0x99, 0x1B, 0x1B)),
    "BLOCKED": ("FEF3C7", RGBColor(0x92, 0x40, 0x0E)),
    "INFO": ("DBEAFE", RGBColor(0x1E, 0x40, 0xAF)),
}


def _shade_cell(cell, hex_color: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 120, right: int = 120) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for m, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


class DocxReport:
    """Styled polyglot engineering audit & UAT .docx report builder."""

    def __init__(self, title: str, subtitle: str = ""):
        self.doc = Document()
        for sec in self.doc.sections:
            sec.top_margin = Inches(0.65)
            sec.bottom_margin = Inches(0.65)
            sec.left_margin = Inches(0.65)
            sec.right_margin = Inches(0.65)
        normal = self.doc.styles["Normal"]
        normal.font.name = "Calibri"
        normal.font.size = Pt(10)
        normal.font.color.rgb = DARK

        tp = self.doc.add_paragraph()
        tp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        tp.paragraph_format.space_after = Pt(4)
        tr = tp.add_run(title)
        tr.bold = True
        tr.font.size = Pt(18)
        tr.font.color.rgb = NAVY

        if subtitle:
            sp = self.doc.add_paragraph()
            sp.alignment = WD_ALIGN_PARAGRAPH.CENTER
            sp.paragraph_format.space_after = Pt(10)
            sr = sp.add_run(subtitle)
            sr.font.size = Pt(10)
            sr.font.color.rgb = SLATE

    def add_heading(self, text: str):
        p = self.doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.keep_with_next = True
        r = p.add_run(text)
        r.bold = True
        r.font.size = Pt(13)
        r.font.color.rgb = NAVY
        return p

    def add_verdict_banner(self, verdict: str, summary: str = ""):
        vp = self.doc.add_paragraph()
        vp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        vp.paragraph_format.space_before = Pt(2)
        vp.paragraph_format.space_after = Pt(10)
        vr1 = vp.add_run("Overall Verdict: ")
        vr1.bold = True
        vr1.font.size = Pt(12)
        vr1.font.color.rgb = NAVY
        _, v_fg = STATUS_BG.get(verdict, ("F8FAFC", DARK))
        vr2 = vp.add_run(verdict)
        vr2.bold = True
        vr2.font.size = Pt(12)
        vr2.font.color.rgb = v_fg
        if summary:
            vr3 = vp.add_run(f"  ({summary})")
            vr3.font.size = Pt(10)
            vr3.font.color.rgb = SLATE
        return vp

    def add_paragraph(self, text: str, bold: bool = False):
        p = self.doc.add_paragraph()
        r = p.add_run(text)
        r.bold = bold
        return p

    def add_table(self, headers: list[str], rows_data: list[list], widths: list[float], status_col: Optional[int] = None):
        table = self.doc.add_table(rows=1, cols=len(headers))
        table.style = "Table Grid"
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False

        for idx, text in enumerate(headers):
            cell = table.rows[0].cells[idx]
            cell.width = Inches(widths[idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            _shade_cell(cell, "1B365D")
            _set_cell_margins(cell, 100, 100, 120, 120)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            run = p.add_run(text)
            run.bold = True
            run.font.size = Pt(9.5)
            run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

        for r_idx, rdata in enumerate(rows_data):
            row = table.add_row()
            bg = "F8FAFC" if r_idx % 2 == 1 else "FFFFFF"
            for c_idx, val in enumerate(rdata):
                cell = row.cells[c_idx]
                cell.width = Inches(widths[c_idx])
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
                _set_cell_margins(cell, 75, 75, 110, 110)
                p = cell.paragraphs[0]
                p.paragraph_format.space_before = Pt(0)
                p.paragraph_format.space_after = Pt(0)
                run = p.add_run(str(val))
                run.font.size = Pt(9)
                if status_col is not None and c_idx == status_col and val in STATUS_BG:
                    s_bg, s_fg = STATUS_BG[val]
                    _shade_cell(cell, s_bg)
                    run.bold = True
                    run.font.color.rgb = s_fg
                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                else:
                    _shade_cell(cell, bg)
                    run.font.color.rgb = DARK
                    if c_idx == 0:
                        run.bold = True
        return table

    def add_evidence(self, img_path: str, caption: str, width_inches: float = 6.2) -> None:
        if not os.path.isfile(img_path):
            raise FileNotFoundError(f"Missing verified screenshot: {img_path}")
        cp = self.doc.add_paragraph()
        cp.paragraph_format.space_before = Pt(8)
        cp.paragraph_format.space_after = Pt(3)
        cp.paragraph_format.keep_with_next = True
        cr = cp.add_run(caption)
        cr.bold = True
        cr.font.size = Pt(9.5)
        cr.font.color.rgb = NAVY

        ip = self.doc.add_paragraph()
        ip.alignment = WD_ALIGN_PARAGRAPH.CENTER
        ip.paragraph_format.space_after = Pt(8)
        ip.add_run().add_picture(img_path, width=Inches(width_inches))

    def save_and_verify(self, out_path: str) -> dict:
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        self.doc.save(out_path)
        size = os.path.getsize(out_path)
        with zipfile.ZipFile(out_path, "r") as zf:
            media = [n for n in zf.namelist() if n.startswith("word/media/")]
        return {"path": out_path, "bytes": size, "media_count": len(media)}

    @staticmethod
    def check_privacy_leaks(docx_path: str, no_url_db: bool = True, forbidden_terms: Optional[list[str]] = None) -> list[str]:
        import re
        url_re = re.compile(r"(?:https?://\S+|localhost:\d+|127\.0\.0\.1:\d+)", re.I)
        doc = Document(docx_path)
        text = "\n".join(
            [p.text for p in doc.paragraphs if p.text]
            + [c.text for t in doc.tables for r in t.rows for c in r.cells if c.text]
        )
        leaks: list[str] = []
        if no_url_db:
            for m in url_re.finditer(text):
                leaks.append(f"URL leak: {m.group(0)}")
        for term in forbidden_terms or []:
            if term and term in text:
                leaks.append(f"Forbidden term leak: {term}")
        return leaks


UATDocxReport = DocxReport

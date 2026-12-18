"""Export Markdown reports to branded PDF and DOCX."""
import re
from pathlib import Path
from docx import Document
from docx.shared import Pt, RGBColor
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from ..config import get_settings

NAVY = "#0B1F3A"


def _slug(t: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", t.lower()).strip("-")[:60] or "report"


def _blocks(md: str):
    """Yield ('h1'|'h2'|'h3'|'p'|'li'|'table', payload) from simple Markdown."""
    lines, i = md.splitlines(), 0
    while i < len(lines):
        ln = lines[i].rstrip()
        if ln.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) or c == "---" for c in cells):
                    rows.append(cells)
                i += 1
            yield "table", rows; continue
        m = re.match(r"(#{1,3}) (.*)", ln)
        if m: yield f"h{len(m.group(1))}", m.group(2)
        elif re.match(r"\s*([-*]|\d+\.) ", ln): yield "li", re.sub(r"^\s*([-*]|\d+\.) ", "", ln)
        elif ln.strip(): yield "p", ln.lstrip("> ")
        i += 1


def _clean(t: str) -> str:
    return re.sub(r"\*+|`", "", t)


def _rl(t: str) -> str:
    t = t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
    return re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", re.sub(r"(?<!\*)\*(?!\*)([^*]+)\*(?!\*)", r"<i>\1</i>", t))


def to_pdf(title: str, md: str, mode: str) -> str:
    out = Path(get_settings().exports_dir) / f"{_slug(title)}.pdf"
    ss = getSampleStyleSheet()
    h = {1: ParagraphStyle("h1", parent=ss["Heading1"], textColor=colors.HexColor(NAVY)), 2: ParagraphStyle("h2", parent=ss["Heading2"], textColor=colors.HexColor("#2F6FDE")),
         3: ParagraphStyle("h3", parent=ss["Heading3"])}
    doc = SimpleDocTemplate(str(out), pagesize=A4, title=title, author="Swiss Build AI Business Assistant", topMargin=60, bottomMargin=50)

    def footer(c, d):
        c.saveState(); c.setFont("Helvetica", 8); c.setFillColor(colors.grey)
        c.drawString(40, 28, f"Swiss Build (Pty) Ltd - AI Business Assistant - generated {mode.upper()} - synthetic demo data")
        c.drawRightString(555, 28, f"Page {d.page}"); c.setFillColor(colors.HexColor(NAVY)); c.rect(0, 810, 595, 32, fill=1, stroke=0)
        c.setFillColor(colors.white); c.setFont("Helvetica-Bold", 11); c.drawString(40, 820, "SWISS BUILD (PTY) LTD"); c.restoreState()
    story = [Spacer(1, 6), Paragraph(_rl(title), h[1])]
    for kind, p in _blocks(md):
        if kind in ("h1", "h2", "h3"): story.append(Paragraph(_rl(p), h[int(kind[1])]))
        elif kind == "li": story.append(Paragraph("&bull; " + _rl(p), ss["BodyText"]))
        elif kind == "p": story.append(Paragraph(_rl(p), ss["BodyText"]))
        elif kind == "table" and p:
            t = Table([[Paragraph(_rl(c), ss["BodyText"]) for c in r] for r in p], repeatRows=1)
            t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#DCE6F7")), ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))
            story += [Spacer(1, 4), t, Spacer(1, 6)]
    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return str(out)


def to_docx(title: str, md: str, mode: str) -> str:
    out = Path(get_settings().exports_dir) / f"{_slug(title)}.docx"
    d = Document()
    d.styles["Normal"].font.name = "Calibri"; d.styles["Normal"].font.size = Pt(10.5)
    hp = d.add_paragraph(); r = hp.add_run("SWISS BUILD (PTY) LTD"); r.bold = True; r.font.color.rgb = RGBColor(0x0B, 0x1F, 0x3A)
    d.add_heading(title, 0)
    for kind, p in _blocks(md):
        if kind in ("h1", "h2", "h3"): d.add_heading(_clean(p), int(kind[1]))
        elif kind == "li": d.add_paragraph(_clean(p), style="List Bullet")
        elif kind == "p": d.add_paragraph(_clean(p))
        elif kind == "table" and p:
            t = d.add_table(rows=len(p), cols=len(p[0])); t.style = "Light Grid Accent 1"
            for ri, row in enumerate(p):
                for ci, c in enumerate(row[:len(p[0])]): t.cell(ri, ci).text = _clean(c)
    f = d.sections[0].footer.paragraphs[0]; f.text = f"Generated {mode.upper()} by Swiss Build AI Business Assistant - synthetic demo data"
    d.save(str(out)); return str(out)

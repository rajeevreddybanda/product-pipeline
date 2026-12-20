"""PDF (ReportLab) and cover image (Pillow) builders."""
import textwrap
from pathlib import Path
from xml.sax.saxutils import escape
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (ListFlowable, ListItem, PageBreak, Paragraph,
                                SimpleDocTemplate, Spacer)


def build_pdf(spec: dict, path: Path) -> Path:
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Title"], fontSize=26, leading=32, textColor=colors.HexColor("#1f3a5f"))
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], textColor=colors.HexColor("#1f3a5f"), spaceBefore=14)
    body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=11, leading=16)
    doc = SimpleDocTemplate(str(path), pagesize=A4, leftMargin=20*mm, rightMargin=20*mm,
                            topMargin=20*mm, bottomMargin=20*mm, title=spec["title"])
    flow = [Spacer(1, 60*mm), Paragraph(escape(spec["title"]), h1),
            Paragraph(escape(spec.get("subtitle", "")), ss["Heading3"]), PageBreak()]
    for para in str(spec.get("intro", "")).split("\n"):
        if para.strip():
            flow.append(Paragraph(escape(para), body)); flow.append(Spacer(1, 4*mm))
    for s in spec["sections"]:
        flow += [Paragraph(escape(s["heading"]), h2), Paragraph(escape(s.get("body", "")), body), Spacer(1, 2*mm)]
        flow.append(ListFlowable([ListItem(Paragraph(escape(str(i)), body)) for i in s["items"]],
                                 bulletType="bullet", start="•"))
    doc.build(flow)
    return path


def _font(size: int):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/Library/Fonts/Arial Bold.ttf", "C:/Windows/Fonts/arialbd.ttf"):
        try:
            return ImageFont.truetype(p, size)
        except OSError:
            continue
    return ImageFont.load_default(size)


def make_cover(spec: dict, path: Path) -> Path:
    w, h = 1280, 720
    img = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(img)
    for y in range(h):  # vertical gradient
        t = y / h
        d.line([(0, y), (w, y)], fill=(int(31 + 40*t), int(58 + 60*t), int(95 + 80*t)))
    title_font, sub_font = _font(72), _font(34)
    lines, line = [], ""
    for word in spec["title"].split():
        test = f"{line} {word}".strip()
        if d.textlength(test, font=title_font) > w - 160:
            lines.append(line); line = word
        else:
            line = test
    lines.append(line)
    y = 200
    for ln in lines[:4]:
        d.text((80, y), ln, font=title_font, fill="white"); y += 88
    for ln in textwrap.wrap(spec.get("subtitle", ""), 50)[:2]:
        d.text((80, y + 20), ln, font=sub_font, fill=(220, 230, 245)); y += 44
    img.save(path)
    return path

"""Convertit RAPPORT_CORRECTIFS_ESTIA.md en PDF via reportlab.

Repli utilisé car ni pandoc ni moteur LaTeX (pdflatex/xelatex) ne sont
installés sur la machine. Parseur Markdown minimal mais suffisant pour ce
rapport : titres (#, ##, ###), listes (-), tableaux (| ... |), blocs de code
(```), gras (**...**) et code inline (`...`).
"""
from __future__ import annotations

import html
import re
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    HRFlowable,
    Paragraph,
    Preformatted,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "RAPPORT_CORRECTIFS_ESTIA.md"
OUT = ROOT / "RAPPORT_CORRECTIFS_ESTIA.pdf"

NAVY = colors.HexColor("#0D1B2A")
ORANGE = colors.HexColor("#E8611A")
CODEBG = colors.HexColor("#F6F8FA")

styles = getSampleStyleSheet()
H1 = ParagraphStyle("H1", parent=styles["Title"], textColor=NAVY, fontSize=20, spaceAfter=14)
H2 = ParagraphStyle("H2", parent=styles["Heading1"], textColor=NAVY, fontSize=15, spaceBefore=14, spaceAfter=8)
H3 = ParagraphStyle("H3", parent=styles["Heading2"], textColor=ORANGE, fontSize=12.5, spaceBefore=10, spaceAfter=6)
BODY = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=10, leading=14, alignment=TA_LEFT)
BULLET = ParagraphStyle("Bullet", parent=BODY, leftIndent=14, bulletIndent=4, spaceAfter=3)
CODE = ParagraphStyle("Code", parent=styles["Code"], fontSize=8.2, leading=10.5, backColor=CODEBG,
                      borderColor=colors.HexColor("#DDDDDD"), borderWidth=0.5, borderPadding=6,
                      leftIndent=2, textColor=colors.HexColor("#222222"))


def inline(text: str) -> str:
    """Convertit gras **..** et code `..` en balises reportlab, échappe le reste."""
    out, i = [], 0
    pattern = re.compile(r"\*\*(.+?)\*\*|`(.+?)`")
    for m in pattern.finditer(text):
        out.append(html.escape(text[i:m.start()]))
        if m.group(1) is not None:
            out.append(f"<b>{html.escape(m.group(1))}</b>")
        else:
            out.append(f'<font face="Courier" color="#B0306A">{html.escape(m.group(2))}</font>')
        i = m.end()
    out.append(html.escape(text[i:]))
    return "".join(out)


def build_table(rows: list[list[str]], story: list) -> None:
    data = [[Paragraph(inline(c), BODY) for c in row] for row in rows]
    tbl = Table(data, repeatRows=1, hAlign="LEFT")
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BBBBBB")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, CODEBG]),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 8))


def main() -> None:
    lines = SRC.read_text(encoding="utf-8").splitlines()
    story: list = []
    i, n = 0, len(lines)
    while i < n:
        line = lines[i]
        # Bloc de code
        if line.strip().startswith("```"):
            i += 1
            buf = []
            while i < n and not lines[i].strip().startswith("```"):
                buf.append(lines[i])
                i += 1
            i += 1
            story.append(Preformatted("\n".join(buf) or " ", CODE))
            story.append(Spacer(1, 6))
            continue
        # Tableau
        if line.lstrip().startswith("|") and "|" in line.strip("| "):
            rows = []
            while i < n and lines[i].lstrip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c) <= set("-: ") for c in cells):  # ignore séparateur ---
                    rows.append(cells)
                i += 1
            if rows:
                build_table(rows, story)
            continue
        stripped = line.strip()
        if stripped == "---":
            story.append(Spacer(1, 4))
            story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#CCCCCC")))
            story.append(Spacer(1, 6))
        elif stripped.startswith("### "):
            story.append(Paragraph(inline(stripped[4:]), H3))
        elif stripped.startswith("## "):
            story.append(Paragraph(inline(stripped[3:]), H2))
        elif stripped.startswith("# "):
            story.append(Paragraph(inline(stripped[2:]), H1))
        elif stripped.startswith("- "):
            story.append(Paragraph(inline(stripped[2:]), BULLET, bulletText="•"))
        elif stripped == "":
            story.append(Spacer(1, 4))
        else:
            story.append(Paragraph(inline(stripped), BODY))
        i += 1

    doc = SimpleDocTemplate(
        str(OUT), pagesize=A4,
        topMargin=2 * cm, bottomMargin=2 * cm, leftMargin=2 * cm, rightMargin=2 * cm,
        title="Rapport de correctifs — ESTIA", author="Sanaa Ammar",
    )
    doc.build(story)
    print(f"PDF généré : {OUT}")


if __name__ == "__main__":
    main()

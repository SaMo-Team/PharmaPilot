"""Generate compact Arabic/English PDF reports for PharmaPilot."""

from __future__ import annotations

from datetime import datetime
from html import escape
from io import BytesIO
from pathlib import Path
import re
import arabic_reshaper
from bidi.algorithm import get_display

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
)

FONT_REGULAR = Path("/System/Library/Fonts/Supplemental/Arial.ttf")
FONT_BOLD = Path("/System/Library/Fonts/Supplemental/Arial Bold.ttf")

def _register_fonts() -> None:
    if not FONT_REGULAR.is_file() or not FONT_BOLD.is_file():
        raise FileNotFoundError(
            "Arial fonts were not found. Please check the font paths for your operating system."
        )

    if "PharmaArial" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("PharmaArial", str(FONT_REGULAR)))

    if "PharmaArial-Bold" not in pdfmetrics.getRegisteredFontNames():
        pdfmetrics.registerFont(TTFont("PharmaArial-Bold", str(FONT_BOLD)))


def _prepare_text(value: object) -> str:
    text = str(value if value is not None else "")
    shaped = arabic_reshaper.reshape(text)
    return escape(get_display(shaped)).replace("\n", "<br/>")

def _inline_markdown(text: str) -> str:
    """Convert basic Markdown bold syntax into ReportLab markup."""
    parts = re.split(r"(\*\*.*?\*\*)", str(text))

    result = []
    for part in parts:
        if part.startswith("**") and part.endswith("**"):
            content = _prepare_text(part[2:-2])
            result.append(f"<b>{content}</b>")
        else:
            result.append(_prepare_text(part))

    return "".join(result)


def _split_markdown_row(line: str) -> list[str]:
    """Split a Markdown table row into cells."""
    line = line.strip()

    if line.startswith("|"):
        line = line[1:]
    if line.endswith("|"):
        line = line[:-1]

    return [cell.strip() for cell in line.split("|")]


def _is_table_separator(line: str) -> bool:
    """Check whether a Markdown line is a table separator."""
    cells = _split_markdown_row(line)

    return bool(cells) and all(
        re.fullmatch(r":?-{3,}:?", cell.replace(" ", ""))
        for cell in cells
    )


def add_markdown_content(story, content, page_width, styles):
    """Render Markdown text, headings, lists and tables into PDF elements."""

    body_style = styles["body"]
    heading_style = styles["heading"]

    table_header_style = ParagraphStyle(
        "PDFTableHeader",
        fontName="PharmaArial-Bold",
        fontSize=7,
        leading=9,
        alignment=TA_CENTER,
        textColor=colors.white,
        wordWrap="CJK",
    )

    table_cell_style = ParagraphStyle(
        "PDFTableCell",
        fontName="PharmaArial",
        fontSize=7,
        leading=9,
        alignment=TA_CENTER,
        wordWrap="CJK",
    )

    lines = str(content).splitlines()
    i = 0

    while i < len(lines):
        line = lines[i].strip()

        if not line:
            story.append(Spacer(1, 2 * mm))
            i += 1
            continue

        # Markdown table
        if (
            "|" in line
            and i + 1 < len(lines)
            and _is_table_separator(lines[i + 1])
        ):
            headers = _split_markdown_row(line)
            rows = [headers]
            i += 2

            while i < len(lines) and "|" in lines[i]:
                rows.append(_split_markdown_row(lines[i]))
                i += 1

            column_count = len(headers)

            normalized_rows = []
            for row in rows:
                row = row[:column_count]
                row += [""] * (column_count - len(row))
                normalized_rows.append(row)

            table_data = []

            for row_index, row in enumerate(normalized_rows):
                style = (
                    table_header_style
                    if row_index == 0
                    else table_cell_style
                )

                table_data.append([
                    Paragraph(_inline_markdown(cell), style)
                    for cell in row
                ])

            # Give longer columns more room.
            if column_count == 6:
                weights = [0.08, 0.24, 0.08, 0.12, 0.10, 0.38]
            else:
                weights = [1] * column_count

            total_weight = sum(weights)
            widths = [
                page_width * weight / total_weight
                for weight in weights
            ]

            pdf_table = Table(
                table_data,
                colWidths=widths,
                repeatRows=1,
                hAlign="CENTER",
            )

            pdf_table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0),
                 colors.HexColor("#17365D")),
                ("BACKGROUND", (0, 1), (-1, -1),
                 colors.HexColor("#F3F6FA")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("GRID", (0, 0), (-1, -1), 0.5,
                 colors.HexColor("#B8C7D9")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]))

            story.append(pdf_table)
            story.append(Spacer(1, 4 * mm))
            continue

        # Markdown headings
        if line.startswith("### "):
            story.append(Paragraph(
                _inline_markdown(line[4:]), heading_style
            ))
            i += 1
            continue

        if line.startswith("## "):
            story.append(Paragraph(
                _inline_markdown(line[3:]), heading_style
            ))
            i += 1
            continue

        # Bullet lists
        if line.startswith(("- ", "* ")):
            bullet_text = _inline_markdown(line[2:])
            story.append(Paragraph(
                "&#8226;&nbsp; " + bullet_text,
                body_style
            ))
            i += 1
            continue

        # Normal paragraphs
        story.append(Paragraph(
            _inline_markdown(line),
            body_style
        ))
        i += 1


def build_pdf_report(
    *,
    goal: str,
    final_text: str,
    status: str,
    seconds: float = 0,
    tool_calls: int = 0,
    cost_usd: float | None = None,
    action_ids: list[int] | None = None,
    run_id: int | None = None,
    requested_by: str = "",
) -> bytes:
    _register_fonts()
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title="PharmaPilot Agent Report",
        author="PharmaPilot",
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "PharmaTitle",
        parent=styles["Title"],
        fontName="PharmaArial-Bold",
        fontSize=18,
        leading=22,
        alignment=TA_CENTER,
        textColor=colors.HexColor("#17365D"),
        spaceAfter=2,
    )

    subtitle_style = ParagraphStyle(
        "PharmaSubtitle",
        parent=title_style,
        fontSize=10,
        leading=13,
        spaceAfter=8,
    )

    heading_style = ParagraphStyle(
        "PharmaHeading",
        parent=styles["Heading2"],
        fontName="PharmaArial-Bold",
        fontSize=11,
        leading=15,
        alignment=TA_RIGHT,
        textColor=colors.HexColor("#17365D"),
    )

    english_heading_style = ParagraphStyle(
        "PharmaEnglishHeading",
        parent=heading_style,
        alignment=TA_LEFT,
        fontSize=10,
    )

    label_ar_style = ParagraphStyle(
        "PharmaArabicLabel",
        fontName="PharmaArial-Bold",
        fontSize=9,
        leading=12,
        alignment=TA_RIGHT,
    )

    label_en_style = ParagraphStyle(
        "PharmaEnglishLabel",
        fontName="PharmaArial-Bold",
        fontSize=9,
        leading=12,
        alignment=TA_LEFT,
        textColor=colors.HexColor("#555555"),
    )

    value_style = ParagraphStyle(
        "PharmaValue",
        fontName="PharmaArial",
        fontSize=9,
        leading=12,
        alignment=TA_CENTER,
        spaceAfter=1,
    )

    body_style = ParagraphStyle(
        "PharmaBody",
        fontName="PharmaArial",
        fontSize=9,
        leading=13,
        alignment=TA_RIGHT,
        spaceAfter=4,
    )
    markdown_styles = {
    "body": body_style,
    "heading": heading_style,
}
    date_style = ParagraphStyle(
        "PharmaDate",
        parent=value_style,
        alignment=TA_CENTER,
    )

    page_width = A4[0] - 36 * mm
    half_width = page_width / 2

    story = [
        Paragraph(_prepare_text("تقرير وكيل PharmaPilot"), title_style),
        Paragraph("PharmaPilot Agent Report", subtitle_style),
    ]

    def add_bilingual_heading(arabic: str, english: str) -> None:
        table = Table(
            [[
                Paragraph(escape(english), english_heading_style),
                Paragraph(_prepare_text(arabic), heading_style),
            ]],
            colWidths=[half_width, half_width],
        )
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1),
             colors.HexColor("#EDF3F8")),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 7),
            ("RIGHTPADDING", (0, 0), (-1, -1), 7),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(table)
        story.append(Spacer(1, 3 * mm))

    def add_detail(arabic: str, english: str, value: object) -> None:
        table = Table(
            [
                [
                    Paragraph(escape(english), label_en_style),
                    Paragraph(_prepare_text(arabic), label_ar_style),
                ],
                [
                    Paragraph(escape(str(value)), value_style),
                    "",
                ],
            ],
            colWidths=[half_width, half_width],
        )
        table.setStyle(TableStyle([
            ("SPAN", (0, 1), (1, 1)),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ("TOPPADDING", (0, 0), (-1, -1), 1),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 1),
        ]))
        story.append(table)
        story.append(Spacer(1, 2 * mm))

    add_bilingual_heading("تفاصيل التنفيذ", "Execution Details")

    details = [
        ("الحالة", "Status", status),
        ("رقم التشغيل", "Run ID", run_id if run_id is not None else "N/A"),
        ("وقت التنفيذ", "Execution Time", f"{seconds:.2f} seconds"),
        ("عدد الأدوات", "Tool Calls", tool_calls),
        ("مقدم الطلب", "Requested By", requested_by or "N/A"),
        (
            "التكلفة التقديرية",
            "Estimated Cost",
            f"${cost_usd:.5f}" if cost_usd is not None else "N/A",
        ),
    ]

    for arabic, english, value in details:
        add_detail(arabic, english, value)

    generated_at = datetime.now().astimezone().strftime(
        "%Y-%m-%d | %H:%M:%S"
    )
    add_detail("تاريخ ووقت التقرير", "Generated At", generated_at)

    add_bilingual_heading("طلب المستخدم", "User Request")
    story.append(Paragraph(_prepare_text(goal), body_style))

    add_bilingual_heading("نتيجة الوكيل", "Agent Result")
    add_markdown_content(
    story=story,
    content=final_text,
    page_width=page_width,
    styles=markdown_styles,
)

    if action_ids:
        add_bilingual_heading("الإجراءات المقترحة", "Proposed Actions")
        for action_id in action_ids:
            add_detail("رقم الإجراء", "Action ID", action_id)

    def add_page_number(canvas, doc):
        canvas.saveState()
        canvas.setFont("PharmaArial", 8)
        canvas.setFillColor(colors.HexColor("#666666"))
        canvas.drawRightString(
            A4[0] - 18 * mm,
            9 * mm,
            f"PharmaPilot | Page {doc.page}",
        )
        canvas.restoreState()

    document.build(
        story,
        onFirstPage=add_page_number,
        onLaterPages=add_page_number,
    )

    return buffer.getvalue()

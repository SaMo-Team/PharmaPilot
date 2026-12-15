"""Build the PharmaPilot agent report as an A4 PDF (Arabic + English).

The agent answers in Markdown, so the report renders it properly: headings,
bullet lists, tables, **bold** and `code`. Arabic text is shaped and laid out
right-to-left line by line (wrap first, then reorder), so long Arabic
paragraphs read in the right order.
"""

from __future__ import annotations

import re
from datetime import datetime
from html import escape
from io import BytesIO
from pathlib import Path

import arabic_reshaper
from bidi.algorithm import get_display
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.utils import simpleSplit
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as rl_canvas
from reportlab.platypus import (
    KeepTogether, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

# ----------------------------------------------------------------- palette
NAVY = colors.HexColor("#17365D")
INK = colors.HexColor("#1F2933")
MUTED = colors.HexColor("#5F6B7A")
RULE = colors.HexColor("#D5DDE6")
PANEL = colors.HexColor("#F5F7FA")
ZEBRA = colors.HexColor("#F8FAFC")
CODE = colors.HexColor("#1F4E79")
STATUS_COLORS = {  # status -> (background, text)
    "ok": (colors.HexColor("#E6F4EC"), colors.HexColor("#1B6B45")),
    "bad": (colors.HexColor("#FBE9E9"), colors.HexColor("#A32626")),
    "warn": (colors.HexColor("#FDF3E1"), colors.HexColor("#8A5A00")),
}

PAGE_W, PAGE_H = A4
MARGIN_X = 18 * mm
CONTENT_W = PAGE_W - 2 * MARGIN_X

# ------------------------------------------------------------------- fonts
# (regular, bold, italic, bold-italic). The first set whose regular + bold
# files exist is used. All of them contain Arabic glyphs.
_FONT_SETS = [
    ("C:/Windows/Fonts/arial.ttf", "C:/Windows/Fonts/arialbd.ttf",
     "C:/Windows/Fonts/ariali.ttf", "C:/Windows/Fonts/arialbi.ttf"),
    ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-Oblique.ttf",
     "/usr/share/fonts/truetype/dejavu/DejaVuSans-BoldOblique.ttf"),
    ("/System/Library/Fonts/Supplemental/Arial.ttf",  # macOS
     "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
     "/System/Library/Fonts/Supplemental/Arial Italic.ttf",
     "/System/Library/Fonts/Supplemental/Arial Bold Italic.ttf"),
    ("/Library/Fonts/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf",
     "/Library/Fonts/Arial Unicode.ttf", "/Library/Fonts/Arial Unicode.ttf"),
]
_MONO_FILES = [
    "C:/Windows/Fonts/consola.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
]

F_REG, F_BOLD, F_MONO = "PP-Regular", "PP-Bold", "PP-Mono"


def _register_fonts() -> None:
    """Register the report fonts once (raises if no Arabic-capable font exists)."""
    registered = pdfmetrics.getRegisteredFontNames()
    if F_REG in registered:
        return
    for regular, bold, italic, bold_italic in _FONT_SETS:
        if Path(regular).is_file() and Path(bold).is_file():
            break
    else:
        raise FileNotFoundError(
            "No font with Arabic support was found (looked for Arial or DejaVu Sans)."
        )
    italic = italic if Path(italic).is_file() else regular
    bold_italic = bold_italic if Path(bold_italic).is_file() else bold
    pdfmetrics.registerFont(TTFont(F_REG, regular))
    pdfmetrics.registerFont(TTFont(F_BOLD, bold))
    pdfmetrics.registerFont(TTFont("PP-Italic", italic))
    pdfmetrics.registerFont(TTFont("PP-BoldItalic", bold_italic))
    pdfmetrics.registerFontFamily(
        F_REG, normal=F_REG, bold=F_BOLD, italic="PP-Italic", boldItalic="PP-BoldItalic"
    )
    mono = next((p for p in _MONO_FILES if Path(p).is_file()), None)
    pdfmetrics.registerFont(TTFont(F_MONO, mono) if mono else TTFont(F_MONO, regular))


# ------------------------------------------------------------ text helpers
_ARABIC = re.compile(r"[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]")
_LATIN = re.compile(r"[A-Za-z]")


def is_rtl(text: str) -> bool:
    """True when the text is mostly Arabic (more Arabic letters than Latin ones)."""
    return len(_ARABIC.findall(text)) > len(_LATIN.findall(text))


def _plain(text: str) -> str:
    """Drop inline Markdown markers (used for right-to-left text and measuring)."""
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"`([^`]+)`", r"\1", text)
    return re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", text)


def _inline_ltr(text: str) -> str:
    """Markdown inline -> ReportLab markup for left-to-right text.

    Short Arabic runs inside English text are shaped and reordered in place.
    """
    out = escape(text, quote=False)
    out = re.sub(r"`([^`]+)`", rf'<font face="{F_MONO}" color="{CODE.hexval()}">\1</font>', out)
    out = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", out)
    out = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"<i>\1</i>", out)
    if _ARABIC.search(out):
        out = get_display(arabic_reshaper.reshape(out), base_dir="L")
    return out


def _rtl_lines(text: str, font: str, size: float, width: float) -> str:
    """Wrap Arabic text to `width`, then reorder each line for display.

    Wrapping must happen before the bidi reorder; otherwise a long paragraph
    shows its last words on the first line.
    """
    shaped = arabic_reshaper.reshape(_plain(text))
    # A small safety margin, so ReportLab never re-wraps an already reordered line.
    lines = simpleSplit(shaped, font, size, width - 4) or [""]
    return "<br/>".join(escape(get_display(line, base_dir="R"), quote=False) for line in lines)


# --------------------------------------------------------- markdown parser
def parse_markdown(markdown: str) -> list[tuple]:
    """Split the agent's Markdown into simple blocks.

    Returns tuples: ("h", level, text) | ("p", text) | ("li", depth, marker, text)
    | ("table", rows) | ("hr",). Inline markup (**bold**, `code`) is kept in text.
    """
    blocks: list[tuple] = []
    paragraph: list[str] = []
    lines = (markdown or "").replace("\r\n", "\n").split("\n")

    def flush() -> None:
        if paragraph:
            blocks.append(("p", " ".join(paragraph)))
            paragraph.clear()

    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.strip()
        if not line:
            flush()
            i += 1
            continue
        if line.startswith("|"):
            flush()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                    rows.append(cells)
                i += 1
            if rows:
                blocks.append(("table", rows))
            continue
        heading = re.match(r"(#{1,6})\s+(.*)", line)
        if heading:
            flush()
            blocks.append(("h", len(heading.group(1)), heading.group(2).strip()))
        elif re.fullmatch(r"(-{3,}|\*{3,}|_{3,})", line):
            flush()
            blocks.append(("hr",))
        elif item := re.match(r"^(\s*)([-*•]|\d+[.)])\s+(.*)", raw):
            flush()
            depth = min(len(item.group(1).expandtabs(4)) // 2, 3)
            marker = "•" if item.group(2) in "-*•" else item.group(2)
            blocks.append(("li", depth, marker, item.group(3)))
        elif (blocks and blocks[-1][0] == "li" and raw[:1].isspace() and not paragraph
              and lines[i - 1].strip()):
            kind, depth, marker, text = blocks[-1]  # wrapped continuation of a list item
            blocks[-1] = (kind, depth, marker, f"{text} {line}")
        else:
            paragraph.append(line)
        i += 1
    flush()
    return blocks


# ------------------------------------------------------------------ styles
def _styles() -> dict[str, ParagraphStyle]:
    base = ParagraphStyle("base", fontName=F_REG, fontSize=9.5, leading=14, textColor=INK)
    s = {
        "body": base,
        "body_rtl": ParagraphStyle("body_rtl", parent=base, alignment=TA_RIGHT),
        "small": ParagraphStyle("small", parent=base, fontSize=8, leading=11, textColor=MUTED),
        "label": ParagraphStyle("label", parent=base, fontSize=7.5, leading=10, textColor=MUTED),
        "value": ParagraphStyle("value", parent=base, fontName=F_BOLD, fontSize=11, leading=14),
        "cell": ParagraphStyle("cell", parent=base, fontSize=8.5, leading=11.5),
        "cell_head": ParagraphStyle("cell_head", parent=base, fontName=F_BOLD, fontSize=8.5,
                                    leading=11.5, textColor=colors.white),
        "brand": ParagraphStyle("brand", parent=base, fontName=F_BOLD, fontSize=18, leading=22,
                                textColor=NAVY),
        "section": ParagraphStyle("section", parent=base, fontName=F_BOLD, fontSize=11.5,
                                  leading=15, textColor=NAVY),
    }
    for level, (size, color) in {1: (13, NAVY), 2: (11.5, NAVY), 3: (10, INK)}.items():
        s[f"h{level}"] = ParagraphStyle(
            f"h{level}", parent=base, fontName=F_BOLD, fontSize=size, leading=size + 4,
            textColor=color, spaceBefore=4 * mm if level == 1 else 3 * mm,
            spaceAfter=1.5 * mm, keepWithNext=1,
        )
    return s


def _block_rtl(text: str, doc_rtl: bool = False) -> bool:
    """Right-to-left if the text is mostly Arabic, or has any Arabic in an Arabic document."""
    return is_rtl(text) or (doc_rtl and bool(_ARABIC.search(text)))


def _para(text: str, style: ParagraphStyle, width: float, bold: bool = False,
          doc_rtl: bool = False) -> Paragraph:
    """Paragraph in the right direction for its language."""
    if _block_rtl(text, doc_rtl):
        font = F_BOLD if bold or style.fontName == F_BOLD else F_REG
        rtl = ParagraphStyle(f"{style.name}_rtl", parent=style, alignment=TA_RIGHT, fontName=font)
        return Paragraph(_rtl_lines(text, font, style.fontSize, width), rtl)
    markup = _inline_ltr(text)
    return Paragraph(f"<b>{markup}</b>" if bold else markup, style)


# ---------------------------------------------------------------- builders
def _table_block(rows: list[list[str]], s: dict, width: float, doc_rtl: bool = False) -> Table:
    """Markdown table -> styled table (navy header, zebra rows, wrapped cells)."""
    ncols = max(len(r) for r in rows)
    # keep a number and its unit together ("92.0 %" never breaks before "%")
    rows = [[re.sub(r"(\d) (%|kg|g|mg|mL|s)(?!\w)", "\\1\u00a0\\2", c) for c in r] for r in rows]
    rows = [r + [""] * (ncols - len(r)) for r in rows]
    pad = 4.5

    def text_w(text: str, font: str = F_REG) -> float:
        return pdfmetrics.stringWidth(_plain(text), font, 8.5)

    # natural = whole cell on one line; minimum = its longest word (never split a code
    # like BATCH-02887). Header cells are bold.
    natural, minimum = [], []
    for c in range(ncols):
        fonts = [F_BOLD] + [F_REG] * (len(rows) - 1)
        natural.append(max(text_w(r[c], f) for r, f in zip(rows, fonts)) + 2 * pad + 2)
        minimum.append(max((text_w(w, f) for r, f in zip(rows, fonts)
                            for w in _plain(r[c]).split(" ")), default=0) + 2 * pad + 2)
    if sum(natural) <= width:  # everything fits: spread the spare room evenly
        widths = [n * width / sum(natural) for n in natural]
    elif sum(minimum) >= width:  # even single words do not fit: scale down
        widths = [m * width / sum(minimum) for m in minimum]
    else:  # give each column its minimum, then share the rest by how much it wants
        spare = width - sum(minimum)
        wants = [n - m for n, m in zip(natural, minimum)]
        widths = [m + spare * w / sum(wants) for m, w in zip(minimum, wants)]

    data = []
    for r_i, row in enumerate(rows):
        style = s["cell_head"] if r_i == 0 else s["cell"]
        data.append([_para(cell, style, widths[c] - 2 * pad, doc_rtl=doc_rtl)
                     for c, cell in enumerate(row)])

    table = Table(data, colWidths=widths, repeatRows=1, hAlign="LEFT")
    commands = [
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LINEBELOW", (0, 0), (-1, -1), 0.5, RULE),
        ("BOX", (0, 0), (-1, -1), 0.5, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), pad),
        ("RIGHTPADDING", (0, 0), (-1, -1), pad),
        ("TOPPADDING", (0, 0), (-1, -1), 3.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3.5),
    ]
    commands += [("BACKGROUND", (0, r), (-1, r), ZEBRA) for r in range(2, len(data), 2)]
    table.setStyle(TableStyle(commands))
    return table


def _markdown_flowables(markdown: str, s: dict, width: float) -> list:
    """Render the agent's Markdown answer."""
    story: list = []
    doc_rtl = is_rtl(markdown)
    for block in parse_markdown(markdown):
        kind = block[0]
        if kind == "h":
            level = min(block[1], 3)
            story.append(_para(block[2], s[f"h{level}"], width, bold=True, doc_rtl=doc_rtl))
        elif kind == "p":
            text = block[1]
            lead = re.match(r"^\*\*(.+?)\*\*\s*(.*)$", text)
            if _block_rtl(text, doc_rtl) and lead:
                # Arabic text loses inline bold, so keep a bold lead-in as its own line.
                story.append(_para(lead.group(1), s["body"], width, bold=True, doc_rtl=doc_rtl))
                if lead.group(2):
                    story.append(_para(lead.group(2), s["body"], width, doc_rtl=doc_rtl))
            else:
                story.append(_para(text, s["body"], width, doc_rtl=doc_rtl))
            story.append(Spacer(1, 2 * mm))
        elif kind == "li":
            _, depth, marker, text = block
            indent = 5 * mm + depth * 5 * mm
            if _block_rtl(text, doc_rtl):
                style = ParagraphStyle("li_rtl", parent=s["body"], alignment=TA_RIGHT,
                                       rightIndent=depth * 5 * mm, spaceAfter=1)
                story.append(Paragraph(
                    _rtl_lines(f"{marker} {text}", F_REG, style.fontSize, width - depth * 5 * mm),
                    style))
            else:
                style = ParagraphStyle("li", parent=s["body"], leftIndent=indent,
                                       bulletIndent=indent - 4 * mm, spaceAfter=1)
                bullet = "–" if marker == "•" and depth else marker
                story.append(Paragraph(_inline_ltr(text), style, bulletText=bullet))
        elif kind == "table":
            story.append(Spacer(1, 1 * mm))
            story.append(_table_block(block[1], s, width, doc_rtl))
            story.append(Spacer(1, 3 * mm))
        elif kind == "hr":
            story.append(Table([[""]], colWidths=[width],
                               style=[("LINEABOVE", (0, 0), (-1, -1), 0.5, RULE)]))
    return story


def _section_heading(english: str, arabic: str, s: dict) -> Table:
    """Bilingual section title: English on the left, Arabic on the right, navy rule below."""
    half = CONTENT_W / 2
    table = Table(
        [[Paragraph(escape(english), s["section"]),
          Paragraph(_rtl_lines(arabic, F_BOLD, 11.5, half),
                    ParagraphStyle("sec_ar", parent=s["section"], alignment=TA_RIGHT))]],
        colWidths=[half, half],
    )
    table.setStyle(TableStyle([
        ("LINEBELOW", (0, 0), (-1, -1), 1, NAVY),
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    return table


def _status_kind(status: str) -> str:
    status = (status or "").lower()
    if status in ("done", "ok", "success", "complete", "executed"):
        return "ok"
    if status in ("failed", "error", "stopped", "rejected"):
        return "bad"
    return "warn"


def _summary_grid(cells: list[tuple[str, str, str]], status: str, s: dict) -> Table:
    """Key facts as a 4-column grid; each cell = bilingual label + value."""
    cols = 4
    col_w = CONTENT_W / cols
    bg, fg = STATUS_COLORS[_status_kind(status)]
    status_value = ParagraphStyle("status_value", parent=s["value"], textColor=fg)
    grid, row = [], []
    for index, (english, arabic, value) in enumerate(cells):
        label = Paragraph(f"{escape(english.upper())}  ·  {_inline_ltr(arabic)}", s["label"])
        style = status_value if index == 0 else s["value"]
        row.append([label, Paragraph(escape(value), style)])
        if len(row) == cols:
            grid.append(row)
            row = []
    if row:
        grid.append(row + [""] * (cols - len(row)))

    table = Table(grid, colWidths=[col_w] * cols)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), PANEL),
        ("BACKGROUND", (0, 0), (0, 0), bg),  # first cell = status, tinted by outcome
        ("INNERGRID", (0, 0), (-1, -1), 0.5, colors.white),
        ("BOX", (0, 0), (-1, -1), 0.5, RULE),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("LEFTPADDING", (0, 0), (-1, -1), 7),
        ("RIGHTPADDING", (0, 0), (-1, -1), 7),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


def _boxed(flowables: list, background=PANEL) -> Table:
    table = Table([[flowables]], colWidths=[CONTENT_W])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), background),
        ("BOX", (0, 0), (-1, -1), 0.5, RULE),
        ("LEFTPADDING", (0, 0), (-1, -1), 9),
        ("RIGHTPADDING", (0, 0), (-1, -1), 9),
        ("TOPPADDING", (0, 0), (-1, -1), 7),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
    ]))
    return table


# ------------------------------------------------------- page decorations
class _NumberedCanvas(rl_canvas.Canvas):
    """Canvas that knows the total page count, for "Page X of Y" footers."""

    def __init__(self, *args, run_label: str = "", **kwargs):
        super().__init__(*args, **kwargs)
        self._pages: list[dict] = []
        self._run_label = run_label

    def showPage(self):  # noqa: N802 (ReportLab API name)
        self._pages.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._pages)
        for state in self._pages:
            self.__dict__.update(state)
            self._decorate(total)
            super().showPage()
        super().save()

    def _decorate(self, total: int) -> None:
        self.saveState()
        self.setStrokeColor(RULE)
        self.setLineWidth(0.5)
        if self._pageNumber > 1:  # running header on continuation pages
            self.setFont(F_BOLD, 8)
            self.setFillColor(NAVY)
            self.drawString(MARGIN_X, PAGE_H - 11 * mm, "PharmaPilot")
            self.setFont(F_REG, 8)
            self.setFillColor(MUTED)
            self.drawRightString(PAGE_W - MARGIN_X, PAGE_H - 11 * mm,
                                 f"Agent Report  ·  {self._run_label}")
            self.line(MARGIN_X, PAGE_H - 13 * mm, PAGE_W - MARGIN_X, PAGE_H - 13 * mm)
        self.line(MARGIN_X, 13 * mm, PAGE_W - MARGIN_X, 13 * mm)
        self.setFont(F_REG, 7.5)
        self.setFillColor(MUTED)
        self.drawString(MARGIN_X, 9 * mm,
                        "PharmaPilot  ·  AI-generated report for internal QA review")
        self.drawRightString(PAGE_W - MARGIN_X, 9 * mm, f"Page {self._pageNumber} of {total}")
        self.restoreState()


# -------------------------------------------------------------- public API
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
    """Return the PDF report for one agent run as bytes."""
    _register_fonts()
    s = _styles()
    buffer = BytesIO()
    run_label = f"Run #{run_id}" if run_id is not None else "Run —"
    generated = datetime.now().astimezone()

    document = SimpleDocTemplate(
        buffer, pagesize=A4,
        # SimpleDocTemplate's frame adds 6 pt padding per side; offset it so the
        # usable width is exactly CONTENT_W (Arabic lines are measured against it).
        leftMargin=MARGIN_X - 6, rightMargin=MARGIN_X - 6, topMargin=18 * mm, bottomMargin=20 * mm,
        title=f"PharmaPilot Agent Report – {run_label}", author="PharmaPilot",
        subject="AI agent run report",
    )
    half = CONTENT_W / 2
    story: list = []

    # Title block: brand on the left, Arabic title on the right.
    title = Table(
        [[
            [Paragraph("PharmaPilot", s["brand"]),
             Paragraph("Agent Report", ParagraphStyle("sub", parent=s["small"], fontSize=9.5))],
            [Paragraph(_rtl_lines("تقرير الوكيل", F_BOLD, 15, half),
                       ParagraphStyle("t_ar", parent=s["brand"], fontSize=15, alignment=TA_RIGHT)),
             Paragraph(f"{run_label}  ·  {generated:%d %b %Y, %H:%M}",
                       ParagraphStyle("meta", parent=s["small"], alignment=TA_RIGHT))],
        ]],
        colWidths=[half, half],
    )
    title.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "BOTTOM"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("LINEBELOW", (0, 0), (-1, -1), 2, NAVY),
    ]))
    story += [title, Spacer(1, 6 * mm)]

    # Key facts.
    actions = list(action_ids or [])
    if cost_usd is None:
        cost = "N/A"
    else:
        cost = f"${cost_usd:.4f}" if cost_usd < 0.01 else f"${cost_usd:.3f}"
    story.append(_summary_grid([
        ("Status", "الحالة", str(status or "unknown").capitalize()),
        ("Run ID", "رقم التشغيل", f"#{run_id}" if run_id is not None else "N/A"),
        ("Duration", "مدة التنفيذ", f"{seconds:.1f} s"),
        ("Tool calls", "عدد الأدوات", str(tool_calls)),
        ("Requested by", "مقدم الطلب", requested_by or "N/A"),
        ("Est. cost", "التكلفة", cost),
        ("Actions", "الإجراءات", str(len(actions))),
        ("Generated", "تاريخ التقرير", f"{generated:%Y-%m-%d %H:%M}"),
    ], status, s))

    # Request.
    story += [Spacer(1, 7 * mm), _section_heading("User Request", "طلب المستخدم", s),
              Spacer(1, 3 * mm)]
    story.append(_boxed([_para(goal or "—", s["body"], CONTENT_W - 18)]))

    # Agent answer (Markdown).
    story += [Spacer(1, 7 * mm), _section_heading("Agent Result", "نتيجة الوكيل", s),
              Spacer(1, 1 * mm)]
    story += _markdown_flowables(final_text or "No final response returned.", s, CONTENT_W)

    # Proposed actions.
    if actions:
        rows = [["Action", "Status", "Next step"]] + [
            [f"#{a}", "Pending approval",
             "A user with the required role reviews it on the Approvals page."]
            for a in actions
        ]
        actions_body = _table_block(rows, s, CONTENT_W)
    else:
        actions_body = Paragraph("No actions were proposed in this run.", s["small"])
    story += [Spacer(1, 5 * mm), KeepTogether([
        _section_heading("Proposed Actions", "الإجراءات المقترحة", s),
        Spacer(1, 3 * mm), actions_body])]

    # Closing note on how decisions are made.
    note = [
        Paragraph(
            "<b>How to read this report.</b> The figures come from deterministic calculation "
            "tools, not from the language model. The agent only proposes actions; each one runs "
            "only after a user with the required role approves it, and every decision is "
            "written to the audit log.", s["small"]),
        Spacer(1, 1.5 * mm),
        Paragraph(_rtl_lines(
            "الأرقام محسوبة بأدوات دقيقة، والوكيل يقترح فقط. لا يُنفَّذ أي إجراء إلا بعد موافقة "
            "مستخدم يملك الصلاحية المطلوبة، وكل قرار يُسجَّل في سجل التدقيق.",
            F_REG, 8, CONTENT_W - 18), ParagraphStyle("note_ar", parent=s["small"],
                                                      alignment=TA_RIGHT)),
    ]
    story += [Spacer(1, 8 * mm), KeepTogether(_boxed(note))]

    document.build(
        story,
        canvasmaker=lambda *a, **k: _NumberedCanvas(*a, run_label=run_label, **k),
    )
    return buffer.getvalue()

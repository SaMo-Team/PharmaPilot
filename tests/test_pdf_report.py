"""Tests for the PDF report: Markdown parsing, text direction and a full build."""

import re

from pharmapilot_agent.pdf_report import build_pdf_report, is_rtl, parse_markdown

SAMPLE = """# Stability results

**Result: 2 confirmed OOS results.** Both are below the limit.

| Study | Assay | Spec |
|---|---|---|
| 104 | **90.2 %** | 92.0–108.0 % |
| 212 | 90.3 % | 92.0–108.0 % |

## What I checked
- **Every result** against its spec.
   - Each run passed `check_hplc_run`.
1. First numbered point
"""


def test_headings_paragraphs_and_lists_are_separate_blocks():
    blocks = parse_markdown(SAMPLE)
    kinds = [b[0] for b in blocks]
    assert blocks[0] == ("h", 1, "Stability results")
    assert ("h", 2, "What I checked") in blocks
    assert kinds.count("li") == 3
    nested = [b for b in blocks if b[0] == "li" and b[1] == 1]
    assert nested and "check_hplc_run" in nested[0][3]
    assert any(b[0] == "li" and b[2] == "1." for b in blocks)


def test_table_rows_are_parsed_and_separator_row_is_dropped():
    table = next(b for b in parse_markdown(SAMPLE) if b[0] == "table")
    rows = table[1]
    assert rows[0] == ["Study", "Assay", "Spec"]
    assert len(rows) == 3  # header + 2 data rows, no "---" row
    assert rows[1][1] == "**90.2 %**"


def test_wrapped_list_line_joins_its_item():
    blocks = parse_markdown("- first part\n  second part\n- next")
    assert blocks[0] == ("li", 0, "•", "first part second part")
    assert blocks[1][3] == "next"


def test_direction_detection():
    assert is_rtl("الجواب: لا، ما بنقدر ننتج الدفعة")
    assert is_rtl("فحصت جاهزية Paracetamol 500 mg بتاريخ 2026-12-01")
    assert not is_rtl("Analyze Stability Studies 104 and 212")


def _build(**overrides):
    args = dict(goal="Check batch readiness", final_text=SAMPLE, status="done", seconds=42,
                tool_calls=14, cost_usd=0.14866, action_ids=[12], run_id=12,
                requested_by="sara")
    args.update(overrides)
    return build_pdf_report(**args)


def test_builds_a_pdf_in_english():
    assert _build().startswith(b"%PDF")


def test_builds_a_pdf_in_arabic_with_no_actions_and_missing_values():
    pdf = _build(
        goal="هل نقدر نصنع 200000 حبة Paracetamol 500 mg بتاريخ 2026-12-01؟",
        final_text="**الجواب: لا.** السبب نقص في مادة Povidone.\n\n- النقص 0.36 kg\n- المورد يحتاج 47 يوم",
        status="failed", action_ids=None, run_id=None, cost_usd=None, requested_by="",
    )
    assert pdf.startswith(b"%PDF")


def test_long_answer_spans_pages():
    long_text = "\n\n".join(f"Paragraph {i}: " + "word " * 120 for i in range(25))
    pdf = _build(final_text=long_text)
    pages = re.findall(rb"/Type /Page(?!s)", pdf)
    assert len(pages) >= 2


def test_indented_line_after_a_blank_line_is_a_new_paragraph():
    blocks = parse_markdown("- month 30.1 for Study 219\n\n  In every case that is early.")
    assert blocks[0] == ("li", 0, "•", "month 30.1 for Study 219")
    assert blocks[1] == ("p", "In every case that is early.")

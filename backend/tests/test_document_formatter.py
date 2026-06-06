from pathlib import Path

import pytest
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Cm, Pt

from app.document_formatter import (
    DEFAULT_SETTINGS,
    classify_paragraph,
    convert_doc_to_docx,
    format_docx,
)


def test_classifies_common_heading_levels():
    assert classify_paragraph("关于加强公文格式管理的通知", is_first_content=True) == "title"
    assert classify_paragraph("一、总体要求") == "heading1"
    assert classify_paragraph("(一) 工作目标") == "heading2"
    assert classify_paragraph("（二）主要任务") == "heading2"
    assert classify_paragraph("1. 具体安排") == "heading3"
    assert classify_paragraph("（1）细化措施") == "heading4"
    assert classify_paragraph("这是正文内容。") == "body"


def test_format_docx_applies_default_styles(tmp_path: Path):
    source = tmp_path / "source.docx"
    output = tmp_path / "output.docx"

    document = Document()
    document.add_paragraph("关于加强公文格式管理的通知")
    document.add_paragraph("一、总体要求")
    document.add_paragraph("(一) 工作目标")
    document.add_paragraph("1. 具体安排")
    document.add_paragraph("（1）细化措施")
    document.add_paragraph("这是正文内容。")
    document.save(source)

    format_docx(source, output, DEFAULT_SETTINGS)

    formatted = Document(output)
    section = formatted.sections[0]
    assert section.top_margin.cm == pytest.approx(Cm(3.7).cm, abs=0.01)
    assert section.bottom_margin.cm == pytest.approx(Cm(3.5).cm, abs=0.01)
    assert section.left_margin.cm == pytest.approx(Cm(2.8).cm, abs=0.01)
    assert section.right_margin.cm == pytest.approx(Cm(2.6).cm, abs=0.01)

    title_run = formatted.paragraphs[0].runs[0]
    assert _east_asia_font(title_run) == "方正小标宋简体"
    assert title_run.font.size == Pt(22)
    assert title_run.bold is False
    assert formatted.paragraphs[0].paragraph_format.line_spacing == Pt(34)

    body_run = formatted.paragraphs[-1].runs[0]
    assert _east_asia_font(body_run) == "仿宋GB2312"
    assert body_run.font.size == Pt(16)
    assert formatted.paragraphs[-1].paragraph_format.line_spacing == Pt(28)
    assert formatted.paragraphs[-1].paragraph_format.first_line_indent == Pt(32)
    assert _first_line_indent_chars(formatted.paragraphs[-1]) == "200"
    assert formatted.paragraphs[0].paragraph_format.first_line_indent in (None, Pt(0))
    for paragraph in formatted.paragraphs[1:]:
        assert paragraph.paragraph_format.first_line_indent == Pt(32)
        assert _first_line_indent_chars(paragraph) == "200"


def test_short_unnumbered_paragraph_after_title_gets_body_indent(tmp_path: Path):
    source = tmp_path / "short-body.docx"
    output = tmp_path / "short-body-output.docx"

    document = Document()
    document.add_paragraph("关于加强公文格式管理的通知")
    document.add_paragraph("请认真落实")
    document.save(source)

    format_docx(source, output, DEFAULT_SETTINGS)

    formatted = Document(output)
    body_paragraph = formatted.paragraphs[1]
    assert _east_asia_font(body_paragraph.runs[0]) == "仿宋GB2312"
    assert body_paragraph.paragraph_format.first_line_indent == Pt(32)
    assert _first_line_indent_chars(body_paragraph) == "200"


def _east_asia_font(run) -> str:
    return run._element.rPr.rFonts.get(qn("w:eastAsia"))


def _first_line_indent_chars(paragraph) -> str | None:
    ind = paragraph._element.pPr.ind
    if ind is None:
        return None
    return ind.get(qn("w:firstLineChars"))


def test_doc_conversion_reports_missing_libreoffice(tmp_path: Path, monkeypatch):
    source = tmp_path / "legacy.doc"
    source.write_bytes(b"legacy")
    monkeypatch.setattr("app.document_formatter.find_libreoffice", lambda: None)

    with pytest.raises(RuntimeError, match="未检测到 LibreOffice"):
        convert_doc_to_docx(source, tmp_path)

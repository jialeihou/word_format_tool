from __future__ import annotations

import copy
import re
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt


DEFAULT_SETTINGS: dict[str, Any] = {
    "styles": {
        "title": {
            "label": "标题",
            "font": "方正小标宋简体",
            "size_pt": 22,
            "bold": False,
            "line_spacing_pt": 34,
            "alignment": "center",
        },
        "body": {
            "label": "正文",
            "font": "仿宋GB2312",
            "size_pt": 16,
            "bold": False,
            "line_spacing_pt": 28,
            "alignment": "left",
        },
        "heading1": {
            "label": "一级标题",
            "font": "黑体",
            "size_pt": 16,
            "bold": False,
            "line_spacing_pt": 28,
            "alignment": "left",
        },
        "heading2": {
            "label": "二级标题",
            "font": "楷体GB2312",
            "size_pt": 16,
            "bold": True,
            "line_spacing_pt": 28,
            "alignment": "left",
        },
        "heading3": {
            "label": "三级标题",
            "font": "仿宋GB2312",
            "size_pt": 16,
            "bold": False,
            "line_spacing_pt": 28,
            "alignment": "left",
        },
        "heading4": {
            "label": "四级标题",
            "font": "仿宋GB2312",
            "size_pt": 16,
            "bold": False,
            "line_spacing_pt": 28,
            "alignment": "left",
        },
        "latin": {
            "label": "英文及数字",
            "font": "Times New Roman",
            "size_pt": 16,
            "bold": False,
        },
        "page_number": {
            "label": "页码",
            "font": "宋体",
            "size_pt": 14,
            "bold": False,
        },
    },
    "margins_cm": {"top": 3.7, "bottom": 3.5, "left": 2.8, "right": 2.6},
    "paragraph": {"first_line_indent_chars": 2},
    "page_numbers": {
        "enabled": True,
        "dash": "一",
        "odd_alignment": "right",
        "even_alignment": "left",
    },
}


CHINESE_NUMERAL = "一二三四五六七八九十"


def clone_default_settings() -> dict[str, Any]:
    return copy.deepcopy(DEFAULT_SETTINGS)


def classify_paragraph(text: str, is_first_content: bool = False) -> str:
    stripped = text.strip()
    if not stripped:
        return "body"
    if re.match(r"^（\d+）", stripped):
        return "heading4"
    if re.match(r"^\d+[\.．、]", stripped):
        return "heading3"
    if re.match(r"^[\(（][%s]+[\)）]" % CHINESE_NUMERAL, stripped):
        return "heading2"
    if re.match(r"^[%s]+[、．.]" % CHINESE_NUMERAL, stripped):
        return "heading1"
    if is_first_content:
        return "title"
    return "body"


def format_docx(source: Path, output: Path, settings: dict[str, Any]) -> None:
    document = Document(source)
    _apply_sections(document, settings)

    first_content_seen = False
    for paragraph in document.paragraphs:
        if not paragraph.text.strip():
            continue
        role = classify_paragraph(paragraph.text, is_first_content=not first_content_seen)
        first_content_seen = True
        _apply_paragraph_style(paragraph, settings["styles"].get(role, settings["styles"]["body"]), settings, role)
        _apply_run_fonts(paragraph, settings, role)

    output.parent.mkdir(parents=True, exist_ok=True)
    document.save(output)


def convert_doc_to_docx(source: Path, output_dir: Path) -> Path:
    binary = find_libreoffice()
    if not binary:
        raise RuntimeError("未检测到 LibreOffice，无法转换 .doc 文件。请安装 LibreOffice 后重试。")

    output_dir.mkdir(parents=True, exist_ok=True)
    result = subprocess.run(
        [
            binary,
            "--headless",
            "--convert-to",
            "docx",
            "--outdir",
            str(output_dir),
            str(source),
        ],
        check=False,
        capture_output=True,
        text=True,
        timeout=90,
    )
    converted = output_dir / f"{source.stem}.docx"
    if result.returncode != 0 or not converted.exists():
        detail = result.stderr.strip() or result.stdout.strip() or "LibreOffice 转换失败。"
        raise RuntimeError(detail)
    return converted


def find_libreoffice() -> str | None:
    for candidate in ("soffice", "libreoffice"):
        path = shutil.which(candidate)
        if path:
            return path
    mac_path = Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    if mac_path.exists():
        return str(mac_path)
    return None


def _apply_sections(document: Document, settings: dict[str, Any]) -> None:
    margins = settings["margins_cm"]
    for section in document.sections:
        section.top_margin = Cm(float(margins["top"]))
        section.bottom_margin = Cm(float(margins["bottom"]))
        section.left_margin = Cm(float(margins["left"]))
        section.right_margin = Cm(float(margins["right"]))
        section.different_first_page_header_footer = False
        section.odd_and_even_pages_header_footer = True
        if section.start_type is None:
            section.start_type = WD_SECTION_START.NEW_PAGE
        if settings.get("page_numbers", {}).get("enabled", True):
            _set_footer(section.footer, settings, "odd")
            _set_footer(section.even_page_footer, settings, "even")


def _apply_paragraph_style(paragraph, style: dict[str, Any], settings: dict[str, Any], role: str) -> None:
    paragraph.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    paragraph.paragraph_format.line_spacing = Pt(float(style.get("line_spacing_pt", 28)))
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)
    paragraph.paragraph_format.first_line_indent = _first_line_indent(settings, style, role)
    _set_first_line_indent_chars(paragraph, settings, role)
    alignment = style.get("alignment", "left")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if alignment == "center" else WD_ALIGN_PARAGRAPH.LEFT


def _first_line_indent(settings: dict[str, Any], style: dict[str, Any], role: str):
    if role == "title":
        return Pt(0)
    chars = float(settings.get("paragraph", {}).get("first_line_indent_chars", 2))
    return Pt(float(style.get("size_pt", 16)) * chars)


def _set_first_line_indent_chars(paragraph, settings: dict[str, Any], role: str) -> None:
    ppr = paragraph._element.get_or_add_pPr()
    ind = ppr.ind
    if ind is None:
        ind = OxmlElement("w:ind")
        ppr.append(ind)
    if role == "title":
        ind.attrib.pop(qn("w:firstLineChars"), None)
        return
    chars = float(settings.get("paragraph", {}).get("first_line_indent_chars", 2))
    ind.set(qn("w:firstLineChars"), str(int(chars * 100)))


def _apply_run_fonts(paragraph, settings: dict[str, Any], role: str) -> None:
    style = settings["styles"].get(role, settings["styles"]["body"])
    if not paragraph.runs:
        paragraph.add_run(paragraph.text)

    for run in paragraph.runs:
        run.bold = bool(style.get("bold", False))
        run.italic = False
        run.underline = False
        run.font.name = style["font"]
        run.font.size = Pt(float(style["size_pt"]))
        _set_run_font_xml(run, style["font"], settings["styles"]["latin"]["font"])


def _set_run_font_xml(run, east_asia_font: str, latin_font: str) -> None:
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.rFonts
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:ascii"), latin_font)
    rfonts.set(qn("w:hAnsi"), latin_font)
    rfonts.set(qn("w:eastAsia"), east_asia_font)
    rfonts.set(qn("w:cs"), latin_font)


def _set_footer(footer, settings: dict[str, Any], parity: str) -> None:
    paragraph = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    paragraph.clear()
    alignment_key = "odd_alignment" if parity == "odd" else "even_alignment"
    alignment = settings["page_numbers"].get(alignment_key, "right")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.RIGHT if alignment == "right" else WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.space_before = Pt(0)
    paragraph.paragraph_format.space_after = Pt(0)

    dash = settings["page_numbers"].get("dash", "一")
    page_style = settings["styles"]["page_number"]
    run = paragraph.add_run(f"{dash} ")
    _style_footer_run(run, page_style)
    _add_page_field(paragraph, page_style)
    run = paragraph.add_run(f" {dash}")
    _style_footer_run(run, page_style)


def _style_footer_run(run, style: dict[str, Any]) -> None:
    run.font.name = style["font"]
    run.font.size = Pt(float(style["size_pt"]))
    run.bold = bool(style.get("bold", False))
    _set_run_font_xml(run, style["font"], style["font"])


def _add_page_field(paragraph, style: dict[str, Any]) -> None:
    begin_run = paragraph.add_run()
    _style_footer_run(begin_run, style)
    fld_char = OxmlElement("w:fldChar")
    fld_char.set(qn("w:fldCharType"), "begin")
    begin_run._r.append(fld_char)

    instr_run = paragraph.add_run()
    _style_footer_run(instr_run, style)
    instr_text = OxmlElement("w:instrText")
    instr_text.set(qn("xml:space"), "preserve")
    instr_text.text = " PAGE "
    instr_run._r.append(instr_text)

    separate_run = paragraph.add_run()
    _style_footer_run(separate_run, style)
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    separate_run._r.append(separate)

    text_run = paragraph.add_run("1")
    _style_footer_run(text_run, style)

    end_run = paragraph.add_run()
    _style_footer_run(end_run, style)
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    end_run._r.append(end)


def process_document(source: Path, output_dir: Path, settings: dict[str, Any]) -> Path:
    with tempfile.TemporaryDirectory() as temp_dir:
        working_source = source
        if source.suffix.lower() == ".doc":
            working_source = convert_doc_to_docx(source, Path(temp_dir))
        if working_source.suffix.lower() != ".docx":
            raise RuntimeError("仅支持 .docx 和 .doc 文件。")
        output_name = f"{source.stem}_formatted.docx"
        output = output_dir / output_name
        format_docx(working_source, output, settings)
        return output

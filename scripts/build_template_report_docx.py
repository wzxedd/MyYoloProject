from pathlib import Path
import re

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
MD_PATH = ROOT / "RDKX5_SEAL_SORTING_ROBOT_TEMPLATE_REPORT.md"
TEMPLATE_PATH = ROOT / "template.docx"
OUT_PATH = ROOT / "RDKX5_SEAL_SORTING_ROBOT_TEMPLATE_REPORT_WITH_IMAGES.docx"
DOC_NAME = "作品名称"


def clear_document(doc):
    body = doc._element.body
    sect_pr = None
    for child in list(body):
        if child.tag == qn("w:sectPr"):
            sect_pr = child
        body.remove(child)
    if sect_pr is not None:
        body.append(sect_pr)


def set_run_font(run, east="宋体", ascii_font="Times New Roman", size=None, bold=None, color=None):
    run.font.name = ascii_font
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), east)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color:
        run.font.color.rgb = RGBColor(*color)


def style_exists(doc, name):
    return any(s.name == name for s in doc.styles)


def add_inline(paragraph, text, bold=False, size=10.5, east="宋体"):
    pos = 0
    for match in re.finditer(r"`([^`]+)`", text):
        if match.start() > pos:
            run = paragraph.add_run(text[pos : match.start()])
            set_run_font(run, east=east, size=size, bold=bold)
        run = paragraph.add_run(match.group(1))
        set_run_font(run, east="等线", ascii_font="Consolas", size=max(size - 1, 8), bold=bold, color=(35, 35, 35))
        pos = match.end()
    if pos < len(text):
        run = paragraph.add_run(text[pos:])
        set_run_font(run, east=east, size=size, bold=bold)


def add_para(doc, text="", style="Normal", bold=False, size=10.5, align=None, east="宋体"):
    paragraph = doc.add_paragraph(style=style if style_exists(doc, style) else "Normal")
    if align is not None:
        paragraph.alignment = align
    if text:
        add_inline(paragraph, text, bold=bold, size=size, east=east)
    return paragraph


def add_caption(doc, text):
    paragraph = doc.add_paragraph(style="Normal")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run(text)
    set_run_font(run, east="宋体", size=9, color=(71, 85, 105))
    paragraph.paragraph_format.space_after = Pt(8)


def add_image(doc, alt, path_text):
    image_path = Path(path_text)
    if not image_path.is_absolute():
        image_path = MD_PATH.parent / image_path
    if not image_path.exists():
        paragraph = add_para(doc, f"[图片缺失：{path_text}]", size=10.5)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        return
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.add_run().add_picture(str(image_path), width=Cm(15.5))
    add_caption(doc, alt)


def add_cell_border(cell):
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right"):
        tag = "w:" + edge
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "4")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "808080")


def shade_cell(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell(cell, text, header=False):
    cell.text = ""
    paragraph = cell.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if header else WD_ALIGN_PARAGRAPH.LEFT
    run = paragraph.add_run(text)
    set_run_font(run, size=9.5, bold=header)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    add_cell_border(cell)
    if header:
        shade_cell(cell, "E8EEF7")


def add_table(doc, rows):
    split_rows = [[c.strip() for c in row.strip().strip("|").split("|")] for row in rows]
    if len(split_rows) >= 2 and all(re.fullmatch(r"[:\- ]+", c or "-") for c in split_rows[1]):
        split_rows.pop(1)
    cols = max(len(row) for row in split_rows)
    table = doc.add_table(rows=len(split_rows), cols=cols)
    if style_exists(doc, "Table Grid"):
        table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for i, row in enumerate(split_rows):
        for j in range(cols):
            set_cell(table.cell(i, j), row[j] if j < len(row) else "", header=(i == 0))
    doc.add_paragraph()


def add_code(doc, code_lines):
    for line in code_lines:
        paragraph = doc.add_paragraph(style="Normal")
        paragraph.paragraph_format.left_indent = Pt(18)
        paragraph.paragraph_format.space_after = Pt(0)
        run = paragraph.add_run(line if line else " ")
        set_run_font(run, east="等线", ascii_font="Consolas", size=8.5, color=(60, 60, 60))
    doc.add_paragraph()


def add_heading(doc, level, text):
    if level == 1:
        return
    if level == 2:
        paragraph = add_para(doc, text, style="Normal", bold=True, size=14, align=WD_ALIGN_PARAGRAPH.CENTER, east="黑体")
        paragraph.paragraph_format.space_before = Pt(12)
        paragraph.paragraph_format.space_after = Pt(8)
    elif level == 3:
        paragraph = add_para(doc, text, style="List Paragraph", bold=True, size=12, east="黑体")
        paragraph.paragraph_format.space_before = Pt(8)
        paragraph.paragraph_format.space_after = Pt(4)
    else:
        paragraph = add_para(doc, text, style="Normal", bold=True, size=11, east="黑体")
        paragraph.paragraph_format.space_before = Pt(6)


def build():
    markdown = MD_PATH.read_text(encoding="utf-8")
    lines = markdown.splitlines()
    title = lines[0].lstrip("# ").strip()

    doc = Document(TEMPLATE_PATH)
    clear_document(doc)
    paragraph = add_para(doc, DOC_NAME, style="Heading 2", bold=True, size=14, align=WD_ALIGN_PARAGRAPH.CENTER, east="黑体")
    paragraph.paragraph_format.space_after = Pt(10)
    paragraph = add_para(doc, title, style="Normal", bold=True, size=16, align=WD_ALIGN_PARAGRAPH.CENTER, east="黑体")
    paragraph.paragraph_format.space_after = Pt(18)

    in_code = False
    code_buf = []
    table_buf = []

    def flush_table():
        if table_buf:
            add_table(doc, table_buf)
            table_buf.clear()

    def flush_code():
        if code_buf:
            add_code(doc, code_buf)
            code_buf.clear()

    for raw in lines[1:]:
        line = raw.rstrip()
        if line.startswith("```"):
            if in_code:
                flush_code()
                in_code = False
            else:
                flush_table()
                in_code = True
            continue
        if in_code:
            code_buf.append(line)
            continue
        if not line.strip():
            flush_table()
            continue
        if line.lstrip().startswith("|") and "|" in line.strip()[1:]:
            table_buf.append(line)
            continue
        flush_table()

        image_match = re.match(r"^!\[([^\]]*)\]\(([^)]+)\)$", line.strip())
        if image_match:
            add_image(doc, image_match.group(1), image_match.group(2))
        elif line.startswith("#### "):
            add_heading(doc, 4, line[5:].strip())
        elif line.startswith("### "):
            add_heading(doc, 3, line[4:].strip())
        elif line.startswith("## "):
            add_heading(doc, 2, line[3:].strip())
        elif re.match(r"^\d+\.\s+", line):
            text = re.sub(r"^\d+\.\s+", "", line)
            paragraph = doc.add_paragraph(style="List Paragraph" if style_exists(doc, "List Paragraph") else "Normal")
            add_inline(paragraph, text, size=10.5)
        elif line.startswith("- "):
            paragraph = doc.add_paragraph(style="List Paragraph" if style_exists(doc, "List Paragraph") else "Normal")
            add_inline(paragraph, line[2:], size=10.5)
        else:
            paragraph = add_para(doc, line, style="Normal", size=10.5)
            paragraph.paragraph_format.first_line_indent = Pt(21)
            paragraph.paragraph_format.line_spacing = 1.25

    flush_table()
    flush_code()
    doc.core_properties.title = title
    doc.save(OUT_PATH)

    check = Document(OUT_PATH)
    image_rels = [rel for rel in check.part.rels.values() if "image" in rel.reltype]
    print(f"generated={OUT_PATH}")
    print(f"paragraphs={len(check.paragraphs)}")
    print(f"tables={len(check.tables)}")
    print(f"images={len(image_rels)}")


if __name__ == "__main__":
    build()

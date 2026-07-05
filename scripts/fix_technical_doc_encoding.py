from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "tmp" / "doc_update" / "source.docx"
OUT = ROOT / "tmp" / "doc_fix" / "fixed.docx"


def u(s: str) -> str:
    return s.encode("ascii").decode("unicode_escape")


TEXT = {
    "h34": u(
        "3.4 \\u6a21\\u578b\\u7ee7\\u7eed\\u8bad\\u7ec3\\u4e0e AI "
        "\\u8fb9\\u7f18\\u878d\\u5408\\u7b97\\u6cd5\\u66f4\\u65b0"
    ),
    "intro": u(
        "\\u5728\\u539f\\u6709 YOLOv8 \\u5bc6\\u5c01\\u5708\\u68c0\\u6d4b\\u4e0e RDK X5 "
        "\\u8fb9\\u7f18\\u90e8\\u7f72\\u57fa\\u7840\\u4e0a\\uff0c\\u672c\\u6b21\\u5bf9"
        "\\u8bad\\u7ec3\\u6a21\\u578b\\u548c\\u677f\\u7aef\\u51b3\\u7b56\\u94fe\\u8def"
        "\\u8fdb\\u884c\\u4e86\\u66f4\\u65b0\\u3002\\u6a21\\u578b\\u90e8\\u5206"
        "\\u91c7\\u7528\\u5df2\\u6709 best.pt \\u6743\\u91cd\\u7ee7\\u7eed\\u5fae"
        "\\u8c03\\uff0c\\u4f7f\\u7528\\u9879\\u76ee\\u5185 dataset_finetune.yaml "
        "\\u6570\\u636e\\u914d\\u7f6e\\u8fdb\\u884c 50 \\u8f6e GPU \\u8bad\\u7ec3"
        "\\uff0c\\u751f\\u6210\\u65b0\\u7684 PyTorch \\u6743\\u91cd\\u4e0e ONNX "
        "\\u6a21\\u578b\\uff1b\\u7b97\\u6cd5\\u90e8\\u5206\\u65b0\\u589e AI "
        "\\u8fb9\\u7f18\\u878d\\u5408\\u51b3\\u7b56\\u6a21\\u5757\\uff0c\\u5c06"
        "\\u89c6\\u89c9\\u68c0\\u6d4b\\u7ed3\\u679c\\u3001\\u8ddf\\u8e2a\\u7a33"
        "\\u5b9a\\u6027\\u3001\\u89e6\\u53d1\\u7ebf\\u4f4d\\u7f6e\\u548c"
        "\\u5149\\u7535\\u4f20\\u611f\\u5668\\u95e8\\u63a7\\u72b6\\u6001"
        "\\u8fdb\\u884c\\u7efc\\u5408\\u8bc4\\u5206\\uff0c\\u4f7f\\u5206\\u62e3"
        "\\u89e6\\u53d1\\u4ece\\u5355\\u4e00\\u9608\\u503c\\u5224\\u65ad\\u5347"
        "\\u7ea7\\u4e3a\\u591a\\u6e90\\u4fe1\\u606f\\u878d\\u5408\\u5224\\u65ad\\u3002"
    ),
    "h341": u("3.4.1 \\u6a21\\u578b\\u7ee7\\u7eed\\u8bad\\u7ec3\\u7ed3\\u679c"),
    "train": u(
        "\\u672c\\u6b21\\u7ee7\\u7eed\\u8bad\\u7ec3\\u4f7f\\u7528 RTX 4060 Laptop GPU "
        "\\u73af\\u5883\\u5b8c\\u6210\\uff0c\\u8bad\\u7ec3\\u96c6 48 \\u5f20\\u3001"
        "\\u9a8c\\u8bc1\\u96c6 12 \\u5f20\\uff0c\\u6807\\u7b7e\\u6587\\u4ef6"
        "\\u4e0e\\u56fe\\u50cf\\u6587\\u4ef6\\u4e00\\u4e00\\u5bf9\\u5e94\\uff0c"
        "\\u7c7b\\u522b\\u7f16\\u53f7\\u5747\\u5904\\u4e8e 0 \\u81f3 2 \\u7684"
        "\\u6709\\u6548\\u8303\\u56f4\\u5185\\u3002\\u7ee7\\u7eed\\u8bad\\u7ec3"
        "\\u540e\\u751f\\u6210\\u7684\\u6a21\\u578b\\u6587\\u4ef6\\u5305\\u62ec best.pt "
        "\\u4e0e best.onnx\\uff0c\\u53ef\\u7528\\u4e8e\\u540e\\u7eed\\u666e\\u901a ONNX "
        "\\u63a8\\u7406\\u9a8c\\u8bc1\\uff1b\\u82e5\\u7ee7\\u7eed\\u90e8\\u7f72"
        "\\u5230 RDK X5 BPU\\uff0c\\u8fd8\\u9700\\u6309\\u7167\\u677f\\u7aef"
        "\\u5de5\\u5177\\u94fe\\u5bfc\\u51fa RDK \\u53cb\\u597d\\u7684\\u591a"
        "\\u8f93\\u51fa ONNX \\u5e76\\u901a\\u8fc7 hb_mapper \\u91cf\\u5316\\u751f\\u6210 .bin \\u6587\\u4ef6\\u3002"
    ),
    "h342": u("3.4.2 AI \\u8fb9\\u7f18\\u878d\\u5408\\u7b97\\u6cd5\\u8bbe\\u8ba1"),
    "fusion": u(
        "AI \\u8fb9\\u7f18\\u878d\\u5408\\u7b97\\u6cd5\\u8fd0\\u884c\\u5728"
        "\\u4e3b\\u63a7\\u5faa\\u73af\\u5185\\u90e8\\uff0c\\u4e0d\\u4f9d\\u8d56"
        "\\u4e91\\u7aef\\u8ba1\\u7b97\\u3002\\u7b97\\u6cd5\\u4ee5\\u6bcf\\u4e00"
        "\\u5e27\\u7684\\u8ddf\\u8e2a\\u76ee\\u6807\\u4e3a\\u5355\\u4f4d\\uff0c"
        "\\u7efc\\u5408 YOLO \\u68c0\\u6d4b\\u7f6e\\u4fe1\\u5ea6\\u3001\\u76ee"
        "\\u6807\\u8fde\\u7eed\\u8ddf\\u8e2a\\u5e27\\u6570\\u3001\\u76ee\\u6807"
        "\\u4e2d\\u5fc3\\u8d8a\\u8fc7\\u89e6\\u53d1\\u7ebf\\u540e\\u7684"
        "\\u8ddd\\u79bb\\u3001\\u5149\\u7535\\u4f20\\u611f\\u5668\\u95e8\\u63a7"
        "\\u72b6\\u6001\\u56db\\u7c7b\\u4fe1\\u606f\\uff0c\\u8ba1\\u7b97\\u878d"
        "\\u5408\\u5206\\u6570\\u3002\\u5f53\\u76ee\\u6807\\u5df2\\u7ecf\\u8d8a"
        "\\u8fc7\\u89e6\\u53d1\\u7ebf\\u3001\\u8ddf\\u8e2a\\u8fbe\\u5230\\u6700"
        "\\u5c0f\\u7a33\\u5b9a\\u5e27\\u6570\\u3001\\u4f20\\u611f\\u5668"
        "\\u95e8\\u63a7\\u6253\\u5f00\\u4e14\\u878d\\u5408\\u5206\\u6570"
        "\\u9ad8\\u4e8e\\u9608\\u503c\\u65f6\\uff0c\\u7cfb\\u7edf\\u624d"
        "\\u5411\\u6267\\u884c\\u673a\\u6784\\u53d1\\u9001\\u5206\\u62e3\\u6307"
        "\\u4ee4\\u3002\\u8be5\\u8bbe\\u8ba1\\u53ef\\u4ee5\\u964d\\u4f4e"
        "\\u5355\\u5e27\\u8bef\\u68c0\\u9020\\u6210\\u7684\\u8bef\\u89e6\\u53d1"
        "\\uff0c\\u4e5f\\u80fd\\u5728\\u4f20\\u9001\\u5e26\\u8fd0\\u52a8"
        "\\u548c\\u4f20\\u611f\\u5668\\u5ef6\\u8fdf\\u5b58\\u5728\\u7684"
        "\\u60c5\\u51b5\\u4e0b\\u63d0\\u9ad8\\u89e6\\u53d1\\u65f6\\u5e8f\\u7a33\\u5b9a\\u6027\\u3002"
    ),
    "h343": u("3.4.3 \\u4e3b\\u63a7\\u94fe\\u8def\\u63a5\\u5165\\u65b9\\u5f0f"),
    "wire": u(
        "\\u9879\\u76ee\\u65b0\\u589e utils/edge_fusion.py \\u6587\\u4ef6\\uff0c"
        "\\u5e76\\u5728 main_control.py \\u7684\\u8ddf\\u8e2a\\u7ed3\\u679c"
        "\\u66f4\\u65b0\\u4e4b\\u540e\\u8c03\\u7528\\u878d\\u5408\\u5f15\\u64ce"
        "\\u3002\\u6267\\u884c\\u547d\\u4ee4\\u4e2d\\u53ef\\u901a\\u8fc7 fusion "
        "\\u53c2\\u6570\\u8c03\\u8282\\u73b0\\u573a\\u7b56\\u7565\\uff1a"
        "fusion-mode \\u7528\\u4e8e\\u542f\\u505c\\u878d\\u5408\\u7b97\\u6cd5\\uff0c"
        "fusion-threshold \\u7528\\u4e8e\\u8bbe\\u7f6e\\u89e6\\u53d1\\u9608\\u503c\\uff0c"
        "fusion-min-track-hits \\u7528\\u4e8e\\u8bbe\\u7f6e\\u76ee\\u6807"
        "\\u6700\\u5c11\\u7a33\\u5b9a\\u5e27\\u6570\\uff0cfusion-trigger-band "
        "\\u7528\\u4e8e\\u8bbe\\u7f6e\\u89e6\\u53d1\\u7ebf\\u540e\\u7684"
        "\\u8bc4\\u5206\\u5e26\\u5bbd\\u3002\\u7cfb\\u7edf\\u8f93\\u51fa\\u7684"
        "\\u6293\\u53d6 JSON \\u4e2d\\u65b0\\u589e edge_fusion \\u5b57\\u6bb5\\uff0c"
        "\\u8bb0\\u5f55\\u878d\\u5408\\u5206\\u6570\\u3001\\u9608\\u503c\\u3001"
        "\\u7a33\\u5b9a\\u5e27\\u6570\\u3001\\u68c0\\u6d4b\\u5206\\u6570\\u3001"
        "\\u4f20\\u611f\\u5668\\u72b6\\u6001\\u3001\\u89e6\\u53d1\\u7ebf\\u72b6"
        "\\u6001\\u548c\\u901a\\u8fc7\\u6216\\u62d2\\u7edd\\u539f\\u56e0\\uff0c"
        "\\u4fbf\\u4e8e\\u73b0\\u573a\\u8c03\\u8bd5\\u548c\\u8ffd\\u6eaf\\u3002"
    ),
    "h344": u("3.4.4 \\u9a8c\\u8bc1\\u60c5\\u51b5"),
    "verify": u(
        "\\u66f4\\u65b0\\u540e\\u7684\\u4ee3\\u7801\\u5df2\\u5b8c\\u6210"
        "\\u8bed\\u6cd5\\u68c0\\u67e5\\u548c\\u65e0\\u6444\\u50cf\\u5934"
        "\\u6a21\\u62df\\u9a8c\\u8bc1\\u3002\\u6a21\\u62df\\u6a21\\u5f0f"
        "\\u4e0b\\u7cfb\\u7edf\\u80fd\\u591f\\u751f\\u6210\\u5e26 edge_fusion "
        "\\u5b57\\u6bb5\\u7684\\u5206\\u62e3\\u6307\\u4ee4\\uff0c\\u878d\\u5408"
        "\\u7ed3\\u679c\\u663e\\u793a allow\\u3001score\\u3001threshold\\u3001"
        "track_hits\\u3001sensor_gate \\u548c reason \\u7b49\\u5173\\u952e\\u4fe1"
        "\\u606f\\uff0c\\u8bf4\\u660e\\u878d\\u5408\\u7b97\\u6cd5\\u5df2\\u7ecf"
        "\\u63a5\\u5165\\u68c0\\u6d4b\\u3001\\u8ddf\\u8e2a\\u3001\\u4f20\\u611f"
        "\\u5668\\u95e8\\u63a7\\u548c\\u6267\\u884c\\u8f93\\u51fa\\u94fe\\u8def\\u3002"
    ),
}


def set_run_font(run, size=10.5, bold=False, color=None, east_asia="SimSun", ascii_font="Calibri"):
    run.font.name = ascii_font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    run._element.rPr.rFonts.set(qn("w:ascii"), ascii_font)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), ascii_font)
    run.font.size = Pt(size)
    run.bold = bold
    if color:
        run.font.color.rgb = RGBColor.from_string(color)


def insert_paragraph_before(anchor, text="", kind="body"):
    new_p = OxmlElement("w:p")
    anchor._p.addprevious(new_p)
    p = anchor._parent.add_paragraph()
    p._p = new_p
    p._element = new_p
    if kind == "h2":
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(6)
        r = p.add_run(text)
        set_run_font(r, size=14, bold=True, color="1F3864", east_asia="Microsoft YaHei")
    elif kind == "h3":
        p.paragraph_format.space_before = Pt(8)
        p.paragraph_format.space_after = Pt(5)
        r = p.add_run(text)
        set_run_font(r, size=12, bold=True, color="2E75B6", east_asia="Microsoft YaHei")
    elif kind == "bullet":
        p.paragraph_format.left_indent = Pt(24)
        p.paragraph_format.first_line_indent = Pt(-12)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run("* " + text)
        set_run_font(r)
    else:
        p.paragraph_format.first_line_indent = Pt(21)
        p.paragraph_format.line_spacing = 1.25
        p.paragraph_format.space_after = Pt(5)
        r = p.add_run(text)
        set_run_font(r)
    return p


def add_doc_table(doc, rows, cols):
    try:
        return doc.add_table(rows=rows, cols=cols)
    except TypeError:
        return doc.add_table(rows=rows, cols=cols, width=Inches(6.3))


def insert_table_before(anchor, headers, rows):
    doc = anchor._parent
    table = add_doc_table(doc, 1, len(headers))
    try:
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = "Table Grid"
    except Exception:
        pass
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = ""
        r = cell.paragraphs[0].add_run(header)
        set_run_font(r, size=9.5, bold=True, color="FFFFFF", east_asia="Microsoft YaHei")
        try:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        except Exception:
            pass
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "1F3864")
        cell._tc.get_or_add_tcPr().append(shd)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            cells[i].text = ""
            r = cells[i].paragraphs[0].add_run(str(value))
            set_run_font(r, size=9)
    anchor._p.addprevious(table._tbl)


def find_anchor(doc):
    for p in doc.paragraphs:
        if u("\\u7b2c\\u56db\\u90e8\\u5206") in p.text or p.text.strip() == u("\\u603b\\u7ed3"):
            return p
    return doc.paragraphs[-1]


def main():
    doc = Document(str(SRC))
    anchor = find_anchor(doc)

    insert_paragraph_before(anchor, TEXT["h34"], "h2")
    insert_paragraph_before(anchor, TEXT["intro"])
    insert_paragraph_before(anchor, TEXT["h341"], "h3")
    insert_paragraph_before(anchor, TEXT["train"])
    insert_table_before(
        anchor,
        [u("\\u9879\\u76ee"), u("\\u7ed3\\u679c")],
        [
            [u("\\u8bad\\u7ec3\\u8f6e\\u6570"), "50 epochs"],
            ["Precision", "0.988"],
            ["Recall", "0.889"],
            ["mAP50", "0.885"],
            ["mAP50-95", "0.885"],
            [u("\\u65b0\\u6743\\u91cd\\u6587\\u4ef6"), "runs/seal_yolov8n_finetune_20260705/weights/best.pt"],
            [u("\\u65b0 ONNX \\u6587\\u4ef6"), "runs/seal_yolov8n_finetune_20260705/weights/best.onnx"],
        ],
    )
    insert_paragraph_before(anchor, TEXT["h342"], "h3")
    insert_paragraph_before(anchor, TEXT["fusion"])
    insert_table_before(
        anchor,
        [u("\\u878d\\u5408\\u56e0\\u5b50"), u("\\u542b\\u4e49"), u("\\u9ed8\\u8ba4\\u6743\\u91cd")],
        [
            [u("\\u68c0\\u6d4b\\u7f6e\\u4fe1\\u5ea6"), u("YOLO \\u8f93\\u51fa\\u76ee\\u6807\\u7f6e\\u4fe1\\u5ea6"), "0.55"],
            [u("\\u8ddf\\u8e2a\\u7a33\\u5b9a\\u6027"), u("\\u540c\\u4e00\\u76ee\\u6807\\u8fde\\u7eed\\u88ab\\u8ddf\\u8e2a\\u7684\\u5e27\\u6570"), "0.20"],
            [u("\\u89e6\\u53d1\\u7ebf\\u8ddd\\u79bb"), u("\\u76ee\\u6807\\u4e2d\\u5fc3\\u8d8a\\u8fc7\\u89e6\\u53d1\\u7ebf\\u540e\\u7684\\u5f52\\u4e00\\u5316\\u8ddd\\u79bb"), "0.15"],
            [u("\\u4f20\\u611f\\u5668\\u95e8\\u63a7"), u("E3Z-D62 \\u5149\\u7535\\u4f20\\u611f\\u5668\\u53ca\\u4fdd\\u6301\\u65f6\\u95f4\\u5f62\\u6210\\u7684\\u5230\\u4f4d\\u8bb8\\u53ef\\u4fe1\\u53f7"), "0.10"],
        ],
    )
    insert_paragraph_before(anchor, TEXT["h343"], "h3")
    insert_paragraph_before(anchor, TEXT["wire"])
    insert_paragraph_before(anchor, u("\\u65b0\\u589e\\u7b97\\u6cd5\\u6587\\u4ef6\\uff1autils/edge_fusion.py"), "bullet")
    insert_paragraph_before(anchor, u("\\u4e3b\\u63a7\\u63a5\\u5165\\u6587\\u4ef6\\uff1amain_control.py"), "bullet")
    insert_paragraph_before(anchor, u("\\u63a8\\u8350\\u521d\\u59cb\\u53c2\\u6570\\uff1a--fusion-threshold 0.65 --fusion-min-track-hits 2 --fusion-trigger-band 0.20"), "bullet")
    insert_paragraph_before(anchor, u("\\u82e5\\u73b0\\u573a\\u6f0f\\u6293\\uff0c\\u53ef\\u5c06\\u878d\\u5408\\u9608\\u503c\\u964d\\u81f3 0.55\\uff1b\\u82e5\\u73b0\\u573a\\u8bef\\u6293\\uff0c\\u53ef\\u5c06\\u878d\\u5408\\u9608\\u503c\\u5347\\u81f3 0.75\\u3002"), "bullet")
    insert_paragraph_before(anchor, TEXT["h344"], "h3")
    insert_paragraph_before(anchor, TEXT["verify"])
    insert_table_before(
        anchor,
        [u("\\u9a8c\\u8bc1\\u9879"), u("\\u7ed3\\u8bba")],
        [
            [u("\\u8bed\\u6cd5\\u68c0\\u67e5"), u("utils/edge_fusion.py \\u4e0e main_control.py \\u5747\\u901a\\u8fc7 py_compile")],
            [u("\\u6a21\\u62df\\u68c0\\u6d4b"), u("simulate-detections \\u6a21\\u5f0f\\u53ef\\u6b63\\u5e38\\u89e6\\u53d1\\u5206\\u62e3\\u52a8\\u4f5c")],
            [u("\\u8f93\\u51fa\\u5b57\\u6bb5"), u("\\u6293\\u53d6\\u547d\\u4ee4\\u5df2\\u5305\\u542b edge_fusion \\u53ef\\u8ffd\\u6eaf\\u4fe1\\u606f")],
            [u("\\u517c\\u5bb9\\u6027"), u("\\u901a\\u8fc7 --fusion-mode off \\u53ef\\u4e34\\u65f6\\u5173\\u95ed\\u878d\\u5408\\uff0c\\u4fdd\\u7559\\u539f\\u89e6\\u53d1\\u884c\\u4e3a")],
        ],
    )

    OUT.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUT))


if __name__ == "__main__":
    main()

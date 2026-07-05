from __future__ import annotations

from datetime import datetime
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
OUT_DOCX = DOCS / "基于RDKX5和YOLOv8的密封圈实时分拣系统_技术报告_20260702.docx"
OUT_MD = DOCS / "基于RDKX5和YOLOv8的密封圈实时分拣系统_技术报告_20260702.md"


REPORT_DATE = "2026年7月2日"
TITLE = "基于RDK X5和YOLOv8的密封圈实时分拣系统技术报告"
SUBTITLE = "MIPI实况检测、ONNX/BIN双后端部署与光电门触发拍照模块"


def set_cell_shading(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_text(cell, text: str, bold: bool = False, color: str | None = None) -> None:
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run(text)
    r.bold = bold
    r.font.size = Pt(10)
    if color:
        r.font.color.rgb = RGBColor.from_string(color)
    set_run_font(r, east_asia="Microsoft YaHei", ascii_font="Calibri")
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER


def set_run_font(run, east_asia: str = "SimSun", ascii_font: str = "Calibri") -> None:
    run.font.name = ascii_font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    run._element.rPr.rFonts.set(qn("w:ascii"), ascii_font)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), ascii_font)


def add_page_number(paragraph) -> None:
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for text in ["第 ", "PAGE", " 页"]:
        run = paragraph.add_run()
        if text == "PAGE":
            fld_begin = OxmlElement("w:fldChar")
            fld_begin.set(qn("w:fldCharType"), "begin")
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = "PAGE"
            fld_sep = OxmlElement("w:fldChar")
            fld_sep.set(qn("w:fldCharType"), "separate")
            fld_end = OxmlElement("w:fldChar")
            fld_end.set(qn("w:fldCharType"), "end")
            run._r.append(fld_begin)
            run._r.append(instr)
            run._r.append(fld_sep)
            run._r.append(fld_end)
        else:
            run.text = text
        run.font.size = Pt(9)
        set_run_font(run)


def add_heading(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_heading(level=level)
    p.style = f"Heading {level}"
    r = p.add_run(text)
    r.bold = True
    set_run_font(r, east_asia="Microsoft YaHei", ascii_font="Calibri")
    if level == 1:
        r.font.size = Pt(18)
        r.font.color.rgb = RGBColor(31, 56, 100)
    elif level == 2:
        r.font.size = Pt(14)
        r.font.color.rgb = RGBColor(46, 117, 182)
    else:
        r.font.size = Pt(12)
        r.font.color.rgb = RGBColor(31, 56, 100)


def add_para(doc: Document, text: str, bold_prefix: str | None = None) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(22)
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_after = Pt(6)
    if bold_prefix and text.startswith(bold_prefix):
        r1 = p.add_run(bold_prefix)
        r1.bold = True
        set_run_font(r1, east_asia="Microsoft YaHei")
        r2 = p.add_run(text[len(bold_prefix) :])
        set_run_font(r2)
    else:
        r = p.add_run(text)
        set_run_font(r)


def add_bullets(doc: Document, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(item)
        set_run_font(r)


def add_numbered(doc: Document, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.paragraph_format.left_indent = Cm(0.8)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run(item)
        set_run_font(r)


def add_code(doc: Document, code: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.right_indent = Cm(0.3)
    p.paragraph_format.space_before = Pt(3)
    p.paragraph_format.space_after = Pt(6)
    for line in code.strip("\n").splitlines():
        r = p.add_run(line)
        r.font.name = "Consolas"
        r._element.rPr.rFonts.set(qn("w:eastAsia"), "Consolas")
        r.font.size = Pt(9)
        p.add_run("\n")


def add_table(doc: Document, headers: list[str], rows: list[list[str]], widths: list[float] | None = None) -> None:
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    for idx, header in enumerate(headers):
        set_cell_shading(table.rows[0].cells[idx], "1F4E79")
        set_cell_text(table.rows[0].cells[idx], header, bold=True, color="FFFFFF")
    for row in rows:
        cells = table.add_row().cells
        for idx, text in enumerate(row):
            set_cell_text(cells[idx], text)
            cells[idx].paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.LEFT
            if len(table.rows) % 2 == 1:
                set_cell_shading(cells[idx], "F4F7FB")
    if widths:
        for row in table.rows:
            for idx, width in enumerate(widths):
                row.cells[idx].width = Cm(width)
    doc.add_paragraph()


def add_picture_if_exists(doc: Document, path: Path, caption: str, width_cm: float = 14.5) -> None:
    if not path.exists():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run()
    run.add_picture(str(path), width=Cm(width_cm))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption)
    r.italic = True
    r.font.size = Pt(9)
    r.font.color.rgb = RGBColor(102, 102, 102)
    set_run_font(r)


def build_docx() -> None:
    DOCS.mkdir(exist_ok=True)
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.4)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.6)
    section.right_margin = Cm(2.3)

    styles = doc.styles
    styles["Normal"].font.size = Pt(10.5)
    styles["Normal"].font.name = "Calibri"
    styles["Normal"]._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
    styles["Normal"].paragraph_format.line_spacing = 1.25
    styles["Normal"].paragraph_format.space_after = Pt(6)

    for level, size, color in [(1, 18, "1F3864"), (2, 14, "2E75B6"), (3, 12, "1F3864")]:
        st = styles[f"Heading {level}"]
        st.font.name = "Calibri"
        st._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = RGBColor.from_string(color)
        st.paragraph_format.space_before = Pt(16 if level == 1 else 10)
        st.paragraph_format.space_after = Pt(6)

    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hr = header.add_run("RDK X5 YOLOv8 密封圈实时分拣系统技术报告")
    hr.font.size = Pt(9)
    hr.font.color.rgb = RGBColor(102, 102, 102)
    set_run_font(hr, east_asia="Microsoft YaHei")
    add_page_number(section.footer.paragraphs[0])

    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    title_p.paragraph_format.space_before = Pt(90)
    title_p.paragraph_format.space_after = Pt(12)
    tr = title_p.add_run(TITLE)
    tr.bold = True
    tr.font.size = Pt(24)
    tr.font.color.rgb = RGBColor(31, 56, 100)
    set_run_font(tr, east_asia="Microsoft YaHei")

    sub_p = doc.add_paragraph()
    sub_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sr = sub_p.add_run(SUBTITLE)
    sr.font.size = Pt(14)
    sr.font.color.rgb = RGBColor(68, 114, 196)
    set_run_font(sr, east_asia="Microsoft YaHei")

    meta = [
        ["项目平台", "地瓜机器人 RDK X5"],
        ["算法模型", "YOLOv8；ONNX 实况后端 + RDK X5 BPU .bin 后端"],
        ["检测对象", "密封圈 black_seal / defect / seal 三类"],
        ["采集方式", "IMX219 MIPI 摄像头，输出 640×480 实时画面"],
        ["报告日期", REPORT_DATE],
    ]
    doc.add_paragraph()
    add_table(doc, ["项目", "内容"], meta, [4.0, 11.0])
    doc.add_page_break()

    add_heading(doc, "摘要", 1)
    add_para(
        doc,
        "本项目面向密封圈自动分拣场景，在 RDK X5 板端部署 YOLOv8 目标检测模型，实现对黑色密封圈、缺陷密封圈和合格密封圈的实时识别、分拣路线判断、网页监测和触发式拍照留存。系统以 MIPI 摄像头作为在线图像源，提供 HTTP 网页界面、MJPEG 实时视频流、原始快照、状态 API 和 TCP JSON 输出接口，便于对接执行机构、PLC 或上位机。"
    )
    add_para(
        doc,
        "在模型部署上，系统支持 ONNX 与 RDK X5 BPU .bin 双后端切换。ONNX 后端检测置信度稳定，适合演示和准确性验证；.bin 后端可利用 BPU 提升实时帧率，但当前量化转换后置信度偏低，已通过临时低阈值运行验证链路，后续需要重新校准量化数据和转换配置以改善部署精度。"
    )
    add_para(
        doc,
        "在原有实时检测代码基础上，已加入光电门触发模块：当光电门检测到密封圈进入拍照区域时，系统按设定边沿、延时、防抖和冷却时间执行一次抓拍、推理、分拣决策，并保存原图和带检测框结果图。该模块已完成本地代码集成，真实生产环境还需根据现场 GPIO 编号、电平制式和隔离电路进行板端联调。"
    )

    add_heading(doc, "1 项目背景与目标", 1)
    add_para(
        doc,
        "密封圈在装配和包装前需要区分颜色、外观缺陷与合格件。人工分拣容易受疲劳、光照和经验影响，且难以形成完整的检测记录。本项目希望用低功耗边缘计算板卡完成视觉识别和在线分拣，降低对外部电脑的依赖。"
    )
    add_bullets(
        doc,
        [
            "实现三类密封圈识别：black_seal、defect、seal。",
            "形成清晰分拣路线：黑色密封圈进入 A 路，缺陷件进入 NG 路，合格密封圈进入 B 路。",
            "支持 RDK Studio 板端工程运行，具备桌面一键打开实时监测的能力。",
            "支持 ONNX 与 BPU .bin 模型切换，兼顾准确性演示和边缘加速部署。",
            "新增光电门触发拍照逻辑，使检测动作与物料到位信号同步，减少无效推理。"
        ],
    )

    add_heading(doc, "2 系统总体架构", 1)
    add_para(
        doc,
        "系统由图像采集层、模型推理层、分拣决策层、监测展示层和外部控制接口五部分组成。图像采集层使用 RDK X5 MIPI 接口读取 IMX219 摄像头画面；推理层根据配置选择 ONNX Runtime 或 BPU .bin 后端；分拣层按照类别映射输出 A、NG、B 三路结果；监测层通过 8090 端口提供网页和 MJPEG 视频流；外部接口可通过 TCP JSON 或后续 GPIO/串口模块驱动执行机构。"
    )
    add_table(
        doc,
        ["层级", "主要模块", "说明"],
        [
            ["图像采集", "camera_rdk_mipi.py / MIPI 参数", "读取 IMX219 MIPI 实时画面，当前输出 640×480。"],
            ["推理检测", "vision_grasp_service.py", "统一封装 ONNX 与 BPU .bin 后端，输出类别、置信度和目标框。"],
            ["分拣决策", "SORT_RULES", "black_seal→A，defect→NG，seal→B。"],
            ["实时监测", "HTTP 8090 服务", "提供网页、MJPEG 流、原始快照和状态 API。"],
            ["触发拍照", "PhotoTriggerGate", "支持 sim/file/sysfs/gpiod 等输入方式，触发后抓拍并保存结果。"],
            ["板端启动", "rdk_realtime_monitor.sh", "桌面脚本启动实时监测，可通过环境变量切换模型与触发方式。"],
        ],
        [3.0, 5.0, 7.2],
    )

    add_heading(doc, "3 硬件与运行环境", 1)
    add_table(
        doc,
        ["项目", "配置/路径", "说明"],
        [
            ["边缘计算平台", "RDK X5", "承担相机采集、模型推理、网页服务和分拣输出。"],
            ["开发环境", "RDK Studio", "工程路径使用 /userdata/rdkstudio/projects/studio-default-project/MyYoloProject。"],
            ["摄像头", "IMX219 MIPI", "已验证 sensor 为 imx219-1920x1080-30fps。"],
            ["MIPI 参数", "pipe-id=1, channel=2, video-index=-1", "传感器 1920×1080，服务输出 640×480。"],
            ["板端网页", "http://板端IP:8090/", "常用 IP 包括 192.168.128.10 和 192.168.1.58。"],
            ["桌面脚本", "/home/sunrise/Desktop/rdk_realtime_monitor.sh", "普通桌面用户可调用 root 权限脚本启动监测。"],
        ],
        [3.0, 6.2, 6.0],
    )
    add_picture_if_exists(doc, ROOT / "rdk_mipi_snapshot_latest.jpg", "图1 MIPI 摄像头板端实时采集画面", 12.5)

    add_heading(doc, "4 数据集与模型训练", 1)
    add_para(
        doc,
        "当前重新上传后的数据集已整理为 YOLO 格式，类别文件 classes.txt 中包含 black_seal、defect、seal 三个类别。工程内 dataset/images/train 共 48 张训练图，dataset/images/val 共 12 张验证图，对应标签目录也分别为 48 和 12 个标签文件。"
    )
    add_table(
        doc,
        ["数据项", "数量/内容"],
        [
            ["训练图像", "48 张"],
            ["验证图像", "12 张"],
            ["训练标签", "48 个"],
            ["验证标签", "12 个"],
            ["类别 0", "black_seal"],
            ["类别 1", "defect"],
            ["类别 2", "seal"],
        ],
        [5.0, 9.0],
    )
    add_para(
        doc,
        "模型训练采用 YOLOv8 系列检测网络，训练输出目录为 runs/seal_yolov8n_split。该目录包含 best.onnx、训练曲线、混淆矩阵和验证集预测图，可作为报告与答辩展示材料。"
    )
    add_picture_if_exists(doc, ROOT / "runs/seal_yolov8n_split/results.png", "图2 YOLOv8 训练过程指标曲线", 14.5)
    add_picture_if_exists(doc, ROOT / "runs/seal_yolov8n_split/confusion_matrix.png", "图3 验证集混淆矩阵", 11.5)
    add_picture_if_exists(doc, ROOT / "runs/seal_yolov8n_split/val_batch1_pred.jpg", "图4 验证集预测效果示例", 13.0)

    add_heading(doc, "5 ONNX 与 BIN 双后端部署", 1)
    add_para(
        doc,
        "系统通过 --backend 参数或 BACKEND 环境变量切换推理后端。当 BACKEND=onnx 时，加载 runs/seal_yolov8n_split/weights/best.onnx；当 BACKEND=bpu 时，加载 dist/rdkx5_deploy/config/mifengq_best_rdkx5.bin。桌面实时监测脚本已经把两种模式封装为同一入口，便于演示时快速切换。"
    )
    add_table(
        doc,
        ["后端", "模型文件", "阈值", "板端表现", "适用场景"],
        [
            ["ONNX", "runs/seal_yolov8n_split/weights/best.onnx", "0.25", "置信度高，实测可达到约 0.97；速度约 0.7-1.5 FPS。", "准确性演示、模型效果验证、离线对比。"],
            ["BPU .bin", "dist/rdkx5_deploy/config/mifengq_best_rdkx5.bin", "0.01", "速度约 8 FPS；当前置信度约 0.0199，说明量化后精度存在损失。", "边缘加速链路验证、后续优化后的生产部署。"],
        ],
        [2.2, 5.2, 1.6, 4.0, 4.0],
    )
    add_para(
        doc,
        "当前 .bin 模型的输入为 (1,3,640,640) float32 NCHW，输出为 (1,7,8400,1) float32 单输出形式。custom_workconfig.json 已按单输出链路调整 output_count=1 和 output_order=[0]。需要注意的是，.bin 链路能够运行并输出目标，但置信度明显低于 ONNX，说明量化校准集、预处理配置或导出/转换流程仍需进一步优化。"
    )
    add_code(
        doc,
        """
# ONNX 实况分拣
BACKEND=onnx /home/sunrise/Desktop/rdk_realtime_monitor.sh

# BPU .bin 实况分拣
BACKEND=bpu /home/sunrise/Desktop/rdk_realtime_monitor.sh
""",
    )
    add_picture_if_exists(doc, ROOT / "rdk_current_with_object.jpg", "图5 ONNX 后端板端实况检测示例", 12.5)
    add_picture_if_exists(doc, ROOT / "rdk_bin_precise_conf010.jpg", "图6 BPU .bin 后端低阈值检测示例", 12.5)

    add_heading(doc, "6 实时监测服务与视频流格式", 1)
    add_para(
        doc,
        "板端实时监测服务运行在 8090 端口，网页前端直接展示检测画面、目标数量、分拣路线、运行状态和最近一次检测结果。视频传输采用 HTTP MJPEG 格式，Content-Type 为 multipart/x-mixed-replace; boundary=frame，每一帧是单独编码的 JPEG 图像。因此浏览器、上位机或简单 Python 客户端都可以直接读取该视频流。"
    )
    add_table(
        doc,
        ["接口", "路径", "用途"],
        [
            ["网页界面", "/", "打开实时分拣监测页面。"],
            ["视频流", "/stream.mjpg", "MJPEG 实时画面，每帧为 JPEG。"],
            ["原始快照", "/snapshot_raw.jpg", "获取未叠加检测框的当前相机画面。"],
            ["状态接口", "/api/status", "返回 JSON 状态，包括后端、FPS、目标、分拣与触发信息。"],
        ],
        [3.0, 4.0, 8.0],
    )
    add_code(
        doc,
        """
Web UI:       http://板端IP:8090/
MJPEG stream: http://板端IP:8090/stream.mjpg
Raw snapshot: http://板端IP:8090/snapshot_raw.jpg
API status:   http://板端IP:8090/api/status
""",
    )

    add_heading(doc, "7 分拣决策逻辑", 1)
    add_para(
        doc,
        "检测结果经过 SORT_RULES 映射生成分拣路线。系统优先选择置信度最高且符合阈值的目标，并将类别、置信度、中心坐标、角度和路线写入状态接口。若启用 TCP 输出，则按 JSON 单行格式发送给外部设备。"
    )
    add_table(
        doc,
        ["类别编号", "类别名称", "分拣路线", "含义"],
        [
            ["0", "black_seal", "A", "黑色密封圈进入 A 路。"],
            ["1", "defect", "NG", "缺陷密封圈进入不合格路。"],
            ["2", "seal", "B", "合格密封圈进入 B 路。"],
        ],
        [2.2, 4.2, 2.5, 6.0],
    )

    add_heading(doc, "8 光电门触发拍照模块", 1)
    add_para(
        doc,
        "为避免连续视频模式下反复识别同一物料，并使检测时刻与输送线上密封圈到位信号一致，已在原有代码中新增 PhotoTriggerGate 光电门触发模块。触发模式开启后，系统仍持续刷新实时视频，但只有在光电门触发时才进行一次推理、分拣输出和图片保存。"
    )
    add_bullets(
        doc,
        [
            "支持 disabled、sim、file、sysfs、gpiod 五类输入后端，方便从仿真调试过渡到真实 GPIO。",
            "支持 rising、falling、both、level 四类触发条件，适配不同光电门输出逻辑。",
            "支持 active_low、debounce、delay、cooldown、result_hold 等参数，解决电平反相、抖动、物料到位延时和重复触发问题。",
            "触发后同时保存原始图和检测结果图，默认目录为 /userdata/rdk_seal_sorting/trigger_captures。",
            "触发状态已进入 /api/status，可在网页或上位机端读取 enabled、backend、active、last_edge_at、capture_count 等字段。"
        ],
    )
    add_table(
        doc,
        ["参数", "默认/示例", "说明"],
        [
            ["PHOTO_TRIGGER_ENABLE", "1", "开启光电门触发模式。"],
            ["PHOTO_TRIGGER_BACKEND", "sysfs / gpiod / file / sim", "选择真实 GPIO、文件模拟或周期仿真输入。"],
            ["PHOTO_TRIGGER_PIN", "<gpio>", "真实 GPIO 编号或 gpiod line offset。"],
            ["PHOTO_TRIGGER_EDGE", "rising", "触发边沿，常用 rising 或 falling。"],
            ["PHOTO_TRIGGER_DELAY", "0.15", "光电门触发后等待物料到相机中心再拍照。"],
            ["PHOTO_TRIGGER_COOLDOWN", "0.4", "两次触发之间的最小间隔，避免重复拍同一物料。"],
            ["PHOTO_TRIGGER_ACTIVE_LOW", "1", "当传感器低电平有效时开启。"],
        ],
        [4.2, 4.0, 7.0],
    )
    add_code(
        doc,
        """
# 真实光电门 GPIO 触发，ONNX 后端
PHOTO_TRIGGER_ENABLE=1 \\
PHOTO_TRIGGER_BACKEND=sysfs \\
PHOTO_TRIGGER_PIN=<GPIO_NUMBER> \\
PHOTO_TRIGGER_EDGE=rising \\
PHOTO_TRIGGER_DELAY=0.15 \\
BACKEND=onnx \\
/root/Desktop/rdk_realtime_monitor.sh

# 文件模拟触发，便于无硬件时调试
echo 0 > /tmp/photo_gate
PHOTO_TRIGGER_ENABLE=1 PHOTO_TRIGGER_BACKEND=file PHOTO_TRIGGER_FILE=/tmp/photo_gate BACKEND=onnx /root/Desktop/rdk_realtime_monitor.sh
echo 1 > /tmp/photo_gate; sleep 0.2; echo 0 > /tmp/photo_gate
""",
    )
    add_para(
        doc,
        "现场接线时必须确认光电门输出电压与 RDK X5 GPIO 电平兼容。若使用 12V/24V 工业光电传感器，不能直接接入板端 GPIO，应通过光耦隔离、继电器、比较器或电平转换模块转换为板端可接受电平，再接入指定 GPIO。"
    )

    add_heading(doc, "9 板端运行与验证结果", 1)
    add_para(
        doc,
        "目前已完成 MIPI 实况采集、网页实时监测、ONNX 实况分拣、BPU .bin 实况分拣、桌面脚本启动和双后端切换验证。ONNX 后端检测置信度高，适合作为演示主模式；BPU 后端能够跑通并取得更高实时帧率，但量化后置信度偏低，建议作为“已跑通、待优化”的加速部署链路说明。"
    )
    add_table(
        doc,
        ["验证项", "结果", "说明"],
        [
            ["MIPI 摄像头", "通过", "IMX219 MIPI cam2 参数稳定，画面 640×480。"],
            ["ONNX 实况检测", "通过", "检测稳定，典型置信度约 0.97，FPS 约 0.7-1.5。"],
            ["BPU .bin 实况检测", "通过但需优化", "链路运行，FPS 约 8；置信度约 0.0199，临时阈值设为 0.01。"],
            ["网页监测", "通过", "8090 端口提供 Web UI、MJPEG、snapshot 和 status API。"],
            ["桌面脚本", "通过", "板端桌面可打开实时监测入口。"],
            ["光电门模块", "代码集成完成", "本地 py_compile 通过，真实 GPIO 需现场接入后联调。"],
        ],
        [4.0, 4.0, 7.2],
    )

    add_heading(doc, "10 问题分析与优化方向", 1)
    add_numbered(
        doc,
        [
            "优化 .bin 量化精度：重新整理代表性校准集，核对 BGR/RGB、归一化比例、NCHW/NHWC 和输出后处理配置，优先解决 BPU 置信度偏低问题。",
            "完善光电门硬件联调：确认光电门型号、输出电平、NPN/PNP 类型、RDK X5 GPIO 编号和防护电路后，完成 sysfs 或 gpiod 实测。",
            "提升实时性：演示阶段可使用 ONNX 保证识别效果，生产阶段建议使用优化后的 BPU 模型，并将触发模式作为主运行方式以减少无效推理。",
            "对接执行机构：将当前 A/NG/B 路线结果通过 TCP、串口、GPIO 或 PLC 协议输出到电磁阀、气缸或分拣机构。",
            "增强记录追溯：将触发抓拍图、检测类别、置信度、时间戳和分拣路线写入 CSV 或 SQLite，形成可追溯检测日志。",
        ],
    )

    add_heading(doc, "11 结论", 1)
    add_para(
        doc,
        "本项目已经形成一个可在 RDK X5 板端运行的密封圈实时分拣原型系统，具备 MIPI 实时采集、YOLOv8 三分类检测、ONNX/BIN 双后端切换、网页监测、MJPEG 视频流、状态 API、分拣路线输出和光电门触发拍照能力。系统能够满足课堂演示、项目答辩和初步产线验证需求。后续工作的重点是优化 BPU 量化精度、完成真实光电门接线联调，并与实际执行机构闭环，从视觉识别原型升级为完整自动分拣设备。"
    )

    add_heading(doc, "附录 A 关键路径与启动命令", 1)
    add_table(
        doc,
        ["项目", "路径/命令"],
        [
            ["板端工程目录", "/userdata/rdkstudio/projects/studio-default-project/MyYoloProject"],
            ["核心服务", "scripts/rdk/vision_grasp_service.py"],
            ["服务管理脚本", "scripts/rdk/rdk_grasp_service.sh"],
            ["桌面实时监测脚本", "/home/sunrise/Desktop/rdk_realtime_monitor.sh"],
            ["ONNX 模型", "runs/seal_yolov8n_split/weights/best.onnx"],
            ["BPU .bin 模型", "dist/rdkx5_deploy/config/mifengq_best_rdkx5.bin"],
            ["触发抓拍目录", "/userdata/rdk_seal_sorting/trigger_captures"],
        ],
        [4.2, 10.5],
    )
    add_code(
        doc,
        """
cd /userdata/rdkstudio/projects/studio-default-project/MyYoloProject

# 打开 ONNX 实时分拣
BACKEND=onnx /home/sunrise/Desktop/rdk_realtime_monitor.sh

# 打开 BPU .bin 实时分拣
BACKEND=bpu /home/sunrise/Desktop/rdk_realtime_monitor.sh

# 检查状态接口
curl http://127.0.0.1:8090/api/status
""",
    )

    doc.save(OUT_DOCX)


def build_markdown() -> None:
    content = f"""# {TITLE}

**副标题：**{SUBTITLE}  
**报告日期：**{REPORT_DATE}  
**项目平台：**RDK X5 / RDK Studio  
**核心模型：**YOLOv8，支持 ONNX 与 RDK X5 BPU .bin 双后端  

## 摘要

本项目面向密封圈自动分拣场景，在 RDK X5 板端部署 YOLOv8 目标检测模型，实现对黑色密封圈、缺陷密封圈和合格密封圈的实时识别、分拣路线判断、网页监测和触发式拍照留存。系统以 MIPI 摄像头作为在线图像源，提供 HTTP 网页界面、MJPEG 实时视频流、原始快照、状态 API 和 TCP JSON 输出接口，便于对接执行机构、PLC 或上位机。

系统支持 ONNX 与 RDK X5 BPU `.bin` 双后端切换。ONNX 后端检测置信度稳定，适合演示和准确性验证；`.bin` 后端可利用 BPU 提升实时帧率，但当前量化转换后置信度偏低，已通过临时低阈值运行验证链路，后续需要重新校准量化数据和转换配置以改善部署精度。

## 1 项目背景与目标

- 实现三类密封圈识别：`black_seal`、`defect`、`seal`。
- 形成清晰分拣路线：黑色密封圈进入 A 路，缺陷件进入 NG 路，合格密封圈进入 B 路。
- 支持 RDK Studio 板端工程运行，具备桌面一键打开实时监测的能力。
- 支持 ONNX 与 BPU `.bin` 模型切换，兼顾准确性演示和边缘加速部署。
- 新增光电门触发拍照逻辑，使检测动作与物料到位信号同步，减少无效推理。

## 2 系统总体架构

系统由图像采集层、模型推理层、分拣决策层、监测展示层和外部控制接口五部分组成。图像采集层使用 RDK X5 MIPI 接口读取 IMX219 摄像头画面；推理层根据配置选择 ONNX Runtime 或 BPU `.bin` 后端；分拣层按照类别映射输出 A、NG、B 三路结果；监测层通过 8090 端口提供网页和 MJPEG 视频流；外部接口可通过 TCP JSON 或后续 GPIO/串口模块驱动执行机构。

| 层级 | 主要模块 | 说明 |
| --- | --- | --- |
| 图像采集 | `camera_rdk_mipi.py` / MIPI 参数 | 读取 IMX219 MIPI 实时画面，当前输出 640×480。 |
| 推理检测 | `vision_grasp_service.py` | 统一封装 ONNX 与 BPU `.bin` 后端。 |
| 分拣决策 | `SORT_RULES` | `black_seal→A`，`defect→NG`，`seal→B`。 |
| 实时监测 | HTTP 8090 服务 | 提供网页、MJPEG 流、原始快照和状态 API。 |
| 触发拍照 | `PhotoTriggerGate` | 支持 sim/file/sysfs/gpiod 等输入方式。 |

## 3 硬件与运行环境

| 项目 | 配置/路径 | 说明 |
| --- | --- | --- |
| 边缘计算平台 | RDK X5 | 承担相机采集、模型推理、网页服务和分拣输出。 |
| 开发环境 | RDK Studio | 工程路径为 `/userdata/rdkstudio/projects/studio-default-project/MyYoloProject`。 |
| 摄像头 | IMX219 MIPI | sensor 为 `imx219-1920x1080-30fps`。 |
| MIPI 参数 | `pipe-id=1, channel=2, video-index=-1` | 传感器 1920×1080，服务输出 640×480。 |
| 板端网页 | `http://板端IP:8090/` | 常用 IP 包括 `192.168.128.10` 和 `192.168.1.58`。 |

## 4 数据集与模型训练

当前数据集为 YOLO 格式，类别包括 `black_seal`、`defect`、`seal` 三类。工程内 `dataset/images/train` 共 48 张训练图，`dataset/images/val` 共 12 张验证图，对应标签目录也分别为 48 和 12 个标签文件。训练输出目录为 `runs/seal_yolov8n_split`，包含 ONNX 模型、训练曲线、混淆矩阵和验证集预测图。

## 5 ONNX 与 BIN 双后端部署

| 后端 | 模型文件 | 阈值 | 板端表现 |
| --- | --- | --- | --- |
| ONNX | `runs/seal_yolov8n_split/weights/best.onnx` | 0.25 | 置信度高，实测可达到约 0.97；速度约 0.7-1.5 FPS。 |
| BPU `.bin` | `dist/rdkx5_deploy/config/mifengq_best_rdkx5.bin` | 0.01 | 速度约 8 FPS；当前置信度约 0.0199，说明量化后精度存在损失。 |

`.bin` 模型输入为 `(1,3,640,640) float32 NCHW`，输出为 `(1,7,8400,1) float32` 单输出形式。`custom_workconfig.json` 已按单输出链路调整 `output_count=1` 和 `output_order=[0]`。

```bash
BACKEND=onnx /home/sunrise/Desktop/rdk_realtime_monitor.sh
BACKEND=bpu /home/sunrise/Desktop/rdk_realtime_monitor.sh
```

## 6 实时监测服务与视频流格式

视频传输采用 HTTP MJPEG 格式，`Content-Type` 为 `multipart/x-mixed-replace; boundary=frame`，每一帧是单独编码的 JPEG 图像。

| 接口 | 路径 | 用途 |
| --- | --- | --- |
| 网页界面 | `/` | 打开实时分拣监测页面。 |
| 视频流 | `/stream.mjpg` | MJPEG 实时画面，每帧为 JPEG。 |
| 原始快照 | `/snapshot_raw.jpg` | 获取未叠加检测框的当前相机画面。 |
| 状态接口 | `/api/status` | 返回 JSON 状态，包括后端、FPS、目标、分拣与触发信息。 |

## 7 分拣决策逻辑

| 类别编号 | 类别名称 | 分拣路线 | 含义 |
| --- | --- | --- | --- |
| 0 | `black_seal` | A | 黑色密封圈进入 A 路。 |
| 1 | `defect` | NG | 缺陷密封圈进入不合格路。 |
| 2 | `seal` | B | 合格密封圈进入 B 路。 |

## 8 光电门触发拍照模块

在原有代码基础上已新增 `PhotoTriggerGate` 光电门触发模块。触发模式开启后，系统仍持续刷新实时视频，但只有在光电门触发时才进行一次推理、分拣输出和图片保存。

- 支持 `disabled`、`sim`、`file`、`sysfs`、`gpiod` 五类输入后端。
- 支持 `rising`、`falling`、`both`、`level` 四类触发条件。
- 支持 `active_low`、`debounce`、`delay`、`cooldown`、`result_hold` 等参数。
- 触发后同时保存原始图和检测结果图，默认目录为 `/userdata/rdk_seal_sorting/trigger_captures`。
- 触发状态已进入 `/api/status`。

```bash
PHOTO_TRIGGER_ENABLE=1 \\
PHOTO_TRIGGER_BACKEND=sysfs \\
PHOTO_TRIGGER_PIN=<GPIO_NUMBER> \\
PHOTO_TRIGGER_EDGE=rising \\
PHOTO_TRIGGER_DELAY=0.15 \\
BACKEND=onnx \\
/root/Desktop/rdk_realtime_monitor.sh
```

现场接线时必须确认光电门输出电压与 RDK X5 GPIO 电平兼容。若使用 12V/24V 工业光电传感器，不能直接接入板端 GPIO，应通过光耦隔离、继电器、比较器或电平转换模块转换为板端可接受电平。

## 9 板端运行与验证结果

| 验证项 | 结果 | 说明 |
| --- | --- | --- |
| MIPI 摄像头 | 通过 | IMX219 MIPI cam2 参数稳定，画面 640×480。 |
| ONNX 实况检测 | 通过 | 检测稳定，典型置信度约 0.97，FPS 约 0.7-1.5。 |
| BPU `.bin` 实况检测 | 通过但需优化 | 链路运行，FPS 约 8；置信度约 0.0199，临时阈值设为 0.01。 |
| 网页监测 | 通过 | 8090 端口提供 Web UI、MJPEG、snapshot 和 status API。 |
| 桌面脚本 | 通过 | 板端桌面可打开实时监测入口。 |
| 光电门模块 | 代码集成完成 | 本地编译检查通过，真实 GPIO 需现场接入后联调。 |

## 10 问题分析与优化方向

1. 优化 `.bin` 量化精度：重新整理代表性校准集，核对 BGR/RGB、归一化比例、NCHW/NHWC 和输出后处理配置。
2. 完善光电门硬件联调：确认光电门型号、输出电平、NPN/PNP 类型、RDK X5 GPIO 编号和防护电路。
3. 提升实时性：演示阶段可使用 ONNX 保证识别效果，生产阶段建议使用优化后的 BPU 模型。
4. 对接执行机构：将 A/NG/B 路线结果通过 TCP、串口、GPIO 或 PLC 协议输出到分拣机构。
5. 增强记录追溯：将触发抓拍图、检测类别、置信度、时间戳和分拣路线写入 CSV 或 SQLite。

## 11 结论

本项目已经形成一个可在 RDK X5 板端运行的密封圈实时分拣原型系统，具备 MIPI 实时采集、YOLOv8 三分类检测、ONNX/BIN 双后端切换、网页监测、MJPEG 视频流、状态 API、分拣路线输出和光电门触发拍照能力。系统能够满足课堂演示、项目答辩和初步产线验证需求。后续工作的重点是优化 BPU 量化精度、完成真实光电门接线联调，并与实际执行机构闭环，从视觉识别原型升级为完整自动分拣设备。
"""
    OUT_MD.write_text(content, encoding="utf-8")


if __name__ == "__main__":
    build_markdown()
    build_docx()
    print(OUT_MD)
    print(OUT_DOCX)

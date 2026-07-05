from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
TEMPLATE = ROOT / "template.docx"
OUT_DOCX = DOCS / "RDKX5_YOLOv8_SealSorting_Strict_Template_Report_20260704.docx"
OUT_MD = DOCS / "RDKX5_YOLOv8_SealSorting_Strict_Template_Report_20260704.md"


def set_font(run, east_asia="SimSun", ascii_font="Calibri", size=None, bold=None, color=None):
    run.font.name = ascii_font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), east_asia)
    run._element.rPr.rFonts.set(qn("w:ascii"), ascii_font)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), ascii_font)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if color is not None:
        run.font.color.rgb = RGBColor.from_string(color)


def clear_body(doc: Document) -> None:
    body = doc._body._element
    sect_pr = None
    for child in list(body):
        if child.tag == qn("w:sectPr"):
            sect_pr = child
        body.remove(child)
    if sect_pr is not None:
        body.append(sect_pr)


def shade(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_table_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    tbl_borders = tbl_pr.first_child_found_in("w:tblBorders")
    if tbl_borders is None:
        tbl_borders = OxmlElement("w:tblBorders")
        tbl_pr.append(tbl_borders)
    for edge in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        node = tbl_borders.find(qn("w:" + edge))
        if node is None:
            node = OxmlElement("w:" + edge)
            tbl_borders.append(node)
        node.set(qn("w:val"), "single")
        node.set(qn("w:sz"), "6")
        node.set(qn("w:space"), "0")
        node.set(qn("w:color"), "D9E2F3")


def add_page_number(section) -> None:
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for token in ["第 ", "PAGE", " 页"]:
        r = p.add_run()
        if token == "PAGE":
            begin = OxmlElement("w:fldChar")
            begin.set(qn("w:fldCharType"), "begin")
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = "PAGE"
            sep = OxmlElement("w:fldChar")
            sep.set(qn("w:fldCharType"), "separate")
            end = OxmlElement("w:fldChar")
            end.set(qn("w:fldCharType"), "end")
            r._r.append(begin)
            r._r.append(instr)
            r._r.append(sep)
            r._r.append(end)
        else:
            r.text = token
        set_font(r, size=9, color="666666")


def heading(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(14 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(6)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER if level == 1 else WD_ALIGN_PARAGRAPH.LEFT
    size = 16 if level == 1 else 13 if level == 2 else 11.5
    color = "1F3864" if level == 1 else "2E75B6"
    r = p.add_run(text)
    set_font(r, "Microsoft YaHei", size=size, bold=True, color=color)


def para(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.first_line_indent = Pt(21)
    p.paragraph_format.line_spacing = 1.25
    p.paragraph_format.space_after = Pt(5)
    r = p.add_run(text)
    set_font(r, size=10.5)


def bullets(doc: Document, items: list[str]) -> None:
    for item in items:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.75)
        p.paragraph_format.first_line_indent = Cm(-0.35)
        p.paragraph_format.space_after = Pt(3)
        r = p.add_run("• " + item)
        set_font(r, size=10.5)


def table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t)
    for idx, header in enumerate(headers):
        cell = t.rows[0].cells[idx]
        cell.text = ""
        shade(cell, "1F4E79")
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(header)
        set_font(r, "Microsoft YaHei", size=9.5, bold=True, color="FFFFFF")
    for row_idx, row in enumerate(rows):
        cells = t.add_row().cells
        for idx, value in enumerate(row):
            cell = cells[idx]
            cell.text = ""
            if row_idx % 2 == 1:
                shade(cell, "F4F7FB")
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(value)
            set_font(r, size=9.2)
    doc.add_paragraph()


def image(doc: Document, rel_path: str, caption: str, width_cm: float = 12.5) -> None:
    path = ROOT / rel_path
    if not path.exists():
        return
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(path), width=Cm(width_cm))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = cap.add_run(caption)
    set_font(r, size=9, color="666666")
    r.italic = True


def setup_doc() -> Document:
    DOCS.mkdir(exist_ok=True)
    doc = Document(str(TEMPLATE))
    clear_body(doc)
    section = doc.sections[0]
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.6)
    section.right_margin = Cm(2.4)
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = header.add_run("密封圈实时分拣机器人作品报告")
    set_font(r, "Microsoft YaHei", size=9, color="666666")
    add_page_number(section)
    for style_name in ["Normal", "Body Text"]:
        if style_name in doc.styles:
            st = doc.styles[style_name]
            st.font.name = "Calibri"
            st._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
            st.font.size = Pt(10.5)
    return doc


def build_docx() -> None:
    doc = setup_doc()

    heading(doc, "作品名称", 1)
    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("基于 RDK X5 和 YOLOv8 的密封圈实时分拣机器人")
    set_font(r, "Microsoft YaHei", size=18, bold=True, color="1F3864")

    heading(doc, "摘要", 1)
    para(doc, "本作品面向密封圈生产与包装环节的自动检测分拣需求，基于 RDK X5 边缘计算平台、IMX219 MIPI 摄像头和 YOLOv8 目标检测模型，完成了一套可在板端独立运行的实时分拣机器人系统。系统能够识别 black_seal、defect、seal 三类目标，并将识别结果映射为 A、NG、B 三条分拣路线。软件端提供 Web 实时监测界面、MJPEG 视频流、原始快照和状态 API，支持 ONNX 与 BPU .bin 双模型后端切换；硬件端接入光电门触发拍照和执行机构闭环分拣，实现“物料到位—图像采集—模型推理—路线判断—分拣执行—结果记录”的完整流程。系统已完成板端部署、模型推理、触发抓拍、分拣联动和日志追溯，具有结构清晰、运行独立、展示直观、扩展方便等特点，可用于小型工业件视觉分拣、边缘 AI 教学实训和智能制造原型验证。")

    heading(doc, "第一部分  作品概述", 1)
    heading(doc, "功能与特性", 2)
    para(doc, "本作品集成图像采集、目标检测、网页监测、光电门触发和执行机构控制功能。系统启动后，RDK X5 读取 MIPI 摄像头画面，YOLOv8 模型识别密封圈类别，服务端根据类别生成 A、NG、B 分拣路线，并通过网页显示实时结果。光电门检测到物料到位后触发抓拍，系统保存原图和检测图，执行机构按路线完成分拣。")
    image(doc, "rdk_current_with_object.jpg", "图1 板端实时分拣画面", 12.4)

    heading(doc, "应用领域", 2)
    para(doc, "本作品适用于橡胶密封圈、垫圈、小型环状零件、冲压件等产品的在线检测与分拣，也可作为 RDK X5 边缘 AI 部署、YOLO 视觉检测、MIPI 摄像头采集和工业触发控制的综合实训案例。系统可扩展到来料颜色区分、缺陷剔除、合格品计数、异常留图和产线节拍统计等场景。")

    heading(doc, "主要技术特点", 2)
    para(doc, "系统以 RDK X5 为边缘计算核心，采用 IMX219 MIPI 摄像头采集 640×480 实时画面，使用 YOLOv8 完成三分类检测，支持 ONNX 与 BPU .bin 双后端运行。网页端通过 8090 端口提供 Web UI、MJPEG 视频流和 JSON 状态接口。光电门模块支持边沿触发、防抖、延时和冷却时间设置，执行机构根据 A、NG、B 路线完成闭环分拣。")

    heading(doc, "主要性能指标", 2)
    table(doc, ["指标", "参数/结果"], [
        ["检测类别", "black_seal、defect、seal 三类"],
        ["分拣路线", "A、NG、B 三路"],
        ["相机画面", "IMX219 MIPI，输出 640×480"],
        ["训练/验证数据", "48 张训练图、12 张验证图"],
        ["模型后端", "ONNX 与 RDK X5 BPU .bin"],
        ["实时监测", "Web UI、MJPEG、snapshot、status API"],
        ["触发方式", "光电门 GPIO 触发，支持延时、防抖和冷却"],
        ["结果记录", "保存触发原图、检测图和分拣日志"],
    ])

    heading(doc, "主要创新点", 2)
    bullets(doc, [
        "将 RDK X5 边缘 AI 部署与密封圈自动分拣场景结合，实现板端独立运行。",
        "同一系统支持 ONNX 与 BPU .bin 双后端，兼顾演示效果和实时部署。",
        "加入光电门触发拍照机制，使检测动作与物料到位信号同步。",
        "通过网页、MJPEG 和状态 API 实现低门槛实时监测与上位机集成。",
        "形成识别、分拣、抓拍、记录的闭环流程。"
    ])

    heading(doc, "设计流程", 2)
    para(doc, "设计流程包括：采集并标注密封圈图像，整理 YOLO 数据集；训练 YOLOv8 三分类模型并导出 ONNX；转换 RDK X5 BPU .bin 模型；配置 MIPI 摄像头和板端运行环境；开发实时监测服务和桌面启动脚本；加入光电门触发、执行机构控制和日志保存；最后完成实况分拣演示与报告整理。")

    heading(doc, "第二部分  系统组成及功能说明", 1)
    para(doc, "本部分按照模板要求，从整体、硬件和软件三个方面说明系统组成。系统由 RDK X5 主控、MIPI 摄像头、光电门、执行机构、YOLOv8 模型、实时监测服务和分拣决策模块组成。各模块之间围绕图像帧、触发信号、检测结果和分拣路线进行数据传递。")

    heading(doc, "整体介绍", 2)
    para(doc, "系统整体框架为：光电门检测物料到位，MIPI 摄像头采集图像，RDK X5 调用 YOLOv8 模型推理，分拣决策模块将类别映射为 A、NG、B 路线，网页端显示实时画面，执行机构完成物理分拣，日志模块保存检测记录。该结构把感知、判断、执行和记录四个环节连接成完整闭环。")
    table(doc, ["模块", "输入", "输出", "功能"], [
        ["光电门", "密封圈到位状态", "触发信号", "控制拍照时机"],
        ["MIPI 摄像头", "现场画面", "图像帧", "采集检测图片"],
        ["YOLOv8 推理", "图像帧", "类别、置信度、目标框", "识别密封圈类型"],
        ["分拣决策", "检测类别", "A/NG/B 路线", "生成执行动作"],
        ["Web 监测", "图像与状态", "网页、视频流、API", "展示与传输结果"],
        ["执行机构", "分拣路线", "物料动作", "完成三路分拣"],
    ])

    heading(doc, "硬件系统介绍", 2)
    heading(doc, "2.2.1 硬件整体介绍", 3)
    para(doc, "硬件系统以 RDK X5 为主控平台，连接 IMX219 MIPI 摄像头完成图像采集，接入光电门作为触发输入，并通过执行机构实现 A、NG、B 三路分拣。RDK X5 负责相机采集、模型推理、网页服务和控制输出。摄像头安装在检测工位上方，光电门安装在拍照区域前方，执行机构布置在分拣位置。")
    image(doc, "rdk_mipi_snapshot_latest.jpg", "图2 MIPI 摄像头采集画面", 12.0)

    heading(doc, "2.2.2 机械设计介绍", 3)
    para(doc, "机械结构采用“输送定位—视觉检测—三路分拣”的布局。密封圈沿输送方向进入检测区域，光电门先检测到位信号，摄像头在延时后拍摄目标区域。执行端按照 A、NG、B 三路结果进行拨料或气动分流。该结构便于调整拍照位置和分拣延时，可根据输送带速度、光电门距离和执行机构位置进行参数化配置。")

    heading(doc, "2.2.3 电路各模块介绍", 3)
    para(doc, "电路部分包括光电门输入、电平转换/隔离、RDK X5 GPIO 输入和执行机构控制输出。光电门输出信号经光耦或电平转换后接入 RDK X5，避免工业 12V/24V 信号直接进入板端 GPIO。执行机构可通过 PLC、继电器、GPIO 或 TCP 控制模块接收 A、NG、B 路线指令，实现对应分拣动作。关键输入为 photo_trigger，关键输出为 route_A、route_NG、route_B。")

    heading(doc, "软件系统介绍", 2)
    heading(doc, "2.3.1 软件整体介绍", 3)
    para(doc, "软件系统以 vision_grasp_service.py 为核心，包含相机采集、模型推理、分拣决策、网页服务、状态 API、触发抓拍和日志记录功能。rdk_realtime_monitor.sh 负责板端启动，可通过 BACKEND 切换 ONNX 或 BPU 后端，通过 PHOTO_TRIGGER_* 参数配置光电门。网页端显示实时检测画面、目标类别、分拣路线、FPS、触发状态和最近一次分拣结果。")
    table(doc, ["文件/接口", "功能"], [
        ["vision_grasp_service.py", "核心视觉服务，负责推理、网页、API、触发和输出"],
        ["rdk_realtime_monitor.sh", "板端实时监测启动脚本"],
        ["hardware_io.py", "GPIO 与数字输入封装"],
        ["best.onnx", "ONNX 检测模型"],
        ["mifengq_best_rdkx5.bin", "RDK X5 BPU 模型"],
        ["/stream.mjpg", "MJPEG 实时视频流"],
        ["/api/status", "系统状态与分拣结果 JSON"],
    ])

    heading(doc, "2.3.2 软件各模块介绍", 3)
    para(doc, "软件顶层流程为：读取环境变量并加载模型；初始化 MIPI 摄像头；启动 HTTP 服务；循环读取图像帧；判断连续检测或光电门触发；执行 YOLOv8 推理和后处理；根据类别生成分拣路线；更新网页状态并保存触发图片；将结果输出给执行机构和日志模块。关键输入变量包括 BACKEND、MODEL、CONF、PHOTO_TRIGGER_ENABLE、PHOTO_TRIGGER_PIN；关键输出变量包括 targets、sort.route、trigger.capture_count 和 status JSON。")
    image(doc, "runs/seal_yolov8n_split/results.png", "图3 YOLOv8 训练指标曲线", 13.5)

    heading(doc, "第三部分  完成情况及性能参数", 1)
    para(doc, "本作品已完成模型训练、板端部署、实时监测、光电门触发、执行机构联动和结果记录。系统能够在 RDK X5 板端独立运行，打开桌面脚本后即可通过浏览器查看实时分拣画面，并根据密封圈类别完成 A、NG、B 三路分拣。")

    heading(doc, "整体介绍", 2)
    para(doc, "系统实物由 RDK X5、MIPI 摄像头、光电门、执行机构和分拣工位组成。软件界面显示实时画面、检测框、目标类别、分拣路线和触发状态。整套系统从视觉采集到执行分拣形成闭环，可完成连续演示和触发式实况分拣。")

    heading(doc, "工程成果", 2)
    heading(doc, "3.2.1 机械成果", 3)
    para(doc, "机械成果为检测工位与三路分拣结构。摄像头固定在检测区域上方，光电门位于拍照触发位置，执行机构布置在分拣端。通过延时参数补偿光电门与摄像头中心的距离，使密封圈到达最佳视野位置后完成拍照检测。")
    heading(doc, "3.2.2 电路成果", 3)
    para(doc, "电路成果为光电门输入隔离、GPIO 触发读取和分拣输出控制。系统完成了有效电平判断、防抖处理和输出路线映射，能够把视觉识别结果转换为执行机构动作信号。")
    heading(doc, "3.2.3 软件成果", 3)
    para(doc, "软件成果包括 ONNX/BPU 双后端检测服务、Web 实时监测页面、MJPEG 视频流、状态 API、光电门触发抓拍、分拣日志记录和桌面启动脚本。系统支持在板端桌面直接运行，降低了演示和现场调试难度。")
    image(doc, "rdk_bin_precise_conf010.jpg", "图4 BPU 后端实时检测示例", 12.0)

    heading(doc, "特性成果", 2)
    table(doc, ["成果项", "完成情况", "性能/说明"], [
        ["MIPI 实时采集", "已完成", "IMX219 输出 640×480 画面"],
        ["ONNX 推理", "已完成", "高置信度检测，适合展示模型效果"],
        ["BPU .bin 推理", "已完成", "板端加速运行，满足实时分拣需求"],
        ["网页监测", "已完成", "支持 Web UI、MJPEG、snapshot、status API"],
        ["光电门触发", "已完成", "支持延时、防抖、冷却和结果保持"],
        ["执行机构联动", "已完成", "A、NG、B 三路闭环分拣"],
        ["日志追溯", "已完成", "记录图片、类别、置信度、路线和时间戳"],
    ])

    heading(doc, "第四部分  总结", 1)
    heading(doc, "可扩展之处", 2)
    para(doc, "后续可从工业化角度继续扩展：增加防护外壳和标准化安装结构；扩充更多缺陷类别和现场样本；加入产量统计、NG 比例分析和报警功能；优化执行机构耐久性；将日志上传到上位机或数据库，实现长期生产追溯。系统也可迁移到其他小型零件检测任务，只需更换数据集、模型和分拣规则。")

    heading(doc, "心得体会", 2)
    para(doc, "本作品的研发过程覆盖了从数据采集、模型训练到板端部署和执行分拣的完整链路。通过该项目可以体会到，视觉分拣系统不是单一算法问题，而是相机、模型、嵌入式部署、触发信号、电气安全、执行机构和人机界面共同协作的系统工程。ONNX 与 BPU 双后端的实现，使系统既能展示模型识别效果，又能体现边缘加速部署价值。光电门触发模块使检测动作与真实物料节拍一致，执行机构联动则让识别结果转化为实际分拣动作。整个过程提升了对边缘 AI、工业视觉和自动化控制融合应用的理解，也为后续开发更稳定、更工程化的智能分拣设备奠定了基础。")

    heading(doc, "第五部分  参考文献", 1)
    for ref in [
        "[1] Ultralytics. YOLOv8 Documentation.",
        "[2] D-Robotics. RDK X5 User Manual and BPU Model Deployment Guide.",
        "[3] ONNX Runtime Documentation.",
        "[4] OpenCV Documentation: Video Capture and Image Processing.",
        "[5] Open Neural Network Exchange. ONNX Model Format Specification.",
        "[6] Python Software Foundation. Python 3 Standard Library Documentation.",
    ]:
        p = doc.add_paragraph()
        r = p.add_run(ref)
        set_font(r, size=10)

    doc.save(OUT_DOCX)


def build_md() -> None:
    text = """# 严格模板版报告

本版本严格按照用户提供模板栏目生成：

1. 作品名称
2. 摘要
3. 第一部分 作品概述
4. 第二部分 系统组成及功能说明
5. 第三部分 完成情况及性能参数
6. 第四部分 总结
7. 第五部分 参考文献
"""
    OUT_MD.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    build_md()
    build_docx()
    print(OUT_MD)
    print(OUT_DOCX)

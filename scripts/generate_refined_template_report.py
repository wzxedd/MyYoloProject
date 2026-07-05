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
OUT_DOCX = DOCS / "RDKX5_YOLOv8_SealSorting_Refined_Report_20260702.docx"
OUT_MD = DOCS / "RDKX5_YOLOv8_SealSorting_Refined_Report_20260702.md"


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


def add_page_number(section) -> None:
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("第 ")
    set_font(r, size=9)
    r = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    r._r.append(fld_begin)
    r._r.append(instr)
    r._r.append(fld_sep)
    r._r.append(fld_end)
    set_font(r, size=9)
    r = p.add_run(" 页")
    set_font(r, size=9)


def heading(doc: Document, text: str, level: int = 1) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(15 if level == 1 else 9)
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


def code(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.6)
    p.paragraph_format.space_after = Pt(5)
    for line in text.strip().splitlines():
        r = p.add_run(line)
        set_font(r, "Consolas", "Consolas", size=9)
        p.add_run("\n")


def shade(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    tbl_borders = tbl_pr.first_child_found_in("w:tblBorders")
    if tbl_borders is None:
        tbl_borders = OxmlElement("w:tblBorders")
        tbl_pr.append(tbl_borders)
    for edge in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        element = tbl_borders.find(qn("w:" + edge))
        if element is None:
            element = OxmlElement("w:" + edge)
            tbl_borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "6")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "D9E2F3")


def table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    borders(t)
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
        for idx, text in enumerate(row):
            cell = cells[idx]
            cell.text = ""
            if row_idx % 2 == 1:
                shade(cell, "F4F7FB")
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(text)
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
    section.top_margin = Cm(2.45)
    section.bottom_margin = Cm(2.15)
    section.left_margin = Cm(2.55)
    section.right_margin = Cm(2.35)
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = header.add_run("密封圈实时分拣机器人作品技术报告（精细化版）")
    set_font(r, "Microsoft YaHei", size=9, color="666666")
    add_page_number(section)
    for style_name in ["Normal", "Body Text"]:
        if style_name in doc.styles:
            style = doc.styles[style_name]
            style.font.name = "Calibri"
            style._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
            style.font.size = Pt(10.5)
    return doc


def build_docx() -> None:
    doc = setup_doc()

    heading(doc, "作品名称", 1)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("基于 RDK X5 和 YOLOv8 的密封圈实时分拣机器人")
    set_font(r, "Microsoft YaHei", size=18, bold=True, color="1F3864")

    heading(doc, "摘要", 1)
    para(doc, "本作品面向密封圈生产、检测和包装环节中“颜色区分、缺陷剔除、合格品归类”的自动化需求，基于地瓜机器人 RDK X5 边缘计算平台、IMX219 MIPI 摄像头和 YOLOv8 目标检测模型，设计并实现了一套可在板端独立运行的实时分拣机器人原型。系统能够识别 black_seal、defect、seal 三类密封圈，并按照类别将结果映射为 A、NG、B 三条分拣路线。板端服务提供网页监测界面、HTTP MJPEG 实时视频流、原始快照接口和 JSON 状态接口，可通过桌面脚本直接打开演示画面，也可向外部执行机构或上位机输出分拣结果。模型部署方面，系统保留 ONNX 和 RDK X5 BPU .bin 双后端：ONNX 后端用于高置信度识别和演示验证，BPU .bin 后端用于验证边缘加速部署流程。为贴近真实产线节拍，作品在原有连续检测代码基础上加入光电门触发拍照模块，当密封圈到达拍照位置时才触发抓拍、推理、分拣判断和图片留存，从而减少重复检测和无效计算，为后续对接输送线、气缸、电磁阀或 PLC 控制系统提供工程基础。")

    heading(doc, "第一部分  作品概述", 1)
    heading(doc, "功能与特性", 2)
    para(doc, "作品围绕“板端实时识别、稳定展示、可切换部署、可触发抓拍、可外接分拣机构”五个目标展开。前端通过浏览器显示实时检测画面和分拣状态，后端统一管理摄像头采集、模型推理、类别映射、触发输入和状态输出。与单纯的离线识别程序相比，本作品更强调完整分拣链路：从物料进入视野，到模型判断，再到路线输出和结果留存，均在 RDK X5 板端完成。")
    bullets(doc, [
        "三类目标识别：识别 black_seal、defect、seal，对应黑色密封圈、缺陷件和合格件。",
        "三路分拣决策：black_seal 输出 A 路，defect 输出 NG 路，seal 输出 B 路，便于对接执行机构。",
        "双模型后端：ONNX 后端用于准确率和演示效果验证，BPU .bin 后端用于板端加速部署验证。",
        "实时监测传输：通过 8090 端口提供 Web UI、/stream.mjpg、/snapshot_raw.jpg 和 /api/status。",
        "光电门触发：支持 sim、file、sysfs、gpiod 等输入方式，可按上升沿、下降沿、双边沿或电平触发拍照。",
        "结果可追溯：触发模式下保存原始图和检测结果图，便于后续统计、复查和优化数据集。",
    ])
    image(doc, "rdk_current_with_object.jpg", "图1 ONNX 后端板端实时检测画面示例", 12.4)

    heading(doc, "应用领域", 2)
    para(doc, "本作品适用于橡胶密封圈、垫圈、小型环状零件、冲压件和外观差异明显的小型工业件检测场景。对于中小型产线，该方案可作为低成本视觉分拣模块嵌入到输送带或工位检测设备中；对于教学和实训，该方案覆盖了数据集制作、深度学习训练、模型导出、板端部署、相机采集、网页监测和外部接口联调等关键环节，能够作为边缘 AI 与智能制造课程的综合案例。")
    para(doc, "在实际生产中，该系统可扩展为来料颜色区分、缺陷件剔除、合格品计数、异常截图留存和生产节拍统计等功能。若结合 PLC、气缸、电磁阀或机械臂，可形成完整的“视觉检测-决策输出-执行分拣”闭环。")

    heading(doc, "主要技术特点", 2)
    table(doc, ["技术点", "实现方式", "作用"], [
        ["边缘部署", "RDK X5 板端运行视觉服务", "减少对外部 PC 的依赖，便于现场部署。"],
        ["图像采集", "IMX219 MIPI，pipe-id=1，channel=2，输出 640×480", "保证实时画面稳定输入。"],
        ["目标检测", "YOLOv8 三分类模型", "识别密封圈类别和位置。"],
        ["双后端切换", "BACKEND=onnx / BACKEND=bpu", "兼顾演示准确性和 BPU 加速部署。"],
        ["视频传输", "HTTP MJPEG，每帧为 JPEG", "浏览器和上位机均可直接接收。"],
        ["触发控制", "PhotoTriggerGate + DigitalInput", "使检测动作与物料到位信号同步。"],
        ["状态输出", "/api/status 与 TCP JSON 预留", "便于对接上位机和执行机构。"],
    ])

    heading(doc, "主要性能指标", 2)
    table(doc, ["指标", "当前结果", "说明"], [
        ["数据集规模", "训练 48 张，验证 12 张", "当前重新上传数据集统计结果。"],
        ["检测类别", "3 类", "black_seal、defect、seal。"],
        ["分拣路线", "A / NG / B", "黑色、缺陷、合格件分别进入不同路线。"],
        ["相机输出", "640×480", "由 MIPI 采集服务输出给检测端。"],
        ["ONNX 后端", "约 0.7-1.5 FPS，置信度可达约 0.97", "适合作为答辩演示主模式。"],
        ["BPU .bin 后端", "约 8 FPS，当前置信度约 0.0199", "链路已跑通，量化精度仍需优化。"],
        ["视频流格式", "multipart/x-mixed-replace; boundary=frame", "每一帧为 JPEG 图像。"],
        ["触发保存目录", "/userdata/rdk_seal_sorting/trigger_captures", "保存原图与检测结果图。"],
    ])

    heading(doc, "主要创新点", 2)
    bullets(doc, [
        "将 RDK X5 边缘 AI 部署与密封圈分拣任务结合，形成可脱离 PC 演示的板端系统。",
        "将 ONNX 与 BPU .bin 后端统一到同一套实时监测服务中，便于现场一键切换模型。",
        "加入光电门触发拍照逻辑，把连续视觉检测升级为“物料到位再检测”的产线节拍模式。",
        "通过 Web UI、MJPEG 视频流和 JSON API 同时服务演示、调试和外部系统集成。",
        "针对 .bin 量化后置信度下降问题保留对比数据，使作品不仅展示结果，也体现部署问题分析能力。",
    ])

    heading(doc, "设计流程", 2)
    table(doc, ["阶段", "工作内容", "输出结果"], [
        ["需求分析", "确定密封圈三分类和 A/NG/B 分拣逻辑", "类别表与分拣规则。"],
        ["数据准备", "采集、标注并整理 YOLO 数据集", "训练集、验证集、classes.txt、data.yaml。"],
        ["模型训练", "使用 YOLOv8 训练检测模型", "best.onnx、训练曲线、验证预测图。"],
        ["板端部署", "在 RDK Studio 工程中配置 MIPI、模型和服务脚本", "板端实时监测服务。"],
        ["双后端验证", "分别运行 ONNX 与 BPU .bin", "准确性与实时性对比结果。"],
        ["触发扩展", "加入光电门输入、延时、防抖、冷却和抓拍保存", "PhotoTriggerGate 触发模块。"],
        ["演示完善", "桌面脚本、网页地址、视频流接口和报告整理", "可演示、可说明、可复现的作品包。"],
    ])

    heading(doc, "第二部分  系统组成及功能说明", 1)
    heading(doc, "整体介绍", 2)
    para(doc, "系统采用分层结构：硬件层负责图像和触发信号输入，算法层负责模型推理和后处理，决策层负责类别到路线的映射，服务层负责网页展示和接口输出，执行层预留给后续气缸、拨料机构或 PLC。各模块之间通过图像帧、检测结果、触发状态和 JSON 状态数据连接，便于单独调试，也便于后续扩展。")
    table(doc, ["流程节点", "输入", "处理", "输出"], [
        ["光电门/连续模式", "物料到位信号或连续视频帧", "判断是否需要本帧推理", "触发帧或普通预览帧。"],
        ["MIPI 摄像头", "IMX219 原始画面", "RDK MIPI 管线采集与缩放", "640×480 BGR 图像。"],
        ["YOLOv8 推理", "图像帧、模型文件、类别表", "ONNX 或 BPU 后端推理 + NMS", "目标框、类别、置信度。"],
        ["分拣决策", "最高置信度目标或选中目标", "SORT_RULES 路线映射", "A/NG/B 路线和动作标签。"],
        ["实时监测", "图像、检测框、状态信息", "绘制叠加画面并编码 JPEG", "网页画面、MJPEG、快照。"],
        ["外部输出", "分拣 JSON 数据", "TCP 或后续 IO 输出", "执行机构控制数据。"],
    ])

    heading(doc, "硬件系统介绍", 2)
    para(doc, "硬件系统以 RDK X5 为边缘计算核心，连接 IMX219 MIPI 摄像头完成视觉采集。光电门安装在摄像头检测区域前方，当密封圈进入指定位置时产生电平变化。执行机构部分目前以接口预留为主，后续可使用气缸、电磁阀、拨料舵机、传送带控制器或 PLC 接收 A/NG/B 路线结果。")
    table(doc, ["硬件模块", "功能", "关键注意事项"], [
        ["RDK X5", "运行相机采集、模型推理和 Web 服务", "服务端口为 8090，板端工程路径为 /userdata/rdkstudio/projects/studio-default-project/MyYoloProject。"],
        ["IMX219 MIPI 摄像头", "提供实时图像输入", "已验证 sensor 为 imx219-1920x1080-30fps，输出 640×480。"],
        ["光电门", "检测密封圈是否到达拍照位置", "需确认 NPN/PNP、常开/常闭、有效电平和响应时间。"],
        ["电平转换/隔离", "保护 RDK X5 GPIO", "工业 12V/24V 光电门不能直接接 GPIO，应使用光耦或电平转换。"],
        ["执行机构", "完成物理分拣动作", "可按 A/NG/B 路线控制气缸、吹气阀或拨料机构。"],
    ])
    image(doc, "rdk_mipi_snapshot_latest.jpg", "图2 MIPI 摄像头实时采集画面", 12.4)

    heading(doc, "软件系统介绍", 2)
    para(doc, "软件系统以 scripts/rdk/vision_grasp_service.py 为核心。该服务在一个进程内完成摄像头读取、模型加载、实时推理、结果绘制、状态缓存、HTTP 响应和触发抓拍。启动脚本 scripts/rdk/rdk_realtime_monitor.sh 负责选择模型、设置阈值、释放端口、打印访问地址，并将光电门相关环境变量传入服务。")
    table(doc, ["软件模块", "关键文件/接口", "输入", "输出"], [
        ["相机封装", "camera_rdk_mipi.py", "MIPI 参数", "实时图像帧。"],
        ["检测服务", "vision_grasp_service.py", "模型、类别表、图像帧", "检测目标和叠加画面。"],
        ["启动脚本", "rdk_realtime_monitor.sh", "BACKEND、MODEL、CONF", "ONNX 或 BPU 实况监测服务。"],
        ["光电门输入", "PhotoTriggerGate / hardware_io.py", "GPIO、文件或仿真信号", "触发状态和抓拍事件。"],
        ["网页接口", "/、/stream.mjpg、/snapshot_raw.jpg、/api/status", "浏览器或上位机请求", "网页、视频流、图片和 JSON。"],
        ["分拣输出", "SORT_RULES / TCP JSON 预留", "检测类别", "路线、动作、坐标和置信度。"],
    ])
    code(doc, """
# 打开 ONNX 实况分拣
BACKEND=onnx /home/sunrise/Desktop/rdk_realtime_monitor.sh

# 打开 BPU .bin 实况分拣
BACKEND=bpu /home/sunrise/Desktop/rdk_realtime_monitor.sh

# 打开光电门触发模式
PHOTO_TRIGGER_ENABLE=1 PHOTO_TRIGGER_BACKEND=sysfs PHOTO_TRIGGER_PIN=<gpio> PHOTO_TRIGGER_DELAY=0.15 BACKEND=onnx /root/Desktop/rdk_realtime_monitor.sh
""")

    heading(doc, "模型与分拣逻辑说明", 2)
    para(doc, "模型类别与分拣路线在服务端固定映射，保证显示、接口和执行机构使用同一套规则。当前检测类别 0、1、2 分别对应 black_seal、defect、seal；分拣路线分别为 A、NG、B。实际分拣时可优先取置信度最高目标，也可在后续加入 ROI 限定、中心点排序或多目标队列，以适配输送带连续来料场景。")
    table(doc, ["类别编号", "类别名称", "分拣路线", "工程含义"], [
        ["0", "black_seal", "A", "黑色密封圈或指定颜色件进入 A 路。"],
        ["1", "defect", "NG", "缺陷件进入不合格路线，便于剔除或复检。"],
        ["2", "seal", "B", "合格普通密封圈进入 B 路。"],
    ])

    heading(doc, "光电门触发模块说明", 2)
    para(doc, "光电门模块的核心作用是让推理动作与物料到位信号同步。开启 PHOTO_TRIGGER_ENABLE 后，系统仍会持续显示实时画面，但不会每帧都执行检测；只有当 PhotoTriggerGate 判断触发条件满足时，才在设定延时后取当前帧进行推理、绘制结果、输出分拣路线，并保存原图和检测图。这样可以避免同一密封圈在镜头下被多次统计，也能降低板端计算压力。")
    table(doc, ["参数", "示例值", "作用"], [
        ["PHOTO_TRIGGER_BACKEND", "sysfs / gpiod / file / sim", "选择真实 GPIO、文件模拟或仿真触发。"],
        ["PHOTO_TRIGGER_EDGE", "rising", "选择上升沿、下降沿、双边沿或电平触发。"],
        ["PHOTO_TRIGGER_DELAY", "0.15", "光电门触发后等待物料到达画面中心再拍照。"],
        ["PHOTO_TRIGGER_DEBOUNCE", "0.03", "滤除机械抖动或电平毛刺。"],
        ["PHOTO_TRIGGER_COOLDOWN", "0.4", "避免同一物料短时间内重复触发。"],
        ["PHOTO_TRIGGER_ACTIVE_LOW", "1", "适配低电平有效的传感器输出。"],
    ])

    heading(doc, "第三部分  完成情况及性能参数", 1)
    heading(doc, "整体介绍", 2)
    para(doc, "目前作品已经完成从训练模型到板端实时运行的主要链路。ONNX 后端可稳定显示检测框和分拣结果，适合作为现场演示主模式；BPU .bin 后端已完成模型加载和推理链路验证，实时性更高，但存在量化后置信度偏低的问题。光电门触发模块已完成代码集成和本地语法检查，下一步需要根据真实光电门型号、GPIO 编号和电气连接完成板端实物联调。")
    table(doc, ["验证项", "完成状态", "验证结论"], [
        ["MIPI 实时采集", "完成", "IMX219 cam2 参数稳定，能输出 640×480 画面。"],
        ["ONNX 实况检测", "完成", "检测置信度高，实测 defect 可达约 0.97。"],
        ["BPU .bin 实况检测", "跑通", "约 8 FPS，但量化置信度约 0.0199，需继续优化。"],
        ["网页实时监测", "完成", "8090 端口可访问 Web UI、MJPEG、snapshot 和 status API。"],
        ["桌面一键启动", "完成", "板端桌面脚本可打开实时监测服务。"],
        ["光电门触发拍照", "代码完成", "支持多种输入后端，真实 GPIO 需现场接线验证。"],
    ])

    heading(doc, "工程成果", 2)
    para(doc, "工程成果包括模型文件、RDK Studio 工程、板端实时监测脚本、网页端可视化界面、ONNX/BIN 双后端切换逻辑、分拣路线映射和光电门触发抓拍代码。报告中保留训练曲线、验证集预测图、板端实时采集图和 BPU 检测图，能够从训练、部署、运行和问题分析四个角度展示作品完成度。")
    image(doc, "runs/seal_yolov8n_split/results.png", "图3 YOLOv8 训练过程指标曲线", 14.0)
    image(doc, "runs/seal_yolov8n_split/val_batch1_pred.jpg", "图4 验证集预测结果示例", 13.0)
    image(doc, "rdk_bin_precise_conf010.jpg", "图5 BPU .bin 后端检测链路示例", 12.4)

    heading(doc, "特性成果", 2)
    table(doc, ["成果类别", "当前表现", "后续改进方向"], [
        ["识别准确性", "ONNX 后端置信度高，适合展示识别效果", "扩大数据集，补充不同姿态、光照和缺陷类型。"],
        ["实时性", "BPU 后端帧率更高，约 8 FPS", "重新校准量化流程，提升 .bin 检测置信度。"],
        ["可操作性", "桌面脚本与网页界面降低演示门槛", "增加开机自启动和运行状态日志。"],
        ["可集成性", "状态 API 与 TCP 输出预留可接外部设备", "增加 PLC/串口/GPIO 输出模块。"],
        ["触发检测", "已实现光电门触发抓拍与结果保存", "完成真实传感器接线和现场节拍测试。"],
    ])

    heading(doc, "第四部分  总结", 1)
    heading(doc, "可扩展之处", 2)
    bullets(doc, [
        "优化 BPU .bin 模型：重新选择代表性校准集，核对 BGR/RGB、归一化、输入布局和输出后处理，解决置信度偏低问题。",
        "完善硬件闭环：接入真实光电门、电平转换和执行机构，实现从识别结果到物理分拣动作的闭环。",
        "增强数据记录：将触发图片、类别、置信度、路线、时间戳和运行状态写入 CSV 或 SQLite，便于追溯。",
        "扩充样本覆盖：增加污渍、遮挡、反光、偏转、重叠和多目标样本，提高模型对现场变化的适应能力。",
        "优化人机界面：增加累计计数、NG 比例、最近抓拍列表、模型后端显示和故障提示。"
    ])

    heading(doc, "心得体会", 2)
    para(doc, "本作品的开发过程说明，边缘视觉分拣不是单独训练一个模型就能完成的任务，而是由数据、模型、相机、嵌入式部署、网页监测、外部接口和现场电气安全共同组成的系统工程。ONNX 后端验证了模型本身具备较好的识别能力，而 BPU .bin 后端暴露出量化转换后置信度下降的问题，这使项目更接近真实工程：不仅要能运行，还要能解释问题来源并提出优化路径。")
    para(doc, "光电门触发模块的加入，使系统从“摄像头连续看画面”进一步升级为“物料到位再检测”的生产节拍模式。该设计能够减少重复识别、降低无效推理次数，也为后续与输送线、气缸、电磁阀和 PLC 联动奠定基础。通过本作品，可以较完整地展示 RDK X5 在小型工业视觉分拣中的应用流程和工程价值。")

    heading(doc, "第五部分  参考文献", 1)
    for ref in [
        "[1] Ultralytics. YOLOv8 Documentation.",
        "[2] D-Robotics. RDK X5 User Manual and BPU Model Deployment Guide.",
        "[3] ONNX Runtime Documentation.",
        "[4] OpenCV Documentation: Video Capture and Image Processing.",
        "[5] Python Software Foundation. Python 3 Standard Library Documentation.",
        "[6] Open Neural Network Exchange. ONNX Model Format Specification.",
    ]:
        p = doc.add_paragraph()
        r = p.add_run(ref)
        set_font(r, size=10)

    doc.save(OUT_DOCX)


def build_md() -> None:
    text = """# 基于 RDK X5 和 YOLOv8 的密封圈实时分拣机器人（精细化版）

本稿为 Word 报告的同步 Markdown 源稿。正式提交以同名 docx 为准。

## 精细化重点

- 补充了作品背景、应用场景和工程价值。
- 细化了系统分层架构、硬件模块、软件模块和接口输入输出。
- 增加了 ONNX 与 BPU .bin 后端对比、量化问题分析和优化方向。
- 细化了光电门触发拍照模块的参数、流程和接线安全注意事项。
- 补充了完成情况、性能参数、工程成果、可扩展方向和心得体会。
"""
    OUT_MD.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    build_md()
    build_docx()
    print(OUT_MD)
    print(OUT_DOCX)

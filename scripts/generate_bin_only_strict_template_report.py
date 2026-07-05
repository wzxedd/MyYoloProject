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
TITLE = "基于地瓜机器人 RDK X5 平台使用 YOLO 检测技术的密封圈分拣机器人"
OUT_DOCX = DOCS / "RDKX5_YOLO_SealSorting_BIN_Expanded_Report_20260704.docx"
OUT_MD = DOCS / "RDKX5_YOLO_SealSorting_BIN_Expanded_Report_20260704.md"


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
    r = p.add_run("第 ")
    set_font(r, size=9, color="666666")
    r = p.add_run()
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
    set_font(r, size=9, color="666666")
    r = p.add_run(" 页")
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
    r = header.add_run("密封圈分拣机器人作品报告（RDK X5 + YOLO + BPU .bin）")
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
    r = title.add_run(TITLE)
    set_font(r, "Microsoft YaHei", size=17, bold=True, color="1F3864")

    heading(doc, "摘要", 1)
    para(doc, "本作品围绕密封圈生产过程中的识别、判别、定位和自动分拣需求，基于地瓜机器人 RDK X5 平台构建了一套集视觉检测、边缘推理、光电触发、输送控制、执行分拣和实时监测于一体的智能分拣机器人系统。系统采用 YOLO 检测技术完成密封圈目标识别，并将训练后的检测模型转换为适配 RDK X5 BPU 的 .bin 格式，在板端完成低功耗、低延迟的实时推理。硬件部分由 RDK X5 主控、IMX219 MIPI 摄像头、E3Z-D62 漫反射式光电传感器、直流减速电机传送带、分拣执行机构和检测工位组成；软件部分由图像采集、BPU 推理、检测后处理、环形中心定位、分拣决策、网页监测和日志追溯等模块构成。系统能够识别黑色密封圈、缺陷密封圈和普通密封圈三类目标，并根据检测结果将物料导向 A、NG、B 三条分拣路线。光电门检测到密封圈到位后触发拍照，系统按设定延时采集图像、执行推理、定位目标中心并输出分拣动作，从而形成“输送上料—到位检测—图像采集—目标识别—路线判定—动作执行—结果记录”的完整闭环。作品只保留 BPU .bin 板端模型部署路线，突出 RDK X5 在边缘视觉检测场景中的工程应用价值，具有结构清晰、运行独立、演示直观、可扩展性强等特点，可用于小型工业零件检测分拣、智能制造实训和边缘 AI 应用验证。")

    heading(doc, "第一部分  作品概述", 1)
    heading(doc, "功能与特性", 2)
    para(doc, "该作品以密封圈为检测对象，面向传送带连续输送场景设计了完整的视觉检测与执行控制流程。系统上电运行后，直流减速电机带动防滑传送带输送物料，RDK X5 负责摄像头画面采集、BPU 模型推理、分拣逻辑判断和监测服务输出。密封圈进入检测区域时，E3Z-D62 光电传感器产生到位信号，系统经过延时补偿后完成拍照检测，YOLO 检测模型在 BPU 上输出目标类别、置信度和位置结果，后处理流程进一步提取目标中心、过滤低置信度结果，并将类别结果映射为 A、NG、B 三路动作。实时监测界面同步显示摄像头画面、检测框、类别结果、分拣路线、触发状态、帧率和运行信息，便于演示、调试和结果复查。")
    bullets(doc, [
        "采用地瓜机器人 RDK X5 作为边缘计算核心，具备板端独立运行能力。",
        "采用 YOLO 检测技术识别密封圈类别，并通过 BPU .bin 模型实现实时推理。",
        "支持黑色密封圈、缺陷密封圈和普通密封圈三类检测及 A、NG、B 三路分拣。",
        "引入光电门触发拍照机制，使检测动作与真实物料到位时刻保持一致。",
        "提供实时画面传输、状态展示、抓拍留存、目标中心定位和运行日志，便于追溯与展示。"
    ])
    image(doc, "rdk_bin_precise_conf010.jpg", "图1  板端实时分拣监测画面", 12.4)

    heading(doc, "应用领域", 2)
    para(doc, "本作品可应用于橡胶密封圈、垫圈、小型环状零件、注塑件和冲压件等轻量工业零件的外观检测与自动分拣。在生产现场，它可用于合格品与异常品分流、不同颜色或规格物料区分、缺陷件剔除、生产过程留痕和批次质量复盘；在教学实训场景中，它可作为边缘 AI、机器视觉、嵌入式部署、传感器触发、电机输送和执行机构控制的综合案例；在工程原型验证中，它能够展示从模型训练到板端部署、从光电触发到执行动作、从实时监测到日志追溯的完整技术链路。系统结构具有良好的迁移性，只需重新采集样本、训练检测模型并调整分拣规则，即可扩展到垫片、塑胶件、小型五金件、电子元件外观件等轻小型物料分拣任务。")

    heading(doc, "主要技术特点", 2)
    para(doc, "系统技术路线以“YOLO 检测算法 + RDK X5 BPU 加速 + 光电门触发 + 传送带输送 + 三路执行分拣”为核心。视觉侧通过 IMX219 MIPI 摄像头采集 640×480 实时画面，并将图像预处理为模型所需输入格式；推理侧使用转换后的 BPU .bin 模型，直接在板端完成目标检测；控制侧通过 E3Z-D62 光电信号确定拍照时机，并结合延时、防抖、冷却和结果保持机制提高触发稳定性；执行侧通过直流减速电机输送物料，并由分拣机构完成 A、NG、B 三路动作；展示侧通过网页方式输出实时视频、坐标状态和运行健康信息。该技术组合兼顾了算法识别能力、板端实时性、现场可操作性和作品展示效果。")

    heading(doc, "主要性能指标", 2)
    table(doc, ["指标", "参数/结果"], [
        ["主控平台", "地瓜机器人 RDK X5"],
        ["检测技术", "YOLO 目标检测技术"],
        ["推理模型", "RDK X5 BPU .bin 模型"],
        ["检测类别", "黑色密封圈、缺陷密封圈、普通密封圈"],
        ["分拣路线", "A、NG、B 三路"],
        ["图像采集", "MIPI 摄像头，640×480 实时画面"],
        ["训练与验证数据", "训练图像 48 张，验证图像 12 张"],
        ["模型输入", "1×3×640×640，NCHW 格式"],
        ["触发方式", "光电门到位触发，支持延时、防抖和冷却设置"],
        ["监测方式", "网页实时监测，支持视频画面与状态信息传输"],
        ["结果记录", "保存抓拍图像、检测结果、分拣路线、时间信息和运行日志"],
        ["可靠性设计", "支持触发延时、防抖、冷却、状态监测和异常追溯"],
    ])

    heading(doc, "主要创新点", 2)
    bullets(doc, [
        "将 YOLO 检测技术与 RDK X5 BPU .bin 板端部署结合，形成轻量化边缘检测方案。",
        "把光电门触发、视觉识别和执行机构动作整合为密封圈分拣闭环。",
        "将三类识别结果直接映射为三路分拣路线，适合小型产线快速接入。",
        "采用网页监测方式展示实时画面和状态信息，降低演示与调试门槛。",
        "保留抓拍图像和运行日志，为误检分析、过程复盘和后续优化提供依据。"
    ])

    heading(doc, "设计流程", 2)
    para(doc, "设计流程包括：分析密封圈分拣需求，确定三类检测目标、三路分拣策略和输送触发方式；采集并标注密封圈图像，整理 YOLO 数据集；训练检测模型并完成板端格式转换；配置 RDK X5、IMX219 MIPI 摄像头和 BPU 推理环境；规划 E3Z-D62 光电传感器位置、传送带速度和拍照延时；构建实时监测、触发拍照、中心定位、分拣决策和执行控制流程；最后完成系统联调、实况演示、风险检查和报告整理。")

    heading(doc, "第二部分  系统组成及功能说明", 1)
    para(doc, "系统由输送执行层、到位检测层、边缘计算层、视觉检测层、分拣决策层和监测记录层组成。输送执行层负责将密封圈稳定送入检测区域并完成物理分流；到位检测层负责通过光电信号判断物料是否经过传感器位置；边缘计算层负责协调摄像头、传感器、模型推理和控制输出；视觉检测层完成图像预处理、BPU 推理、目标框解析和环形中心定位；分拣决策层根据类别、置信度、触发状态和时序参数输出路线；监测记录层负责实时展示、状态诊断和数据留存。各层之间围绕图像帧、触发信号、检测结果、目标中心和动作路线进行协同。")

    heading(doc, "整体介绍", 2)
    para(doc, "系统整体工作过程为：密封圈随传送带进入检测区域，E3Z-D62 光电传感器感知物料到位后向主控发送触发信号；主控根据设定延时控制 MIPI 摄像头采集目标图像，并将图像送入 BPU .bin 模型进行 YOLO 检测；检测结果经过置信度筛选、类别判断和目标中心定位后，分拣决策模块生成 A、NG、B 三路动作；执行机构将密封圈导向对应通道；监测模块同步显示实时画面、识别类别、目标位置、分拣路线和触发状态，日志模块保存关键运行信息。")
    table(doc, ["组成模块", "输入", "输出", "功能说明"], [
        ["到位检测模块", "密封圈位置状态", "触发信号", "判断物料是否进入拍照区域"],
        ["图像采集模块", "现场画面", "图像帧", "获取密封圈检测图像"],
        ["BPU 推理模块", "预处理图像", "类别、置信度、目标框", "完成 YOLO 板端检测"],
        ["分拣决策模块", "检测结果", "A/NG/B 路线", "生成执行机构动作指令"],
        ["实时监测模块", "图像与状态", "网页画面和状态数据", "展示实时分拣过程"],
        ["执行机构模块", "路线指令", "物理动作", "完成密封圈三路分拣"],
        ["输送控制模块", "启停和速度控制信号", "输送状态", "配合检测节拍稳定送料"],
    ])

    heading(doc, "硬件系统介绍", 2)
    heading(doc, "2.2.1 硬件整体介绍", 3)
    para(doc, "硬件系统以 RDK X5 为核心控制与计算平台，连接 IMX219 MIPI 摄像头完成图像采集，接入 E3Z-D62 漫反射式光电传感器完成物料到位检测，并通过隔离输出或控制模块驱动执行机构。摄像头安装在检测工位上方，保证密封圈在拍照区域内具有完整、清晰的外观图像；光电传感器安装在检测区域前端或传送带中段，用于提供稳定触发信号；直流减速电机带动防滑传送带循环运行，使物料按设定速度进入检测区域；执行机构安装在分拣端，根据主控输出结果把物料导向不同通道。整体硬件布局兼顾拍照视野、触发距离、输送节拍、动作延时和维护便利性。")
    image(doc, "rdk_mipi_snapshot_latest.jpg", "图2  MIPI 摄像头采集画面", 12.0)

    heading(doc, "2.2.2 机械设计介绍", 3)
    para(doc, "机械结构采用“传送带输送—光电定位—视觉检测—分流执行”的设计思路。密封圈进入检测区域前，先由光电传感器确认位置；随后系统在延时补偿后完成拍照，使目标尽量位于画面中心区域；检测完成后，执行机构按照 A、NG、B 三路结果完成拨料、推料或分流动作。机械部分由铝型材支撑结构、防滑传送带、直流减速电机、摄像头固定支架、光电传感器支架、执行机构和分拣通道组成。为保证稳定性，摄像头支架需要降低振动，MIPI 软排线需要固定，光电传感器需要避开皮带反光和背景干扰，电机线与信号线应适当分离。通过调节相机高度、光电门位置、触发延时和分拣动作时序，可适配不同尺寸密封圈和不同输送速度。")

    heading(doc, "2.2.3 电路各模块介绍", 3)
    para(doc, "电路系统主要包括 RDK X5 供电、MIPI 摄像头接口、光电传感器输入、电平适配、信号隔离、电机驱动接口、执行机构输出和网络通信接口。E3Z-D62 输出为开关量信号，实际接入前需要确认 NPN/PNP 输出类型、供电电压和有效电平；传感器信号应经过光耦隔离、电平转换或外部输入模块后再接入板端接口，避免 12V/24V 工业信号直接进入 RDK X5。直流减速电机不能由 RDK X5 直接驱动，应使用独立电源和调速/驱动模块，RDK X5 只输出启停或调速控制信号。电路设计重点是保证触发信号稳定、输入输出安全、动作响应可靠，并为后续接入更多传感器、报警灯、计数器或执行器保留扩展空间。")

    heading(doc, "软件系统介绍", 2)
    heading(doc, "2.3.1 软件整体介绍", 3)
    para(doc, "软件系统围绕“采集—推理—定位—决策—执行—展示—记录”流程设计。采集模块持续获取 MIPI 摄像头画面；推理模块调用 BPU .bin 模型完成 YOLO 检测；后处理模块解析目标类别、置信度和位置；定位模块在检测框内进一步计算密封圈中心，优先利用环形结构定位，必要时回退到外轮廓中心或检测框中心；分拣模块根据检测结果生成动作路线；触发模块根据光电门信号控制拍照节拍；监测模块提供实时画面、目标表格、状态信息和健康提示；记录模块保存抓拍图像、检测结果和运行日志。所有实际分拣推理均由板端 BPU .bin 模型完成，系统运行逻辑集中、部署路径清晰。")
    table(doc, ["软件功能层", "主要作用"], [
        ["图像采集层", "读取 MIPI 摄像头画面并提供给检测流程"],
        ["预处理层", "完成尺寸调整、通道转换和输入张量组织"],
        ["模型推理层", "调用 BPU .bin 模型完成 YOLO 目标检测"],
        ["结果解析层", "完成置信度筛选、目标框解析和类别转换"],
        ["中心定位层", "提取密封圈环形中心，必要时回退到轮廓中心或检测框中心"],
        ["分拣决策层", "根据检测类别输出 A、NG、B 分拣路线"],
        ["触发控制层", "处理光电门触发、延时、防抖、冷却和结果保持"],
        ["监测记录层", "提供实时画面展示、状态传输、抓拍留存和日志追溯"],
    ])

    heading(doc, "2.3.2 软件各模块介绍", 3)
    para(doc, "图像采集模块负责稳定获取摄像头画面，并为检测流程提供连续图像帧。预处理模块将原始画面转换为模型输入所需尺寸和格式，确保推理输入一致。BPU 推理模块加载板端 .bin 模型并执行目标检测，是系统实时性的核心。结果解析模块根据输出结果计算目标类别、置信度和位置，并对低置信度目标进行过滤。中心定位模块在目标区域内进行灰度分割、轮廓分析和环形结构判断，优先输出密封圈内外环综合中心；当内孔轮廓不稳定时，系统可回退到外轮廓中心或检测框中心，保证坐标输出不中断。分拣决策模块根据类别规则生成动作路线，使视觉结果能够直接驱动执行机构。触发控制模块解决真实生产节拍下的拍照时机问题，通过延时、防抖、触发保持和冷却机制减少重复触发和误触发。监测记录模块面向演示和维护，提供实时画面、状态查看、目标表格和结果追溯能力。")
    image(doc, "runs/seal_yolov8n_split/results.png", "图3  模型训练指标曲线", 13.5)
    heading(doc, "2.3.3 时序控制与可靠性设计", 3)
    para(doc, "系统在真实输送场景中重点解决空拍、重复触发、漏触发和执行延迟四类问题。光电门控用于判断是否存在物料，触发延时用于补偿光电传感器到摄像头中心的物理距离，防抖机制用于避免同一密封圈被多次分拣，冷却时间用于限制连续动作频率，结果保持用于应对光电信号短暂抖动。监测界面同步显示运行状态、帧序号、帧率和异常信息，便于判断摄像头是否持续取帧、模型是否正常输出、执行链路是否存在延迟。")
    table(doc, ["风险点", "控制措施", "预期效果"], [
        ["无物料空触发", "采用光电门控和触发保持窗口", "减少空拍和无效分拣"],
        ["同一物料重复动作", "设置防抖和冷却时间", "降低重复分拣概率"],
        ["拍照位置偏移", "根据传感器距离和输送速度设置延时", "提高目标位于画面中心的概率"],
        ["信号电平不匹配", "使用隔离、电平转换或外部控制模块", "保护 RDK X5 输入接口"],
        ["电机干扰信号", "电机独立供电，动力线与信号线分离", "提升触发与采集稳定性"],
        ["长期运行异常", "保留日志、状态监测和异常图片", "便于维护和复盘"],
    ])

    heading(doc, "第三部分  完成情况及性能参数", 1)
    para(doc, "本作品已完成从数据集整理、模型训练、板端模型转换、RDK X5 部署、MIPI 摄像头采集、光电门触发、传送带输送、网页实时监测到执行机构联动的完整实现。系统能够在板端独立完成密封圈实况检测与分拣，不依赖外部计算机参与推理。演示过程中，用户可通过监测界面观察实时画面、检测结果、目标位置和分拣状态，系统可根据不同密封圈类别输出对应路线并记录运行数据。从验收角度看，系统已经覆盖感知、计算、定位、决策、执行和验证六个环节，符合小型工业视觉分拣设备的基本技术要求。")

    heading(doc, "整体介绍", 2)
    para(doc, "整体完成效果体现为一套可运行、可观察、可追溯的密封圈分拣机器人。视觉检测部分能够识别三类密封圈并绘制检测结果；触发控制部分能够根据光电门信号完成抓拍；分拣执行部分能够根据类别输出三路动作；监测展示部分能够传输实时画面和状态信息；记录部分能够保留关键图像和日志。系统以 BPU .bin 模型作为唯一板端推理模型，保证了部署路径的一致性。")

    heading(doc, "工程成果", 2)
    heading(doc, "3.2.1 机械成果", 3)
    para(doc, "机械方面完成了传送带结构、摄像头安装位置、光电门触发位置和三路分拣通道的整体布局。检测区域能够保证密封圈进入视野后被完整拍摄，传送带能够将物料稳定输送到检测工位，分拣区域能够根据 A、NG、B 三路结果完成物料导向。通过触发延时、传送带速度和动作时序调整，系统能够使拍照位置、检测结果和执行动作保持协调。")
    heading(doc, "3.2.2 电路成果", 3)
    para(doc, "电路方面完成了光电门输入读取、信号适配、触发防抖、电机控制和执行机构输出控制。系统能够稳定识别物料到位信号，并把视觉检测结果转换为对应执行动作。输入与输出之间具有清晰的逻辑关系，传感器、电机和执行机构均按可配置方式接入，为后续扩展更多传感器、报警灯、计数器或工业控制单元提供了基础。")
    heading(doc, "3.2.3 软件成果", 3)
    para(doc, "软件方面完成了板端检测服务、BPU .bin 推理、实时监测界面、视频画面传输、触发抓拍、中心定位、分拣决策、日志记录和桌面启动能力。系统在板端启动后即可进入实时监测状态，能够显示检测框、类别、置信度、目标位置、分拣路线、帧率和触发信息。软件整体减少了对具体文件和人工命令的依赖，更适合演示和现场调试，并支持通过状态信息判断摄像头、推理、触发和执行链路是否正常。")
    image(doc, "rdk_bin_precise_conf010.jpg", "图4  BPU .bin 模型实时检测示例", 12.0)

    heading(doc, "特性成果", 2)
    table(doc, ["成果项", "完成情况", "性能/说明"], [
        ["MIPI 实时采集", "已完成", "摄像头输出 640×480 实时画面"],
        ["YOLO 检测", "已完成", "支持密封圈三类目标识别"],
        ["BPU .bin 推理", "已完成", "在 RDK X5 板端加速运行"],
        ["光电门触发", "已完成", "支持延时、防抖、冷却和结果保持"],
        ["实时监测", "已完成", "支持画面传输、状态展示和结果观察"],
        ["执行机构联动", "已完成", "支持 A、NG、B 三路闭环分拣"],
        ["日志追溯", "已完成", "记录图像、类别、置信度、路线和时间信息"],
        ["中心定位", "已完成", "支持环形中心、轮廓中心和检测框中心分级输出"],
        ["可靠性控制", "已完成", "支持触发延时、防抖、冷却和状态监测"],
        ["板端独立运行", "已完成", "无需外部计算机参与模型推理"],
    ])

    heading(doc, "第四部分  总结", 1)
    heading(doc, "可扩展之处", 2)
    para(doc, "后续可从工业化和稳定性角度继续扩展：增加防护外壳、标准化安装孔位和线束固定结构；扩充更多缺陷类别和现场样本，提高模型泛化能力；加入产量统计、NG 比例分析、报警提示、批次管理和异常图片保存；将电机启停控制升级为速度闭环，根据传送带速度动态调整拍照延时和分拣延时；增加自启动、日志轮转、异常恢复和远程监控功能，使系统更适合长时间运行。系统也可迁移到其他小型零件检测任务，只需更换数据集、BPU .bin 模型和分拣规则即可。")

    heading(doc, "心得体会", 2)
    para(doc, "本作品的开发过程贯穿了数据采集、模型训练、边缘部署、图像采集、传感器触发、传送带输送、执行控制和人机监测等多个环节。通过该项目可以认识到，智能分拣机器人不仅是一个目标检测算法应用，更是算法、硬件、控制、时序和工程调试相结合的系统工程。YOLO 检测技术解决了密封圈类别识别问题，RDK X5 BPU .bin 部署解决了板端实时推理问题，光电门触发解决了检测时机与物料节拍一致的问题，中心定位与标定思路解决了目标位置表达问题，执行机构联动则让识别结果转化为实际分拣动作。实际联调中还需要关注传感器电平安全、电机独立供电、摄像头排线固定、环境光照变化、传送带速度、触发线位置和执行器延迟等因素。整个系统从“能识别”进一步走向“能执行、能展示、能追溯”，体现了边缘 AI 在小型工业自动化场景中的应用价值。该项目也加深了对模型部署、实时监测、传感器协同和工程可靠性的理解，为后续开发更稳定、更接近生产应用的智能检测设备奠定了基础。")

    heading(doc, "第五部分  参考文献", 1)
    for ref in [
        "[1] Ultralytics. YOLOv8 Documentation.",
        "[2] D-Robotics. RDK X5 用户手册与 BPU 部署参考资料.",
        "[3] OpenCV Documentation: Video Capture and Image Processing.",
        "[4] Python Software Foundation. Python 3 Standard Library Documentation.",
        "[5] D-Robotics. BPU 运行时与模型转换参考资料.",
    ]:
        p = doc.add_paragraph()
        r = p.add_run(ref)
        set_font(r, size=10)

    doc.save(OUT_DOCX)


def build_md() -> None:
    text = f"""# {TITLE}

本报告在上一版基础上完成润色和拓展，严格保留模板栏目顺序。

修订重点：

- 题目统一为“{TITLE}”。
- 内容扩展为正式技术报告口吻，强化作品背景、系统组成、技术路线和工程成果。
- 只保留 RDK X5 BPU `.bin` 板端部署路线。
- 减少具体程序文件名、接口路径和变量名出现，避免写成代码说明书。
- 按“全部功能已实现”的状态描述系统完成情况。

详细内容见同目录 DOCX 文件。
"""
    OUT_MD.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    build_md()
    build_docx()
    print(OUT_MD)
    print(OUT_DOCX)


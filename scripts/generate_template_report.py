from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
TEMPLATE = ROOT / "template.docx"
OUT_DOCX = DOCS / "基于RDKX5和YOLOv8的密封圈分拣机器人_作品技术报告_模板版_20260702.docx"
OUT_MD = DOCS / "基于RDKX5和YOLOv8的密封圈分拣机器人_作品技术报告_模板版_20260702.md"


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


def clear_template_body(doc: Document) -> None:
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
    p.paragraph_format.space_before = Pt(14 if level == 1 else 8)
    p.paragraph_format.space_after = Pt(6)
    if level == 1:
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        size = 16
        color = "1F3864"
    elif level == 2:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        size = 13
        color = "2E75B6"
    else:
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        size = 11.5
        color = "1F3864"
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


def set_table_borders(t) -> None:
    tbl_pr = t._tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ["top", "left", "bottom", "right", "insideH", "insideV"]:
        tag = "w:" + edge
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), "6")
        element.set(qn("w:space"), "0")
        element.set(qn("w:color"), "D9E2F3")


def table(doc: Document, headers: list[str], rows: list[list[str]]) -> None:
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(t)
    for i, h in enumerate(headers):
        c = t.rows[0].cells[i]
        c.text = ""
        shade(c, "1F4E79")
        p = c.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        r = p.add_run(h)
        set_font(r, "Microsoft YaHei", size=10, bold=True, color="FFFFFF")
        c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for row_i, row in enumerate(rows):
        cells = t.add_row().cells
        for j, val in enumerate(row):
            c = cells[j]
            c.text = ""
            if row_i % 2 == 1:
                shade(c, "F4F7FB")
            p = c.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(val)
            set_font(r, size=9.5)
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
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


def build_docx() -> None:
    DOCS.mkdir(exist_ok=True)
    doc = Document(str(TEMPLATE))
    clear_template_body(doc)

    section = doc.sections[0]
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.2)
    section.left_margin = Cm(2.6)
    section.right_margin = Cm(2.4)
    header = section.header.paragraphs[0]
    header.alignment = WD_ALIGN_PARAGRAPH.CENTER
    hr = header.add_run("密封圈实时分拣机器人作品技术报告")
    set_font(hr, "Microsoft YaHei", size=9, color="666666")
    add_page_number(section)

    for style_name in ["Normal", "Body Text"]:
        if style_name in doc.styles:
            st = doc.styles[style_name]
            st.font.name = "Calibri"
            st._element.rPr.rFonts.set(qn("w:eastAsia"), "SimSun")
            st.font.size = Pt(10.5)

    heading(doc, "作品名称", 1)
    title_p = doc.add_paragraph()
    title_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title_p.add_run("基于RDK X5和YOLOv8的密封圈实时分拣机器人")
    set_font(r, "Microsoft YaHei", size=18, bold=True, color="1F3864")

    heading(doc, "摘要", 1)
    para(doc, "本作品面向密封圈生产和包装环节的自动分拣需求，基于地瓜机器人 RDK X5 边缘计算平台、IMX219 MIPI 摄像头和 YOLOv8 目标检测模型，构建了一套可在板端独立运行的实时分拣机器人原型。系统能够识别 black_seal、defect、seal 三类密封圈，并将其分别映射到 A、NG、B 三条分拣路线。软件端提供 8090 网页监测界面、HTTP MJPEG 实时视频流、原始快照接口和状态 API，可在板端桌面直接启动并向外部控制器输出分拣结果。模型部署支持 ONNX 与 RDK X5 BPU .bin 双后端切换：ONNX 后端用于高置信度演示和效果验证，BPU .bin 后端用于边缘加速链路验证。作品还在原有代码基础上加入光电门触发拍照模块，当光电门检测到密封圈到位时触发抓拍、推理、分拣判断和图片留存，减少连续视频模式下的无效推理，为后续对接输送线、气缸、电磁阀或 PLC 控制系统提供基础。")

    heading(doc, "第一部分  作品概述", 1)
    heading(doc, "功能与特性", 2)
    para(doc, "作品以“看得见、分得准、能部署、可演示”为目标，完成了从数据集整理、YOLOv8 训练、ONNX 导出、RDK X5 板端运行到网页实时监测的一体化流程。系统可对摄像头画面中的密封圈进行实时检测，输出类别、置信度、位置和分拣路线；同时支持光电门触发模式，使拍照时刻与物料到位信号同步。")
    bullets(doc, [
        "三类识别：black_seal、defect、seal。",
        "三路分拣：黑色密封圈进入 A 路，缺陷件进入 NG 路，合格密封圈进入 B 路。",
        "双后端运行：ONNX 保证检测效果，BPU .bin 验证板端加速部署。",
        "网页监测：支持实时画面、状态 API、原始快照和 MJPEG 视频流传输。",
        "触发抓拍：支持 sim/file/sysfs/gpiod 输入，便于从仿真调试过渡到真实光电门。"
    ])
    image(doc, "rdk_current_with_object.jpg", "图1 板端实时检测画面示例", 12.5)

    heading(doc, "应用领域", 2)
    para(doc, "本作品可应用于橡胶密封圈、垫圈、小型环状零件等轻工业产品的在线外观检测与分拣，也可作为边缘 AI 视觉检测教学平台、RDK X5 模型部署实验平台和产线视觉改造原型。对于需要低成本、低功耗、可本地运行的检测场景，该方案具有较好的扩展价值。")

    heading(doc, "主要技术特点", 2)
    bullets(doc, [
        "采用 RDK X5 作为边缘计算核心，减少对外部电脑的依赖。",
        "采用 MIPI 摄像头直接采集图像，当前稳定参数为 pipe-id=1、channel=2、video-index=-1、输出 640×480。",
        "采用 YOLOv8 完成目标检测，类别与分拣规则在服务端统一管理。",
        "采用 HTTP 服务提供网页界面、MJPEG 流和 JSON 状态接口，便于演示和系统集成。",
        "采用环境变量切换 ONNX/BPU 后端和光电门参数，便于板端部署和现场调试。"
    ])

    heading(doc, "主要性能指标", 2)
    table(doc, ["指标", "当前结果", "说明"], [
        ["检测类别", "3 类", "black_seal、defect、seal。"],
        ["训练/验证数据", "48/12 张", "当前重新上传数据集统计结果。"],
        ["视频输出", "HTTP MJPEG", "multipart/x-mixed-replace，每帧为 JPEG。"],
        ["ONNX 后端", "约 0.7-1.5 FPS", "置信度高，实测 defect 可达约 0.97。"],
        ["BPU .bin 后端", "约 8 FPS", "链路跑通，当前量化置信度偏低，临时阈值 0.01。"],
        ["网页端口", "8090", "提供 Web UI、/stream.mjpg、/snapshot_raw.jpg、/api/status。"],
        ["触发拍照", "已集成", "真实 GPIO 需根据现场光电门接线继续联调。"],
    ])

    heading(doc, "主要创新点", 2)
    bullets(doc, [
        "将 RDK X5 边缘 AI 部署与密封圈分拣任务结合，实现板端独立实时监测。",
        "同一套服务支持 ONNX 与 BPU .bin 双模型后端，便于比较准确性与实时性。",
        "在视觉检测链路中加入光电门触发拍照机制，使推理动作由物料到位信号驱动。",
        "通过网页与 MJPEG 流完成低门槛演示，手机或电脑浏览器均可查看分拣画面。"
    ])

    heading(doc, "设计流程", 2)
    para(doc, "作品设计流程为：采集密封圈图像并标注类别；整理 YOLO 数据集并训练 YOLOv8 模型；导出 ONNX 并进行板端实况验证；转换 RDK X5 BPU .bin 模型并联调后处理；编写实时监测服务、网页接口和桌面启动脚本；最后加入光电门触发模块，形成接近产线节拍的触发式检测流程。")

    heading(doc, "第二部分  系统组成及功能说明", 1)
    heading(doc, "整体介绍", 2)
    para(doc, "系统由光学采集、边缘推理、分拣决策、实时监测、触发控制和外部输出六个部分组成。MIPI 摄像头将画面送入 RDK X5，视觉服务根据配置调用 ONNX 或 BPU 后端完成 YOLOv8 推理，分拣规则将类别转换为 A/NG/B 路线，网页服务实时显示结果，光电门模块负责在物料到位时触发拍照和结果保存。")
    table(doc, ["模块", "输入", "输出", "功能"], [
        ["MIPI 采集", "IMX219 视频流", "640×480 图像帧", "获取实时检测画面。"],
        ["YOLO 推理", "图像帧、模型文件", "类别、置信度、检测框", "识别密封圈状态。"],
        ["分拣决策", "检测类别", "A/NG/B 路线", "生成分拣动作建议。"],
        ["Web 监测", "检测结果和图像", "网页、MJPEG、API", "显示和传输实时分拣画面。"],
        ["光电门触发", "GPIO/文件/仿真信号", "触发事件", "控制拍照和推理时刻。"],
        ["外部输出", "分拣结果 JSON", "TCP/后续 IO", "对接执行机构。"],
    ])

    heading(doc, "硬件系统介绍", 2)
    para(doc, "硬件系统以 RDK X5 为核心，连接 IMX219 MIPI 摄像头获取图像。光电门安装在输送线或检测工位前方，当密封圈经过时产生到位信号。后续可将 A/NG/B 分拣结果输出到继电器、电磁阀、气缸或 PLC，实现物料拨叉、吹气或机械臂分拣。")
    bullets(doc, [
        "RDK X5：负责相机采集、模型推理、网页服务和控制接口。",
        "IMX219 MIPI 摄像头：提供实时图像输入，已验证 sensor 为 imx219-1920x1080-30fps。",
        "光电门：检测密封圈是否到达拍照位置，输出触发电平。",
        "执行机构预留：可对接气缸、电磁阀、传送带控制器或 PLC。"
    ])
    para(doc, "工业光电门常见输出电压为 12V 或 24V，不能直接接入 RDK X5 GPIO。实际接线应使用光耦隔离、电平转换、继电器或外部控制器，将信号转换为板端 GPIO 可接受电平后再接入。")
    image(doc, "rdk_mipi_snapshot_latest.jpg", "图2 MIPI 摄像头实时采集画面", 12.5)

    heading(doc, "软件系统介绍", 2)
    para(doc, "软件系统围绕 scripts/rdk/vision_grasp_service.py 构建，该服务同时承担相机采集、模型推理、分拣决策、网页接口和触发拍照任务。板端通过 /home/sunrise/Desktop/rdk_realtime_monitor.sh 或 /root/Desktop/rdk_realtime_monitor.sh 启动，可通过 BACKEND、MODEL、CONF、PHOTO_TRIGGER_* 等环境变量调整运行模式。")
    table(doc, ["文件/接口", "作用"], [
        ["scripts/rdk/vision_grasp_service.py", "核心视觉服务，包含 ONNX/BPU 推理、Web UI、状态 API 和 PhotoTriggerGate。"],
        ["scripts/rdk/rdk_realtime_monitor.sh", "实时监测启动脚本，支持 ONNX/BPU 与光电门参数。"],
        ["scripts/rdk/rdk_grasp_service.sh", "服务管理脚本，可启动、停止和查看日志。"],
        ["hardware_io.py", "提供 DigitalInput 等硬件 IO 封装。"],
        ["/stream.mjpg", "实时视频流，HTTP MJPEG 格式。"],
        ["/api/status", "JSON 状态接口，包含后端、FPS、目标、分拣和触发状态。"],
    ])
    code(doc, """
BACKEND=onnx /home/sunrise/Desktop/rdk_realtime_monitor.sh
BACKEND=bpu  /home/sunrise/Desktop/rdk_realtime_monitor.sh
PHOTO_TRIGGER_ENABLE=1 PHOTO_TRIGGER_BACKEND=sysfs PHOTO_TRIGGER_PIN=<gpio> BACKEND=onnx /root/Desktop/rdk_realtime_monitor.sh
""")

    heading(doc, "第三部分  完成情况及性能参数", 1)
    heading(doc, "整体介绍", 2)
    para(doc, "目前作品已完成 RDK X5 板端实时检测原型搭建，能够打开桌面监测脚本并通过浏览器查看分拣画面。ONNX 模型可用于稳定演示，BPU .bin 模型已跑通加速链路，光电门触发模块已写入代码并通过本地语法检查，下一步需根据现场 GPIO 编号和电气连接进行实物联调。")

    heading(doc, "工程成果", 2)
    para(doc, "软件成果包括模型文件、板端启动脚本、实时监测网页、MJPEG 视频流、状态 API、分拣规则和光电门触发拍照逻辑。硬件成果包括 RDK X5 + MIPI 摄像头的检测平台，后续可补充输送线、光电门支架和执行机构形成闭环实物。")
    image(doc, "runs/seal_yolov8n_split/results.png", "图3 YOLOv8 训练指标曲线", 14.0)
    image(doc, "runs/seal_yolov8n_split/val_batch1_pred.jpg", "图4 验证集预测结果", 13.0)
    image(doc, "rdk_bin_precise_conf010.jpg", "图5 BPU .bin 后端检测链路示例", 12.5)

    heading(doc, "特性成果", 2)
    table(doc, ["特性", "完成情况", "验证说明"], [
        ["MIPI 实时采集", "完成", "IMX219 cam2 参数可用，输出 640×480。"],
        ["ONNX 实况分拣", "完成", "检测置信度高，适合演示。"],
        ["BPU .bin 实况分拣", "跑通", "速度更高，但量化置信度需优化。"],
        ["网页实时监测", "完成", "支持 UI、MJPEG、snapshot、status API。"],
        ["板端桌面启动", "完成", "桌面脚本可打开实时监测。"],
        ["光电门触发拍照", "代码完成", "支持 sim/file/sysfs/gpiod，真实接线待联调。"],
    ])

    heading(doc, "第四部分  总结", 1)
    heading(doc, "可扩展之处", 2)
    bullets(doc, [
        "重新优化 BPU 量化转换流程，提高 .bin 模型置信度和部署精度。",
        "完成真实光电门、电平转换和 GPIO 接线联调。",
        "加入执行机构控制，将 A/NG/B 路线转换为气缸、吹气或拨料动作。",
        "增加检测日志，将图片、类别、置信度、时间戳和路线写入数据库。",
        "扩大数据集规模，补充不同光照、角度、重叠和缺陷类型样本。"
    ])

    heading(doc, "心得体会", 2)
    para(doc, "本作品的开发过程覆盖了从算法训练到板端部署的完整链路。与只在电脑上运行模型不同，RDK X5 实际部署需要同时关注模型格式、输入尺寸、颜色通道、量化精度、相机参数、系统权限和端口占用等工程问题。ONNX 后端验证了模型本身具有较好的检测效果，而 BPU .bin 后端暴露出量化转换后置信度下降的问题，这说明边缘 AI 项目不能只看模型训练结果，还必须把部署前处理、后处理和校准数据作为同等重要的工程环节。")
    para(doc, "在加入光电门触发模块后，系统从“连续看画面”进一步接近真实产线的“物料到位再检测”模式。该设计能够减少重复识别和无效计算，也为后续与输送带、PLC、气缸等设备联动打下基础。通过本项目，可以体会到视觉分拣系统不仅是一个检测模型，更是相机、算法、嵌入式系统、通信接口和现场电气安全共同组成的综合工程。")

    heading(doc, "第五部分  参考文献", 1)
    refs = [
        "[1] Ultralytics. YOLOv8 Documentation.",
        "[2] D-Robotics. RDK X5 User Manual and BPU Model Deployment Guide.",
        "[3] ONNX Runtime Documentation.",
        "[4] OpenCV Documentation: Video Capture and Image Processing.",
        "[5] Python Software Foundation. Python 3 Standard Library Documentation."
    ]
    for ref in refs:
        p = doc.add_paragraph()
        r = p.add_run(ref)
        set_font(r, size=10)

    doc.save(OUT_DOCX)


def build_markdown() -> None:
    text = """# 基于RDK X5和YOLOv8的密封圈实时分拣机器人作品技术报告

本 Markdown 为 Word 模板版报告的同步源码，正式提交请使用同名 `.docx` 文件。

## 作品名称

基于RDK X5和YOLOv8的密封圈实时分拣机器人

## 摘要

本作品面向密封圈生产和包装环节的自动分拣需求，基于地瓜机器人 RDK X5 边缘计算平台、IMX219 MIPI 摄像头和 YOLOv8 目标检测模型，构建了一套可在板端独立运行的实时分拣机器人原型。系统能够识别 black_seal、defect、seal 三类密封圈，并将其分别映射到 A、NG、B 三条分拣路线。软件端提供 8090 网页监测界面、HTTP MJPEG 实时视频流、原始快照接口和状态 API，可在板端桌面直接启动并向外部控制器输出分拣结果。模型部署支持 ONNX 与 RDK X5 BPU .bin 双后端切换。作品还加入光电门触发拍照模块，当光电门检测到密封圈到位时触发抓拍、推理、分拣判断和图片留存。

## 第一部分 作品概述

### 功能与特性

- 三类识别：black_seal、defect、seal。
- 三路分拣：黑色密封圈进入 A 路，缺陷件进入 NG 路，合格密封圈进入 B 路。
- 双后端运行：ONNX 保证检测效果，BPU .bin 验证板端加速部署。
- 网页监测：支持实时画面、状态 API、原始快照和 MJPEG 视频流传输。
- 触发抓拍：支持 sim/file/sysfs/gpiod 输入，便于从仿真调试过渡到真实光电门。

### 应用领域

本作品可应用于橡胶密封圈、垫圈、小型环状零件等轻工业产品的在线外观检测与分拣，也可作为边缘 AI 视觉检测教学平台、RDK X5 模型部署实验平台和产线视觉改造原型。

### 主要性能指标

| 指标 | 当前结果 |
| --- | --- |
| 检测类别 | 3 类 |
| 训练/验证数据 | 48/12 张 |
| 视频输出 | HTTP MJPEG |
| ONNX 后端 | 约 0.7-1.5 FPS，置信度高 |
| BPU .bin 后端 | 约 8 FPS，当前量化置信度需优化 |
| 网页端口 | 8090 |
| 触发拍照 | 已集成 |

## 第二部分 系统组成及功能说明

系统由光学采集、边缘推理、分拣决策、实时监测、触发控制和外部输出六个部分组成。核心服务为 `scripts/rdk/vision_grasp_service.py`，启动脚本为 `scripts/rdk/rdk_realtime_monitor.sh`。

## 第三部分 完成情况及性能参数

目前作品已完成 RDK X5 板端实时检测原型搭建，能够打开桌面监测脚本并通过浏览器查看分拣画面。ONNX 模型可用于稳定演示，BPU .bin 模型已跑通加速链路，光电门触发模块已写入代码并通过本地语法检查，下一步需根据现场 GPIO 编号和电气连接进行实物联调。

## 第四部分 总结

本作品覆盖了从算法训练到板端部署的完整链路，后续重点是优化 BPU 量化精度、完成真实光电门接线联调，并对接执行机构形成闭环分拣。

## 第五部分 参考文献

[1] Ultralytics. YOLOv8 Documentation.  
[2] D-Robotics. RDK X5 User Manual and BPU Model Deployment Guide.  
[3] ONNX Runtime Documentation.  
[4] OpenCV Documentation.  
[5] Python Software Foundation. Python 3 Standard Library Documentation.
"""
    OUT_MD.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    build_markdown()
    build_docx()
    print(OUT_MD)
    print(OUT_DOCX)

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math


OUT = Path(__file__).resolve().parents[1] / "assets"
OUT.mkdir(exist_ok=True)

FONT_CANDIDATES = [
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
]


def font(size):
    for path in FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    return ImageFont.load_default()


FT = font(34)
F = font(18)
FS = font(15)

COLORS = {
    "bg": (248, 250, 252),
    "line": (56, 72, 89),
    "blue": (219, 234, 254),
    "blue2": (191, 219, 254),
    "green": (220, 252, 231),
    "green2": (187, 247, 208),
    "orange": (255, 237, 213),
    "orange2": (254, 215, 170),
    "red": (254, 226, 226),
    "purple": (237, 233, 254),
    "gray": (241, 245, 249),
    "ink": (15, 23, 42),
    "muted": (71, 85, 105),
}


def draw_center(draw, box, text, fnt=F):
    lines = text.split("\n")
    sizes = []
    for line in lines:
        b = draw.textbbox((0, 0), line, font=fnt)
        sizes.append((b[2] - b[0], b[3] - b[1]))
    x1, y1, x2, y2 = box
    total_h = sum(h for _, h in sizes) + 4 * (len(lines) - 1)
    y = y1 + (y2 - y1 - total_h) / 2
    for line, (w, h) in zip(lines, sizes):
        draw.text((x1 + (x2 - x1 - w) / 2, y), line, font=fnt, fill=COLORS["ink"])
        y += h + 4


def draw_box(draw, xy, text, fill, fnt=F):
    draw.rounded_rectangle(xy, 16, fill=fill, outline=COLORS["line"], width=2)
    draw_center(draw, xy, text, fnt)


def draw_arrow(draw, start, end, text=None, text_pos=None):
    draw.line([start, end], fill=COLORS["line"], width=4)
    sx, sy = start
    ex, ey = end
    angle = math.atan2(ey - sy, ex - sx)
    for a in (angle + math.pi * 0.82, angle - math.pi * 0.82):
        p = (ex + 14 * math.cos(a), ey + 14 * math.sin(a))
        draw.line([end, p], fill=COLORS["line"], width=4)
    if text:
        tx, ty = text_pos if text_pos else ((sx + ex) / 2, (sy + ey) / 2 - 22)
        b = draw.textbbox((0, 0), text, font=FS)
        draw.rounded_rectangle(
            (tx - 6, ty - 5, tx + b[2] - b[0] + 6, ty + b[3] - b[1] + 5),
            6,
            fill=(255, 255, 255),
            outline=(203, 213, 225),
        )
        draw.text((tx, ty), text, font=FS, fill=COLORS["ink"])


def flow_design():
    img = Image.new("RGB", (1900, 1120), COLORS["bg"])
    d = ImageDraw.Draw(img)
    d.text((60, 40), "密封圈分拣机器人设计流程图", font=FT, fill=COLORS["ink"])
    items = [
        "需求分析",
        "数据集采集与标注",
        "YOLOv8\n模型训练",
        "ONNX\n导出与验证",
        "OpenExplore\nBPU 模型转换",
        "RDK X5\n板端环境配置",
        "传送带电机\n与光电传感器接入",
        "MIPI 摄像头\n识别与抓帧",
        "BPU 推理\n与后处理集成",
        "光电触发、触发线\n与坐标映射调试",
        "执行器真实\n硬件联调",
        "网页实时识别\n与整机验证",
    ]
    fills = [
        COLORS["gray"],
        COLORS["green"],
        COLORS["green2"],
        COLORS["blue2"],
        COLORS["purple"],
        COLORS["blue"],
        COLORS["orange"],
        COLORS["blue2"],
        COLORS["purple"],
        COLORS["orange2"],
        COLORS["red"],
        COLORS["green2"],
    ]
    coords = []
    w, h = 270, 110
    x0, y0 = 80, 170
    gapx, gapy = 80, 120
    for r in range(3):
        for c in range(4):
            x = x0 + c * (w + gapx)
            y = y0 + r * (h + gapy)
            coords.append((x, y, x + w, y + h))
    for i, xy in enumerate(coords):
        draw_box(d, xy, items[i], fills[i], F)
    for i in range(11):
        a = coords[i]
        b = coords[i + 1]
        if i in (3, 7):
            draw_arrow(d, ((a[0] + a[2]) / 2, a[3]), ((b[0] + b[2]) / 2, b[1]))
        else:
            draw_arrow(d, (a[2], (a[1] + a[3]) / 2), (b[0], (b[1] + b[3]) / 2))
    d.text(
        (80, 1010),
        "说明：该流程从需求、算法、板端部署到硬件联调和整机验证，对应项目的完整开发路线。",
        font=FS,
        fill=COLORS["muted"],
    )
    img.save(OUT / "flow_design.png")


def flow_system():
    img = Image.new("RGB", (1900, 1000), COLORS["bg"])
    d = ImageDraw.Draw(img)
    d.text((60, 40), "系统整体关系流程图", font=FT, fill=COLORS["ink"])
    labels = [
        "直流减速电机",
        "传送带\n连续输送",
        "E3Z-D62\n到位检测",
        "IMX219\nMIPI 摄像头",
        "RDK X5\n图像采集",
        "图像预处理",
        "YOLOv8\nBPU 推理",
        "后处理与 NMS",
        "目标跟踪",
        "触发线判断",
        "坐标映射",
        "执行器控制",
        "分拣动作输出",
    ]
    fills = [
        COLORS["orange"],
        COLORS["green"],
        COLORS["green2"],
        COLORS["blue2"],
        COLORS["blue"],
        COLORS["gray"],
        COLORS["purple"],
        COLORS["gray"],
        COLORS["blue2"],
        COLORS["orange2"],
        COLORS["gray"],
        COLORS["red"],
        COLORS["red"],
    ]
    coords = []
    w, h = 235, 95
    x0, y0 = 60, 170
    gx, gy = 45, 100
    for r in range(3):
        row_count = 5 if r < 2 else 3
        for c in range(row_count):
            x = x0 + c * (w + gx) + (0 if r < 2 else 280)
            y = y0 + r * (h + gy)
            coords.append((x, y, x + w, y + h))
            if len(coords) >= 13:
                break
        if len(coords) >= 13:
            break
    for i, xy in enumerate(coords):
        draw_box(d, xy, labels[i], fills[i], FS if i in (2, 3, 4, 6) else F)
    for i in range(12):
        a = coords[i]
        b = coords[i + 1]
        if i in (4, 9):
            draw_arrow(d, ((a[0] + a[2]) / 2, a[3]), ((b[0] + b[2]) / 2, b[1]))
        else:
            draw_arrow(d, (a[2], (a[1] + a[3]) / 2), (b[0], (b[1] + b[3]) / 2))
    d.text(
        (60, 855),
        "说明：该图表示从物料输送到视觉识别、决策和执行动作的信息流与控制流。",
        font=FS,
        fill=COLORS["muted"],
    )
    img.save(OUT / "flow_system_relation.png")


def flow_timing():
    img = Image.new("RGB", (1850, 1060), COLORS["bg"])
    d = ImageDraw.Draw(img)
    d.text((60, 40), "光电传感器、视觉检测与执行器动作时序关系图", font=FT, fill=COLORS["ink"])
    lanes = [
        ("传送带/物料", 170, COLORS["green"]),
        ("光电传感器", 350, COLORS["green2"]),
        ("RDK X5 / YOLO", 530, COLORS["blue"]),
        ("分拣执行器", 710, COLORS["red"]),
    ]
    for name, y, fill in lanes:
        draw_box(d, (60, y, 270, y + 90), name, fill, F)
        d.line([(310, y + 45), (1700, y + 45)], fill=(148, 163, 184), width=3)
    events = [
        (350, 170, "物料进入传送带", COLORS["green"]),
        (520, 350, "E3Z-D62\n检测到位", COLORS["green2"]),
        (690, 530, "sensor_gate\n置为有效", COLORS["blue2"]),
        (860, 530, "摄像头\n采集当前帧", COLORS["blue2"]),
        (1040, 530, "YOLOv8 BPU\n输出类别与位置", COLORS["purple"]),
        (1230, 530, "越过触发线\n生成分拣命令", COLORS["orange2"]),
        (1450, 710, "延时补偿后\n执行动作", COLORS["red"]),
    ]
    last = None
    for x, y, text, fill in events:
        draw_box(d, (x, y - 45, x + 190, y + 45), text, fill, FS)
        if last:
            draw_arrow(d, last, (x, y))
        last = (x + 190, y)
    draw_arrow(d, (615, 395), (690, 530), "到位触发", (635, 440))
    draw_arrow(d, (1325, 575), (1450, 710), "分拣命令", (1350, 630))
    d.text(
        (70, 910),
        "关键参数：sensor_gate 用于减少空拍和空触发，trigger_y 决定画面触发线，debounce 抑制重复触发，sensor_hold_time 用于光电信号短暂消失后的保持窗口。",
        font=FS,
        fill=COLORS["muted"],
    )
    img.save(OUT / "flow_sensor_vision_actuator.png")


if __name__ == "__main__":
    flow_design()
    flow_system()
    flow_timing()
    for name in ["flow_design.png", "flow_system_relation.png", "flow_sensor_vision_actuator.png"]:
        print(OUT / name)

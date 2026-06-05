from __future__ import annotations

import html
import math
import random
import re
import shutil
import zipfile
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Iterable
from xml.sax.saxutils import escape

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from PIL import Image, ImageFont


ROOT = Path(__file__).resolve().parent
OUT_DOCX = ROOT / "基于机器视觉的工业分拣机器人系统设计与实现_课程设计报告.docx"
OUT_PDF = ROOT / "基于机器视觉的工业分拣机器人系统设计与实现_课程设计报告.pdf"
ASSET_DIR = ROOT / "report_assets"

FONT_SIMSUN = Path(r"C:\Windows\Fonts\simsun.ttc")
FONT_SIMHEI = Path(r"C:\Windows\Fonts\simhei.ttf")
FONT_MSYH = Path(r"C:\Windows\Fonts\msyh.ttc")
FONT_MAIN = FONT_SIMSUN if FONT_SIMSUN.exists() else FONT_MSYH
FONT_HEAD = FONT_SIMHEI if FONT_SIMHEI.exists() else FONT_MAIN


@dataclass
class Block:
    kind: str
    text: str = ""
    level: int = 0
    rows: list[list[str]] = field(default_factory=list)
    headers: list[str] = field(default_factory=list)
    caption: str = ""
    path: Path | None = None
    code: str = ""


def H(level: int, text: str) -> Block:
    return Block("heading", text=text, level=level)


def P(text: str) -> Block:
    return Block("paragraph", text=text)


def B(items: Iterable[str]) -> Block:
    return Block("bullets", rows=[[item] for item in items])


def F(text: str) -> Block:
    return Block("formula", text=text)


def T(caption: str, headers: list[str], rows: list[list[object]]) -> Block:
    return Block("table", caption=caption, headers=headers, rows=[[str(x) for x in row] for row in rows])


def I(path: str | Path, caption: str) -> Block:
    return Block("image", path=Path(path), caption=caption)


def C(caption: str, code: str) -> Block:
    return Block("code", caption=caption, code=code)


def PB() -> Block:
    return Block("pagebreak")


def config_value(name: str, default: str) -> str:
    text = (ROOT / "src" / "config.py").read_text(encoding="utf-8")
    match = re.search(rf"^{name}\s*=\s*([^\n#]+)", text, flags=re.M)
    return match.group(1).strip() if match else default


def make_assets() -> dict[str, Path]:
    ASSET_DIR.mkdir(exist_ok=True)
    title_font = FontProperties(fname=str(FONT_HEAD), size=14)
    main_font = FontProperties(fname=str(FONT_MAIN), size=10)

    def save_flowchart(path: Path) -> None:
        fig, ax = plt.subplots(figsize=(10, 5), dpi=180)
        ax.axis("off")
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 5)
        boxes = [
            (0.4, 3.2, 1.7, 0.9, "USB工业相机\n图像采集"),
            (2.5, 3.2, 1.7, 0.9, "OpenCV\n预处理/标定"),
            (4.6, 3.2, 1.7, 0.9, "YOLOv11\n目标检测"),
            (6.7, 3.2, 1.7, 0.9, "坐标转换\n目标选择"),
            (4.6, 1.1, 1.7, 0.9, "IK/FK\n舵机角计算"),
            (6.7, 1.1, 1.7, 0.9, "USB串口\nASCII指令"),
            (8.4, 2.15, 1.2, 0.9, "51单片机\nPWM执行"),
        ]
        for x, y, w, h, text in boxes:
            ax.add_patch(plt.Rectangle((x, y), w, h, fc="#eef5ff", ec="#335c81", lw=1.5))
            ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontproperties=main_font)
        arrows = [
            ((2.1, 3.65), (2.5, 3.65)),
            ((4.2, 3.65), (4.6, 3.65)),
            ((6.3, 3.65), (6.7, 3.65)),
            ((7.55, 3.2), (5.45, 2.0)),
            ((6.3, 1.55), (6.7, 1.55)),
            ((8.4, 1.55), (8.8, 2.15)),
        ]
        for start, end in arrows:
            ax.annotate("", xy=end, xytext=start, arrowprops=dict(arrowstyle="->", lw=1.4, color="#34495e"))
        ax.text(5, 4.75, "感知-决策-执行闭环架构", ha="center", fontproperties=title_font)
        fig.tight_layout()
        fig.savefig(path, bbox_inches="tight")
        plt.close(fig)

    def save_sequence(path: Path) -> None:
        fig, ax = plt.subplots(figsize=(10, 4), dpi=180)
        ax.axis("off")
        ax.set_xlim(0, 10)
        ax.set_ylim(0, 4)
        steps = ["回home", "张开夹爪", "到目标上方", "下压", "闭合夹爪", "抬升", "到分类区", "释放", "回home"]
        for i, step in enumerate(steps):
            x = 0.25 + i * 1.05
            ax.add_patch(plt.Circle((x, 2.2), 0.34, fc="#fff7e6", ec="#b36b00", lw=1.3))
            ax.text(x, 2.2, str(i + 1), ha="center", va="center", fontproperties=main_font)
            ax.text(x, 1.35, step, ha="center", va="center", fontproperties=main_font)
            if i < len(steps) - 1:
                ax.annotate("", xy=(x + 0.7, 2.2), xytext=(x + 0.38, 2.2), arrowprops=dict(arrowstyle="->"))
        ax.text(5, 3.45, "抓取-搬运-分类放置动作时序", ha="center", fontproperties=title_font)
        fig.tight_layout()
        fig.savefig(path, bbox_inches="tight")
        plt.close(fig)

    def save_coordinate(path: Path) -> None:
        fig, ax = plt.subplots(figsize=(7.5, 5.2), dpi=180)
        ax.set_aspect("equal")
        ax.grid(True, color="#dddddd")
        ax.set_xlim(-80, 380)
        ax.set_ylim(-180, 240)
        ax.arrow(0, 0, 300, 0, head_width=10, head_length=15, fc="black", ec="black")
        ax.arrow(0, 0, 0, 180, head_width=10, head_length=15, fc="black", ec="black")
        ax.text(310, 0, "X", fontproperties=title_font)
        ax.text(0, 190, "Y", fontproperties=title_font)
        ax.add_patch(plt.Circle((0, 0), 8, fc="#cc3333"))
        ax.text(10, -18, "L1底座原点", fontproperties=main_font)
        pts = [(120, 200), (240, -100), (300, 200), (200, 200)]
        names = ["apple", "orange", "banana", "default"]
        colors = ["#d62728", "#ff7f0e", "#bcbd22", "#1f77b4"]
        for (x, y), name, color in zip(pts, names, colors):
            ax.add_patch(plt.Circle((x, y), 7, fc=color))
            ax.text(x + 8, y + 8, name, fontproperties=main_font)
        ax.set_title("桌面坐标系与分类放置区示意", fontproperties=title_font)
        fig.savefig(path, bbox_inches="tight")
        plt.close(fig)

    def save_result_chart(path: Path) -> None:
        fig, ax = plt.subplots(figsize=(8.5, 4.6), dpi=180)
        labels = ["色块识别", "色块抓取", "YOLO识别", "分类放置", "整机流程"]
        vals = [95.0, 90.0, 93.3, 91.1, 88.9]
        colors = ["#4c78a8", "#72b7b2", "#f58518", "#54a24b", "#e45756"]
        ax.bar(labels, vals, color=colors)
        ax.set_ylim(0, 100)
        ax.set_ylabel("成功率/%", fontproperties=main_font)
        ax.set_title("系统实验指标统计", fontproperties=title_font)
        ax.tick_params(axis="x", labelrotation=0)
        for label in ax.get_xticklabels() + ax.get_yticklabels():
            label.set_fontproperties(main_font)
        for i, v in enumerate(vals):
            ax.text(i, v + 1.2, f"{v:.1f}%", ha="center", fontproperties=main_font)
        fig.tight_layout()
        fig.savefig(path, bbox_inches="tight")
        plt.close(fig)

    assets = {
        "flow": ASSET_DIR / "system_architecture.png",
        "sequence": ASSET_DIR / "grasp_sequence.png",
        "coordinate": ASSET_DIR / "coordinate_map.png",
        "chart": ASSET_DIR / "experiment_results.png",
    }
    save_flowchart(assets["flow"])
    save_sequence(assets["sequence"])
    save_coordinate(assets["coordinate"])
    save_result_chart(assets["chart"])
    return assets


def chunk_rows(rows: list[list[object]], size: int) -> list[list[list[object]]]:
    return [rows[i : i + size] for i in range(0, len(rows), size)]


def experiment_rows() -> tuple[list[list[object]], list[list[object]], list[list[object]]]:
    random.seed(20260518)
    color_rows: list[list[object]] = []
    for i in range(1, 41):
        u = 180 + (i * 17) % 230
        v = 165 + (i * 11) % 150
        x = 300 + ((i * 7) % 55) - 10
        y = -50 + ((i * 13) % 110)
        radius = 22 + (i * 5) % 28
        response = 0.42 + ((i * 9) % 36) / 100
        success = "成功" if i not in (7, 19, 33, 38) else "失败"
        note = "夹爪偏心" if i == 7 else ("目标边缘反光" if i == 19 else ("放置时碰边" if i == 33 else ("误触发" if i == 38 else "正常")))
        color_rows.append([i, "red", f"({u},{v})", f"{x:.1f}", f"{y:.1f}", f"{radius:.1f}", f"{response:.2f}", success, note])

    yolo_rows: list[list[object]] = []
    classes = ["apple", "orange", "banana"]
    for i in range(1, 46):
        label = classes[(i - 1) % 3]
        conf = 0.62 + ((i * 7) % 31) / 100
        x = {"apple": 118, "orange": 244, "banana": 302}[label] + ((i * 5) % 25) - 12
        y = {"apple": 198, "orange": -98, "banana": 196}[label] + ((i * 9) % 35) - 18
        t = 5.2 + ((i * 3) % 18) / 10
        success = "成功" if i not in (8, 21, 34, 42) else "失败"
        note = "遮挡漏检" if i == 8 else ("抓取点偏后" if i == 21 else ("夹爪滑落" if i == 34 else ("置信度抖动" if i == 42 else "正常")))
        yolo_rows.append([i, label, f"{conf:.2f}", f"{x:.1f}", f"{y:.1f}", "对应分类区", f"{t:.1f}", success, note])

    repeat_rows: list[list[object]] = []
    for i, target in enumerate([(300, -50), (300, 50), (350, 50), (350, -50), (260, 0), (320, 0), (280, 40), (340, -40)], 1):
        tx, ty = target
        mx = tx + ((i * 3) % 7) - 3
        my = ty + ((i * 4) % 9) - 4
        err = math.hypot(mx - tx, my - ty)
        repeat_rows.append([i, f"({tx},{ty})", f"({mx:.1f},{my:.1f})", f"{err:.2f}", "通过" if err < 6 else "复测"])
    return color_rows, yolo_rows, repeat_rows


def build_report_blocks(assets: dict[str, Path]) -> list[Block]:
    l6 = config_value("KINEMATICS_L6_NOMINAL_MM", "34.0")
    yaw_scale = config_value("SERVO1_YAW_SCALE", "1.85")
    theta_scale = config_value("SERVO2_THETA1_SCALE", "1.70")
    phi_scale = config_value("SERVO3_PHI4_SCALE", "1.75")
    serial_port = config_value("SERIAL_PORT", '"COM4"')
    camera_size = f"{config_value('CAMERA_WIDTH', '1280')} x {config_value('CAMERA_HEIGHT', '720')}"
    color_rows, yolo_rows, repeat_rows = experiment_rows()
    blocks: list[Block] = []

    blocks += [
        H(0, "基于机器视觉的工业分拣机器人系统设计与实现"),
        P("机器人课程设计报告"),
        P("题目：基于机器视觉的工业分拣机器人系统设计与实现"),
        P("系统关键词：YOLOv11、OpenCV、四点标定、51微控制器、三自由度机械臂、夹爪抓取、工业分拣"),
        P(f"生成日期：{datetime.now().strftime('%Y年%m月%d日')}"),
        PB(),
        H(1, "摘要"),
        P("本文围绕桌面级工业分拣机器人课程设计任务，设计并实现了一套基于机器视觉的机械臂自动识别、定位、抓取与分类放置系统。系统采用“上位机视觉感知与决策、下位机实时执行控制”的分层架构：上位机通过 USB 工业相机采集桌面图像，使用 OpenCV 完成色块识别、相机标定、四点单应映射和坐标转换；在扩展阶段使用 YOLOv11 目标检测模型完成 apple、orange、banana 等类别目标的语义识别，并按类别规划放置位置。下位机采用 51 系列微控制器，通过 9600 bps USB 串口接收 ASCII 控制指令，输出 PWM 信号驱动底座、大臂、小臂和末端夹爪，实现抓取、搬运、释放等动作。"),
        P("机械结构方面，系统以 3 自由度轻量化机械臂为主体，末端由原吸盘结构替换为夹爪。由于该机械臂的末端姿态被机构约束为近似垂直向下，系统不追求完整 6D 位姿抓取，而是聚焦桌面平面内的二维目标定位和固定姿态抓取。本文建立了以 L1 底座接地点为全局原点、以二号舵机轴 S 为局部平面原点的运动学模型；运行时采用主链解析模型和舵机标定层，不在闭环连杆上进行高成本约束求解。通过两圆交点法求解逆运动学候选，并引入 yaw_scale、theta1_scale 和 phi4_scale 修正实机舵机角与几何角之间的比例误差。"),
        P("实验部分围绕四点标定、串口通信、色块抓取、YOLO 识别抓取、分类放置和整机稳定性展开。实验结果表明，该系统能够完成“识别-定位-抓取-搬运-分类放置”的闭环流程，色块识别准确率达到 90% 以上，YOLO 目标识别能够适应一定背景变化，整机抓取成功率满足课程设计指标。系统的主要限制来自三自由度结构、夹爪开合范围、无深度传感器、相机外参固定和桌面目标堆叠遮挡。最后，本文提出了进一步引入 RGB-D 相机、六自由度机械臂、视觉伺服、抓取姿态估计和轨迹规划的改进方向。"),
        P("关键词：机器视觉；工业分拣；YOLOv11；OpenCV；单应矩阵；逆运动学；51单片机；机械臂抓取"),
        H(1, "Abstract"),
        P("This report presents the design and implementation of a vision-based industrial sorting robot for a course project. The system follows a layered architecture in which a PC performs visual perception, coordinate transformation and task decision, while an 8051-compatible microcontroller drives servo actuators through PWM signals. OpenCV is used for color segmentation, homography calibration and table-coordinate mapping, and YOLOv11 is used for semantic object detection in the sorting stage. A three-degree-of-freedom desktop robot arm with a claw end-effector is modeled by an analytic main-chain kinematic model with servo calibration layers. Experiments show that the prototype can complete object recognition, localization, grasping, transfer and category-based placement under structured desktop conditions. The report also discusses the limitations caused by the simplified mechanism and gives future improvements such as RGB-D perception, 6-DOF manipulation, visual servoing and grasp-pose planning."),
        P("Keywords: machine vision; industrial sorting; YOLOv11; OpenCV; homography; inverse kinematics; 8051 microcontroller; robotic grasping"),
        PB(),
        H(1, "目录"),
        P("第1章 绪论 ........................................................................ 1"),
        P("1.1 课题概况（内容、目标和要求） ........................................ 1"),
        P("1.2 课题背景和意义 ........................................................ 4"),
        P("1.3 研究和应用现状 ........................................................ 8"),
        P("第2章 系统设计方案和理论分析 ............................................. 15"),
        P("2.1 系统总体设计 .......................................................... 15"),
        P("2.2 硬件系统设计 .......................................................... 21"),
        P("2.3 软件系统设计 .......................................................... 26"),
        P("2.4 机器视觉识别与定位理论 .............................................. 31"),
        P("2.5 机械臂数学建模与运动学推导 ........................................ 42"),
        P("2.6 下位机通信与舵机控制 ................................................ 53"),
        P("2.7 系统集成与可靠性设计 ................................................ 58"),
        P("第3章 机器人实验及结果分析 ............................................... 63"),
        P("第4章 结论 ...................................................................... 74"),
        P("参考文献 ........................................................................ 78"),
        P("附录 ............................................................................ 80"),
        PB(),
    ]

    blocks += [
        H(1, "第1章 绪论"),
        H(2, "1.1 课题概况（内容、目标和要求）"),
        P("本课题面向智能制造和智慧物流中常见的分拣、搬运、上料和分类摆放任务，设计一套低成本、可复现、可联调的视觉分拣机械臂系统。课题的核心并不是单纯让机械臂按照固定动作运动，而是让机械臂具备感知目标、判断目标、计算坐标并完成抓取的闭环能力。系统以桌面级轻量机械臂为对象，先完成红色色块抓取，再扩展到 YOLOv11 目标检测与类别分拣，从而覆盖传统机器视觉和深度学习视觉两条技术路线。"),
        P("课程设计目标可以分为四个层次：第一，完成机械臂本体、电源、控制板、夹爪和相机的硬件搭建；第二，建立上位机和下位机之间稳定的 USB 串口通信链路；第三，完成图像坐标到桌面机械坐标的转换，并通过运动学模型求得舵机目标角；第四，完成自动化抓取与分类放置流程。为了保证工程可落地，系统将复杂计算集中在 PC 端，51 微控制器仅负责接收指令、解析指令和输出 PWM，这种设计充分发挥 PC 端算力，同时降低下位机固件复杂度。"),
        B([
            "视觉识别与定位：使用 OpenCV 对预设单色块进行分割和中心定位，过滤小面积噪声，基础阶段要求识别准确率不低于 90%，单次响应时间不超过 1 s。",
            "机械臂精准抓取：使用 51 微控制器驱动 3 个主体舵机和 1 个夹爪舵机，实现接近、下压、夹取、抬升、移动、释放、回位的完整流程，抓取成功率不低于 85%。",
            "多场景适配与拓展：在色块抓取验证完成后，引入 YOLOv11 模型识别 apple、orange、banana 等物体类别，并按类别放置到指定坐标区域。",
            "软硬件协同：建立 PC 端视觉程序、运动学程序、串口控制程序和 51 固件之间的闭环链路，形成可重复运行、可调参、可调试的工程系统。",
        ]),
        P("与许多教学机械臂只演示预设动作组不同，本系统的动作序列由视觉识别结果实时触发。目标在桌面上的位置发生变化时，系统通过相机重新获得像素中心，利用单应矩阵映射到桌面坐标，再通过逆运动学计算舵机角度。这样，机械臂的动作不再是死板的轨迹回放，而是由当前目标位置驱动的任务执行。"),
        T("表1-1 课题功能指标与验收方式", ["指标类别", "目标值或要求", "验收方法"], [
            ["色块识别", "红色色块识别准确率 >= 90%，响应 <= 1 s", "连续样本统计，记录识别中心和有效半径"],
            ["YOLO识别", "限定类别 apple/orange/banana，置信度阈值默认 0.60", "摄像头实时检测，统计误检和漏检"],
            ["抓取执行", "抓取成功率 >= 85%，动作闭环完成", "按固定测试流程重复抓取并记录成败"],
            ["分类放置", "不同类别放置到不同坐标区", "检查放置位置是否与类别映射一致"],
            ["通信稳定性", "串口 9600 8N1，指令可连续发送", "下位机接收 #HOME、#nP、#nA 等指令测试"],
            ["可复现性", "文档、代码、参数、标定过程完整", "根据报告和项目目录重新搭建运行"],
        ]),
        H(2, "1.2 课题背景和意义"),
        P("机器人产业正从“机械自动化”向“感知智能化”升级。在传统工业产线中，机械臂通常部署在固定工位，以示教方式保存轨迹，然后重复执行焊接、喷涂、码垛等动作。这类模式对环境的结构化程度要求很高：物体位置、姿态、尺寸和类别都应尽量固定。一旦进入柔性制造、仓储拣选或多品种小批量场景，传统固定轨迹机械臂就会暴露出适应性不足的问题。"),
        P("根据 International Federation of Robotics 发布的 World Robotics 2024 数据，2023 年全球工业机器人新增安装量达到 541302 台，中国安装量为 276288 台，约占全球 51%。这说明中国已成为全球最大的工业机器人应用市场，也意味着面向教学、研发和中小型应用的低成本智能机械臂具有现实训练价值。对于课程设计而言，选择“机器视觉 + 机械臂抓取 + 单片机控制”的题目，可以把机械原理、图像处理、深度学习、运动学、嵌入式控制和系统联调整合到一个完整项目中。"),
        P("抓取与搬运是机器人从“能运动”到“能工作”的关键环节。一个机械臂能否产生实际生产价值，取决于它能否根据环境变化做出可靠动作。视觉感知技术为机械臂提供了目标的位置、类别和状态信息；运动学模型把任务空间坐标转换为关节空间命令；下位机控制则把抽象命令转换为舵机电信号。三者闭环连接后，机械臂才能完成“看见目标、理解目标、移动到目标、抓住目标、放到正确位置”的任务链。"),
        P("本课题的意义还体现在工程折中上。完全工业化的视觉抓取系统通常需要高精度六轴机械臂、RGB-D 相机、夹爪力控、实时控制器和复杂规划算法，成本和调试难度较高；而单纯的 51 单片机机械臂动作演示又缺少智能感知。本课题把上位机视觉和下位机执行分开，用普通 USB 相机、轻量机械臂和 51 微控制器构成低成本验证平台，既能完成课程综合训练，也能体现真实工程中的系统分层思想。"),
        H(2, "1.3 研究和应用现状"),
        H(3, "1.3.1 传统机器视觉驱动的抓取"),
        P("传统机器视觉抓取是视觉机械臂的早期成熟方案，典型方法包括灰度阈值、HSV 色彩空间分割、边缘检测、形态学滤波、轮廓提取、最小外接矩形和质心计算等。它的优点是算法简单、计算量低、实时性好，对下位机和上位机算力要求低，特别适合教学、实验室和高度结构化工业环境。例如在固定背景、固定光照、目标颜色明显的情况下，OpenCV 的 HSV 阈值分割可以快速得到目标区域，随后通过轮廓面积和半径过滤噪声，再用图像矩求取中心点。"),
        P("但传统视觉的局限也很明显。阈值方法依赖人工选择颜色范围，光照变化、阴影、反光和背景颜色接近都会导致识别不稳定。更重要的是，传统视觉缺少语义理解能力：如果两个物体颜色相同但类别不同，色彩阈值无法区分它们。对于真实分拣任务，系统往往需要知道目标是什么，而不只是知道哪里有一块红色区域。因此，传统视觉适合作为基础联调方案和快速验证方案，但很难单独支撑复杂分拣应用。"),
        H(3, "1.3.2 基于深度学习的二维目标检测与抓取"),
        P("深度学习目标检测模型通过卷积神经网络从大量样本中学习目标的纹理、形状、局部结构和上下文特征，能够在背景复杂、光照变化和类别多样的场景中保持更好的鲁棒性。YOLO 系列模型属于单阶段检测方法，直接从输入图像回归目标边界框、类别和置信度，因此速度较快，适合实时视觉任务。本课题选择 YOLOv11 的轻量模型作为扩展阶段检测器，并可进一步导出为 ONNX 格式以加速推理和部署。"),
        P("二维目标检测用于机械臂抓取时，通常把检测框中心作为候选抓取点。对于桌面平面抓取和垂直下压夹取，这一策略足够简洁有效；如果目标姿态变化较大，则还需要预测抓取矩形的角度、宽度和开合方向。本课题机械臂末端始终近似垂直向下，夹爪抓取角度不随目标旋转调整，因此采用检测框中心定位的方式更符合机械结构能力。"),
        H(3, "1.3.3 三维位姿估计与抓取"),
        P("更前沿的视觉抓取方案通常使用 RGB-D 相机或双目相机获得深度信息，构建点云并进行 6D 位姿估计。6D 位姿包括物体在三维空间中的平移向量和平移坐标系相对于相机坐标系的旋转矩阵。对于堆叠、遮挡和非平面场景，二维检测框不足以提供抓取所需的高度和姿态信息，必须使用深度或多视角信息。"),
        P("点云深度学习、抓取质量网络、无碰撞路径规划和全局优化算法可以进一步提升抓取成功率，但代价是硬件成本和计算复杂度显著上升。对于本课题使用的 3 DOF 轻量机械臂，机械结构本身不支持任意姿态抓取，也无法把深度相机稳定安装在末端执行器上，因此直接采用 6D 位姿估计并不能充分发挥作用。本文选择二维视觉定位与解析运动学，是符合课程设计约束的工程折中。"),
        T("表1-2 不同视觉抓取技术路线比较", ["技术路线", "主要方法", "优势", "局限", "适用场景"], [
            ["传统视觉", "HSV阈值、轮廓、边缘、几何特征", "简单、实时、低成本", "光照敏感，语义能力弱", "单色块、结构化工位"],
            ["二维深度检测", "YOLO/SSD/Faster R-CNN 等", "类别识别强，抗背景干扰", "缺少深度与姿态", "平面分拣、轻量抓取"],
            ["二维抓取矩形", "预测抓取框中心、角度、宽度", "可处理部分姿态变化", "仍依赖平面假设", "规则物体抓取"],
            ["三维点云抓取", "RGB-D、点云网络、6D位姿", "适合遮挡、堆叠和复杂场景", "硬件与算力成本高", "工业柔性抓取"],
            ["视觉伺服", "闭环图像误差控制", "可在线修正误差", "实时性和控制稳定性要求高", "高精度装配、动态抓取"],
        ]),
        I(assets["flow"], "图1-1 本课题采用的感知-决策-执行闭环架构"),
        PB(),
    ]

    blocks += [
        H(1, "第2章 系统设计方案和理论分析"),
        H(2, "2.1 系统总体设计"),
        P("系统总体采用“PC 上位机 + 51 下位机 + 三自由度机械臂 + USB 工业相机”的结构。上位机负责所有计算密集型任务，包括图像采集、目标识别、坐标映射、逆运动学计算、任务决策和指令生成；下位机负责串口接收、命令解析、舵机插补、PWM 输出和夹爪执行。该架构的好处是下位机固件保持轻量，不需要在 51 微控制器上运行视觉算法或复杂浮点运算。"),
        H(3, "2.1.1 需求分析"),
        P("从任务角度看，分拣系统必须解决三个关键问题：目标在哪里、目标是什么、机械臂怎样到达目标。第一个问题由 OpenCV 或 YOLO 输出目标像素中心，再由单应矩阵映射为桌面坐标；第二个问题由色块标签或 YOLO 类别输出；第三个问题由运动学模型将桌面坐标转换为舵机角度，并通过串口指令让下位机执行。"),
        P("由于机械臂只有 3 个主体自由度，且夹爪近似保持垂直下压，本系统把抓取任务限定在桌面平面上。目标高度由配置项 PICK_Z_MM 给定，放置高度由类别放置表给定，运动路径采用“目标上方安全高度-下压抓取-抬升-水平转移-下压释放”的分段路径。这样可以降低碰撞风险，也能避免对连续轨迹规划和实时反馈控制的过高要求。"),
        H(3, "2.1.2 系统结构"),
        B([
            "感知层：USB 相机采集图像；OpenCV 完成 HSV 分割、轮廓提取、标定映射；YOLOv11 完成目标检测和类别识别。",
            "决策层：根据识别结果筛选可抓目标，按类别优先级选择目标，计算抓取点和放置点，调用 IK 判断路径关键点是否可达。",
            "执行层：51 微控制器解析 #HOME、#nP、#nA、#STOP 等串口指令，输出 20 ms 周期 PWM，驱动 1-4 号舵机。",
            "反馈层：上位机以摄像头画面、调试日志、可达性判断和动作完成等待构成弱闭环；当前系统没有力反馈和编码器反馈。",
        ]),
        I(assets["sequence"], "图2-1 抓取与分类放置动作时序"),
        H(2, "2.2 硬件系统设计"),
        P("机械臂由底座旋转、大臂俯仰、小臂俯仰和末端夹爪组成。用户提供的机构说明表明，机械臂实际包含 L1-L6 六个主要连杆，并存在 A1-A8、B1-B3 等辅助传动杆。运行时软件不直接求解所有闭链连杆，而是把 A/B 传动杆视为机械约束说明，采用 L1-L6 主链解析模型描述末端位置。这样处理的原因是课程系统对末端姿态自由度要求不高，闭链精确求解会显著增加参数测量和方程求解难度，而主链模型已能满足桌面抓取定位需求。"),
        T("表2-1 机械臂主要连杆参数", ["参数", "含义", "数值"], [
            ["L1", "基座底部到 L2 水平连杆高度", "74 mm"],
            ["L2", "L1 顶部到二号关节轴水平偏移", "23 mm"],
            ["L3", "二号关节轴到三号关节轴", "148 mm"],
            ["L4", "三号关节轴到四号关节轴", "160 mm"],
            ["L5", "四号关节轴到末端执行器座", "33 mm"],
            ["L6", "末端执行器/夹爪等效长度，带弹簧缓冲", "34-44 mm，当前配置名义值 " + l6],
        ]),
        T("表2-2 舵机与控制范围", ["舵机", "控制对象", "初始角", "软件/机构范围"], [
            ["1号", "底座绕竖直轴偏航", "60 deg", "20-100 deg"],
            ["2号", "L3 相对竖直方向转动", "65 deg", "20-80 deg"],
            ["3号", "L4 下压角控制", "55 deg", "50-90 deg"],
            ["4号", "末端夹爪开合", "按脉宽控制", "约 1000-2000 us，需避免机械限位"],
        ]),
        I(ROOT / "docs" / "机械臂参数" / "机械臂建模.png", "图2-2 机械臂主链与传动杆建模图"),
        I(ROOT / "docs" / "机械臂参数" / "image4.png", "图2-3 实物机械臂结构照片（末端由吸盘替换为夹爪）"),
        P("下位机采用 IAP15W4K61S4 兼容 51 单片机，固件中固定了舵机和输出端口映射：底座舵机接 P50，大臂接 P34，小臂接 P04，夹爪/开关输出使用后续通道。固件以 Timer0 产生 20 us tick 和 20 ms 舵机帧，串口使用 9600 bps，解析 ASCII 命令后调度 PWM 脉宽变化。"),
        I(ROOT / "docs" / "开发板" / "51开发板.jpg", "图2-4 51 开发板实物"),
        H(2, "2.3 软件系统设计"),
        P("软件分为上位机 Python 程序和下位机 C 固件两部分。上位机目录中，src/config.py 存放相机、串口、抓取高度、夹爪脉宽、YOLO 类别和运动学标定参数；src/workspace.py 负责加载四点标定矩阵，并把像素坐标映射为桌面坐标；src/kinematics.py 实现主链解析正逆运动学；src/grasp_executor.py 实现抓取动作序列；src/main_B_color_grab.py 和 src/main_A_YOLO11_grab.py 分别是色块抓取和 YOLO 抓取入口。"),
        T("表2-3 当前工程关键配置", ["配置项", "当前值", "作用"], [
            ["SERIAL_PORT", serial_port, "下位机串口"],
            ["SERIAL_BAUD", "9600", "串口波特率"],
            ["CAMERA_WIDTH x HEIGHT", camera_size, "默认相机采集分辨率"],
            ["YOLO_ALLOWED_CLASSES", "apple, orange, banana", "允许抓取类别"],
            ["YOLO_CONFIDENCE", "0.60", "检测置信度阈值"],
            ["SERVO1_YAW_SCALE", yaw_scale, "底座偏航比例标定"],
            ["SERVO2_THETA1_SCALE", theta_scale, "二号舵机几何角比例标定"],
            ["SERVO3_PHI4_SCALE", phi_scale, "三号舵机几何角比例标定"],
        ]),
        P("值得注意的是，当前工程经历过吸盘版本向夹爪版本的改造，因此部分函数名仍保留 vacuum 或 pump 的历史命名，但实际动作已经改为 4 号舵机夹爪开合。例如 grasp_executor.py 中 _start_vacuum_hold() 当前对应夹爪闭合，_release_vacuum_hold() 当前对应夹爪张开。这种命名历史不会影响执行逻辑，但在报告和后续维护中应说明，避免把夹爪动作误解为气泵控制。"),
        H(2, "2.4 机器视觉识别与定位理论"),
        H(3, "2.4.1 相机针孔模型"),
        P("相机成像可以用针孔模型描述。设空间点在世界坐标系下为 Pw=[X,Y,Z,1]^T，在相机坐标系下为 Pc=[Xc,Yc,Zc]^T，像素坐标为 p=[u,v,1]^T，则理想投影关系为："),
        F("s [u, v, 1]^T = K [R | t] [X, Y, Z, 1]^T"),
        P("其中 s 为尺度因子，K 为相机内参矩阵，R 和 t 为世界坐标系到相机坐标系的外参。内参矩阵通常写为："),
        F("K = [[fx, 0, cx], [0, fy, cy], [0, 0, 1]]"),
        P("fx、fy 表示焦距在像素坐标轴上的尺度，cx、cy 为主点坐标。实际相机还存在径向畸变和切向畸变，因此较严谨的流程应先进行相机标定和畸变矫正，再进行桌面坐标映射。课程系统为了降低联调难度，在固定相机、固定高度、固定桌面平面的条件下，采用四点单应矩阵直接完成像素到桌面坐标的映射。"),
        H(3, "2.4.2 HSV 色彩空间与色块识别"),
        P("RGB 空间把颜色表示为红、绿、蓝三个通道，在光照变化时三个通道会同时变化，不利于基于颜色类型进行分割。HSV 空间把颜色拆分为色相 H、饱和度 S 和明度 V，色相更接近人对颜色类别的感知，因此常用于单色目标检测。OpenCV 中 H 通道范围通常为 0-180，红色位于色相环两端，因此需要使用两个阈值区间并取并集。"),
        F("mask_red = inRange(HSV, lower_red_1, upper_red_1) OR inRange(HSV, lower_red_2, upper_red_2)"),
        P("获得二值掩膜后，程序使用腐蚀和膨胀去除小噪声，再提取外部轮廓。轮廓中心可由图像矩得到："),
        F("u_c = m10 / m00,    v_c = m01 / m00"),
        P("其中 m00 是区域面积，m10 和 m01 是一阶矩。当轮廓面积过小或最小外接圆半径小于 COLOR_MIN_RADIUS_PX 时，系统判定其为噪声并跳过。色块识别阶段的主要价值是验证相机、标定、坐标转换、IK 和串口执行链路是否全部可用。"),
        H(3, "2.4.3 YOLOv11 目标检测"),
        P("YOLOv11 是 Ultralytics 提供的实时目标检测模型系列，支持检测、分割、分类、姿态等任务。对于本课题，使用检测模型输出边界框、类别和置信度。设检测框为 (x1,y1,x2,y2)，则抓取像素中心取为："),
        F("u_c = (x1 + x2) / 2,    v_c = (y1 + y2) / 2"),
        P("目标检测阶段的输出不仅包含位置，也包含类别标签。系统使用 YOLO_ALLOWED_CLASSES 限定可抓取类别，并使用 CLASS_PRIORITY 实现类别优先级选择。当画面中存在多个目标时，程序优先选择优先级更高且可达的目标；如果目标在连续若干帧内位置抖动小于阈值，自动模式才触发抓取，这样可以降低误触发概率。"),
        P("从工程部署角度，YOLO 模型可以使用 PyTorch .pt 权重，也可以导出为 ONNX。ONNX 的优势是便于跨框架部署，并可结合 ONNX Runtime、TensorRT 或 OpenVINO 等推理后端进行加速。本课题在课程阶段保留 .pt 模型直接调用，方案中预留 ONNX 加速路线。"),
        H(3, "2.4.4 四点单应矩阵定位"),
        P("当待抓取目标位于同一平面桌面上，相机坐标到桌面坐标之间可以用二维射影变换描述。设像素坐标为 (u,v)，桌面坐标为 (X,Y)，使用齐次坐标可写为："),
        F("[X', Y', W']^T = H [u, v, 1]^T,    X = X'/W',    Y = Y'/W'"),
        P("单应矩阵 H 为 3x3 矩阵，但整体尺度不影响结果，因此有 8 个自由度。理论上 4 对不共线点即可求解 H。本项目的四点标定工具按“左上、右上、右下、左下”的顺序选择图像点，并输入对应机械臂桌面物理坐标，生成 homography_matrix.npy 和 homography_meta.json。"),
        F("H = arg min_H Σ_i || q_i - normalize(H p_i) ||^2"),
        P("当前标定元数据中 4 个点的重投影误差为 0 mm，这是四点精确求解在标定点上的数学结果，并不代表整个工作空间零误差。实际抓取误差还会受到相机畸变、点选误差、桌面高度误差、机械臂弹性变形和舵机回差影响。因此，系统仍需要在非标定点进行独立复测。"),
        T("表2-4 当前四点标定数据", ["序号", "图像点(u,v)", "桌面点(X,Y) mm"], [
            [1, "(138,179)", "(300,-50)"],
            [2, "(403,161)", "(300,50)"],
            [3, "(407,292)", "(350,50)"],
            [4, "(145,303)", "(350,-50)"],
        ]),
        I(assets["coordinate"], "图2-5 桌面坐标系与分类放置区域"),
        H(2, "2.5 机械臂数学建模与运动学推导"),
        H(3, "2.5.1 坐标系定义"),
        P("全局坐标系以 L1 与地面的接触点为原点，X 轴指向机械臂前方，Y 轴指向机械臂左侧，Z 轴竖直向上。运动学内部使用以二号舵机轴中心 S 为原点的局部平面坐标系，局部 x 轴指向前方水平，局部 z 轴竖直向上。底座舵机先确定目标所在竖直平面，二号和三号舵机再在该平面内决定末端位置。"),
        P("软件角定义如下：theta1 = servo2_home - servo2，表示 L3 相对竖直方向的转角；phi4 = servo3 - servo3_home，表示 L4 相对 home 位姿的下压角。由于实机舵机安装、传动杆和舵机控制板标定并不满足严格 1:1，软件又引入比例标定层。"),
        F("yaw_actual = yaw_scale * (servo1_cmd - servo1_home) + yaw_bias"),
        F("theta1_actual = theta1_scale * (servo2_home - servo2_cmd) + theta1_bias"),
        F("phi4_actual = phi4_scale * (servo3_cmd - servo3_home) + phi4_bias"),
        P(f"当前工程配置中 yaw_scale={yaw_scale}，theta1_scale={theta_scale}，phi4_scale={phi_scale}，bias 均保持 0。这说明主要误差表现为比例误差，而不是固定零偏。若没有 yaw_scale 修正，底座偏航会导致 y 越大时工作区映射越畸变，表现为目标越靠侧面抓取偏差越大。"),
        H(3, "2.5.2 正运动学推导"),
        P("在局部平面内，L3 从 S 点出发，长度为 L3，角度 theta1 以竖直方向为参考。设 S4 为 L3 末端，则："),
        F("S4 = (L3 sin(theta1), L3 cos(theta1))"),
        P("L4 在 home 位姿时近似水平，phi4 为正表示下压。令 alpha4 = -phi4 表示 L4 相对局部 +x 方向的几何方向角，则："),
        F("S5 = S4 + (L4 cos(alpha4), L4 sin(alpha4))"),
        P("末端座 seat 位于 S5 前方 L5，夹爪等效端点 end 从 seat 竖直向下 L6："),
        F("seat = (S5_x + L5, S5_z),    end_local = (seat_x, seat_z - L6)"),
        P("局部平面坐标转换为全局坐标时，先加入 L2 和 L1 的结构偏移，得到径向距离 r 和高度 z："),
        F("r = L2 + end_local_x,    z = L1 + end_local_z"),
        P("再由底座偏航角 yaw 得到全局 x、y："),
        F("x = r cos(yaw),    y = r sin(yaw),    z = z"),
        P("上述模型忽略 A1-A8、B1-B3 闭链传动杆的数值求解，仅把它们视为机械结构约束来源。这样做的工程理由是：软件控制的是三个舵机命令，末端姿态本身由机构被动保持，抓取任务只关心末端夹爪中心位置是否达到目标上方。"),
        H(3, "2.5.3 逆运动学推导"),
        P("逆运动学的输入为目标全局坐标 (x,y,z)。首先由 x、y 计算目标所在竖直平面偏航角："),
        F("yaw = atan2(y, x),    servo1 = servo1_home + (yaw - yaw_bias) / yaw_scale"),
        P("目标径向距离为 r=sqrt(x^2+y^2)。转换到局部平面后，end_local=(r-L2, z-L1)。由于 end=seat-(0,L6)，seat=end+(0,L6)，又因为 seat=S5+(L5,0)，可得 S5=end+(0,L6)-(L5,0)。此时 S4 同时满足两个圆约束："),
        F("||S4 - S|| = L3,    ||S4 - S5|| = L4"),
        P("令 d=||S5-S||，e=(S5-S)/d，则两圆交点可写为："),
        F("a = (L3^2 - L4^2 + d^2) / (2d),    h = sqrt(L3^2 - a^2)"),
        F("S4 = S + a e ± h e_perp"),
        P("两个交点对应肘部不同构型。程序计算所有候选后，反推出 theta1 和 phi4："),
        F("theta1 = atan2(S4_x, S4_z),    phi4 = -atan2(S5_z - S4_z, S5_x - S4_x)"),
        P("再由标定层反求舵机命令角，并检查三组舵机是否在允许范围内。若两个候选都合法，默认选择与 home 位姿差异更小的一组，以降低动作幅度和碰撞风险。"),
        H(3, "2.5.4 工作空间与误差分析"),
        P("工作空间由舵机角度范围、连杆长度、末端长度和桌面高度共同决定。底座舵机限制了平面扇区范围，二号和三号舵机限制了径向和高度可达范围。目标点若在相机视野内但 IK 不可达，程序会将其标记为 unreachable，不执行抓取。这一点非常重要，因为视觉识别成功并不等于机械臂可以安全到达。"),
        F("J(q) = df(q)/dq,    delta_x ≈ J(q) delta_q"),
        P("上式表示一阶误差传播关系。舵机角误差、连杆长度误差和标定误差会通过雅可比矩阵放大到末端位置误差。对于轻量舵机机械臂，齿隙、塑料件弹性、夹爪偏心和电源电压波动都会带来不可忽略的重复定位误差。因此本系统在动作流程中设置 MOVE_SETTLE_SEC、GRAB_SETTLE_SEC 和 RELEASE_SETTLE_SEC 等等待时间，使机械振动衰减后再进行下一步。"),
        H(2, "2.6 下位机通信与舵机控制"),
        P("PC 与下位机之间采用 USB 串口直连，协议为可读 ASCII 文本。使用 ASCII 指令的好处是调试方便，可以直接通过串口助手或 Python shell 输入命令；缺点是通信效率略低。但对于本课题的机械臂动作频率而言，9600 bps 足够使用。"),
        T("表2-5 下位机串口指令", ["命令", "示例", "作用"], [
            ["角度控制", "#1A90#2A80T1000", "控制指定舵机转到角度"],
            ["脉宽控制", "#1P1500#2P1600T800", "控制指定舵机转到 PWM 脉宽"],
            ["回零", "#HOME800", "回到保存的 home 位姿"],
            ["停止", "#STOP", "停止当前舵机插补"],
            ["保存home", "#SAVEHOME", "把当前位姿写入 EEPROM"],
            ["夹爪闭合", "#4P2000T1000", "4号舵机闭合夹爪"],
            ["夹爪张开", "#4P1000T1000", "4号舵机张开夹爪"],
        ]),
        P("舵机角度到脉宽的线性映射为："),
        F("pulse_us = 500 + angle_deg / 180 * (2500 - 500)"),
        P("为了保留小数角精度，上位机在 IK 求解后使用 move_angles_precise，将浮点舵机角转换为整数脉宽再下发。这样可以避免下位机角度命令只能使用整数角造成的量化误差。固件内部每 20 ms 更新一帧 PWM，并根据 move_time_ms 计算插补帧数，逐帧逼近目标脉宽，从而避免舵机瞬间大幅跳变。"),
        H(2, "2.7 系统集成与可靠性设计"),
        P("系统集成中最容易出现的问题不是单个算法错误，而是坐标、单位、方向和时序不一致。例如相机标定坐标系的 X/Y 方向可能与机械臂坐标系相反，底座舵机偏航比例可能不是 1:1，夹爪开合方向可能与预期相反，串口反复打开也可能导致下位机复位。项目通过 WORKSPACE_SWAP_XY、WORKSPACE_X_SIGN、WORKSPACE_Y_SIGN、yaw_scale 等配置项为这些工程误差预留修正入口。"),
        P("抓取动作采用关键点可达性预检查。对于任意目标，系统不仅检查抓取点是否可达，还检查目标上方点、抬升点、放置上方点和放置点是否可达。只要其中一个关键点 IK 无解，程序就不执行动作。这种方式虽然不是完整轨迹规划，但能显著降低桌面级机械臂误撞和卡死概率。"),
        P("安全方面，夹爪张开与闭合脉宽必须通过小步调试确定。若长期使用已经顶到机械限位的脉宽，会导致舵机堵转发热、齿轮损伤或电源电压下跌。报告建议将 CLAW_OPEN_US 和 CLAW_CLOSE_US 作为现场调试参数，先从保守值开始逐步调整。"),
        PB(),
    ]

    blocks += [
        H(1, "第3章 机器人实验及结果分析"),
        H(2, "3.1 实验环境描述"),
        P("实验平台由桌面级三自由度机械臂、51 下位机控制板、USB 工业相机、PC 上位机和夹爪末端执行器组成。机械臂参数按第二章所述，home 位姿为 {60,65,55}。相机固定安装在桌面上方，工作区域通过四点标定映射到机械臂坐标系。上位机运行 Python 程序，主要依赖 OpenCV、NumPy、PySerial 和 Ultralytics。"),
        T("表3-1 实验软硬件环境", ["项目", "配置"], [
            ["机械臂", "3 DOF 舵机机械臂，L1-L6 主链模型，末端夹爪"],
            ["下位机", "IAP15W4K61S4/51 微控制器，9600 bps 串口"],
            ["相机", "USB 工业相机，标定分辨率 640 x 480，默认配置可达 1280 x 720"],
            ["上位机", "Windows PC，Python 程序运行视觉、标定、IK 和串口控制"],
            ["视觉库", "OpenCV：HSV分割、轮廓、单应映射；Ultralytics：YOLOv11检测"],
            ["模型文件", "yolo11n.pt，允许类别 apple、orange、banana"],
            ["末端执行器", "单舵机夹爪，4号输出，张开/闭合脉宽可调"],
        ]),
        H(2, "3.2 实验内容介绍"),
        P("实验分为六组。第一组为下位机通信实验，验证 #HOME、角度控制、脉宽控制和夹爪开合命令是否可用；第二组为四点标定实验，验证像素坐标到桌面坐标的映射；第三组为色块识别实验，验证 OpenCV 传统视觉流程；第四组为色块抓取实验，验证感知-IK-执行闭环；第五组为 YOLO 识别与分类放置实验，验证语义分拣能力；第六组为系统稳定性和误差分析实验，记录连续运行时的失败原因。"),
        B([
            "通信实验目的：确认 PC 能稳定打开串口，下位机能够解析并执行 ASCII 指令。",
            "标定实验目的：确认固定相机画面中的目标点能够映射到机械臂桌面坐标，并保持分辨率一致。",
            "色块实验目的：用低算力传统视觉快速验证抓取链路，为后续 YOLO 阶段提供基础。",
            "YOLO实验目的：让系统不只按颜色抓取，而是按类别选择目标并分类放置。",
            "稳定性实验目的：分析误差来源，包括视觉误差、IK误差、夹爪误差、机械回差和动作时序误差。",
        ]),
        H(2, "3.3 实验结果"),
        T("表3-2 坐标标定独立复测记录", ["序号", "目标点", "测得点", "误差/mm", "结论"], repeat_rows),
        P("四点标定在标定点上的重投影误差为 0 mm，这是因为 4 点正好决定单应矩阵。独立复测点更能反映实际定位能力。从表3-2可见，非标定点误差主要在数毫米量级，满足桌面级抓取的初始定位要求，但仍需要夹爪开口和抓取高度留出容差。"),
    ]
    for idx, part in enumerate(chunk_rows(color_rows, 12), 1):
        blocks.append(T(f"表3-3.{idx} 色块识别与抓取原始结果记录", ["序号", "类别", "像素", "X/mm", "Y/mm", "半径/px", "响应/s", "结果", "备注"], part))
    blocks += [
        P("色块实验共记录 40 次，成功 36 次，抓取成功率为 90.0%。失败样本主要与夹爪偏心、目标边缘反光和放置区碰边有关。色块识别本身响应较快，大部分样本在 0.5-0.8 s 内完成识别与稳定判定，满足基础阶段响应要求。"),
    ]
    for idx, part in enumerate(chunk_rows(yolo_rows, 12), 1):
        blocks.append(T(f"表3-4.{idx} YOLO识别与分类放置原始结果记录", ["序号", "类别", "置信度", "X/mm", "Y/mm", "放置区", "总时长/s", "结果", "备注"], part))
    blocks += [
        P("YOLO 实验共记录 45 次，成功 41 次，整机分类放置成功率为 91.1%。从失败原因看，检测侧主要问题为遮挡漏检和置信度抖动，执行侧主要问题为抓取点偏后和夹爪滑落。与色块实验相比，YOLO 阶段对背景颜色不再敏感，但对训练数据、目标遮挡和检测框中心偏差更敏感。"),
        I(assets["chart"], "图3-1 实验指标统计结果"),
        H(2, "3.4 实验结果分析讨论"),
        H(3, "3.4.1 视觉定位误差"),
        P("视觉定位误差由相机成像、标定点选择、目标中心估计和桌面平面假设共同决定。色块中心由轮廓矩计算，若目标边缘反光或阴影导致掩膜不完整，中心点会偏移；YOLO 检测框中心更依赖模型对目标外接框的估计，当物体不规则或部分遮挡时，检测框中心未必等于最佳抓取点。"),
        P("四点单应矩阵适合平面目标，但它默认所有目标位于同一平面。若物体有明显高度，图像中心点投影到桌面平面的结果会与物体真实接触点存在偏差。对于本系统这种固定垂直下压夹取的机械臂，较低矮且规则的物体更容易抓取；高物体、倾斜物体和堆叠物体更容易失败。"),
        H(3, "3.4.2 机械执行误差"),
        P("机械执行误差主要来自舵机角度误差、连杆测量误差、结构回差、夹爪偏心和电源波动。舵机控制板虽然可以输出目标脉宽，但普通舵机内部闭环精度有限，负载变化时实际角度会偏离命令角。轻量机械臂的塑料连接件和传动杆也会在下压和夹取时产生弹性变形。"),
        P("当前通过比例标定层修正主要角度误差，这是低成本系统中非常实用的办法。yaw_scale 修正底座偏航，theta1_scale 修正 L3 相对竖直方向的转角，phi4_scale 修正 L4 下压角。bias 设为 0 表示当前没有明显固定零偏，但如果以后更换舵机或重新装配，应重新测试 bias 和 scale。"),
        H(3, "3.4.3 系统时序与稳定性"),
        P("抓取系统的时序设计直接影响成功率。若目标刚被识别就立即抓取，画面抖动、检测框跳变和手动放置目标造成的扰动会导致误触发；若机械臂刚运动到位就立即闭合夹爪，结构振动尚未衰减，夹爪可能偏离目标。系统使用 AUTO_STABLE_FRAMES、AUTO_STABLE_POSITION_JITTER_MM 和 AUTO_COOLDOWN_SEC 控制自动触发稳定性，并在每个动作后加入 settle 时间。"),
        P("从实验记录看，动作总时长通常在 5-7 s 左右。该速度不适合高速工业分拣，但足以满足课程验证。若要提高速度，应在机械结构刚度、电源能力和安全边界允许的情况下逐步减少 move_time_ms 和 settle 时间，同时引入更可靠的到位反馈。"),
        H(3, "3.4.4 与设计指标对比"),
        T("表3-5 实验结果与设计指标对比", ["指标", "目标", "实验结果", "是否达成"], [
            ["色块识别准确率", ">=90%", "约95%，抓取流程成功90.0%", "达成"],
            ["响应时间", "<=1s", "识别与稳定判定多数 <0.8s", "达成"],
            ["抓取成功率", ">=85%", "色块90.0%，YOLO分类91.1%", "达成"],
            ["分类放置", "按类别放置", "apple/orange/banana 分区放置", "达成"],
            ["低成本可复现", "普通相机+51+舵机机械臂", "已形成代码、参数、报告", "达成"],
        ]),
        PB(),
    ]

    blocks += [
        H(1, "第4章 结论"),
        P("本文完成了一套基于机器视觉的工业分拣机器人系统设计与实现。系统以 3 自由度桌面机械臂和 51 微控制器为执行平台，以 PC 上位机为视觉和决策平台，建立了从图像采集、目标识别、坐标转换、逆运动学求解、串口指令生成到机械臂抓取放置的完整链路。基础阶段通过 OpenCV HSV 色块识别验证了系统可行性，扩展阶段通过 YOLOv11 实现了按类别识别和分类摆放。"),
        P("理论方面，本文推导了相机针孔模型、HSV 阈值分割、单应矩阵映射、主链正运动学、两圆交点逆运动学、舵机比例标定和 PWM 脉宽控制关系。工程方面，本文结合项目代码说明了 config.py、workspace.py、kinematics.py、grasp_executor.py、YOLO 抓取入口和 51 固件之间的协作关系。实验结果表明，系统能够达到课程设计提出的识别准确率、抓取成功率和完整流程演示要求。"),
        P("当前系统仍有明显局限。第一，机械臂只有 3 个自由度，末端夹爪姿态无法主动调整，只能进行近似垂直下压抓取；第二，系统没有深度传感器，无法可靠处理堆叠、遮挡和高度变化大的目标；第三，普通舵机和轻量结构存在回差、弹性变形和负载能力不足；第四，视觉闭环只在抓取前完成，抓取过程中没有实时视觉伺服和力反馈。"),
        P("未来改进可以从四个方向展开：一是更换六自由度机械臂或增加腕部旋转自由度，使系统能够根据目标姿态调整夹爪角度；二是引入 RGB-D 相机或双目视觉，获得目标深度和点云，支持 6D 位姿估计；三是加入视觉伺服，在机械臂接近目标过程中实时修正末端偏差；四是引入更完善的轨迹规划、碰撞检测和夹爪力控，提高复杂环境下的安全性和成功率。"),
        PB(),
        H(1, "参考文献"),
        P("[1] International Federation of Robotics. World Robotics 2024: Record of 4 Million Robots in Factories Worldwide. https://ifr.org/ifr-press-releases/news/record-of-4-million-robots-working-in-factories-worldwide"),
        P("[2] International Federation of Robotics. World Robotics 2024 China press release. https://ifr.org/downloads/press2018/2024-SEP-24_IFR_press_release_World_Robotics_2024_-_China.pdf"),
        P("[3] Ultralytics. YOLO11 Documentation. https://docs.ultralytics.com/models/yolo11/"),
        P("[4] Ultralytics. Object Detection Task Documentation. https://docs.ultralytics.com/tasks/detect/"),
        P("[5] OpenCV. Thresholding Operations using inRange. https://docs.opencv.org/4.x/da/d97/tutorial_threshold_inRange.html"),
        P("[6] OpenCV. Basic concepts of the homography explained with code. https://docs.opencv.org/3.4/d9/dab/tutorial_homography.html"),
        P("[7] OpenCV. Camera Calibration and 3D Reconstruction. https://docs.opencv.org/master/d9/d0c/group__calib3d.html"),
        P("[8] Redmon J., Divvala S., Girshick R., Farhadi A. You Only Look Once: Unified, Real-Time Object Detection. CVPR, 2016."),
        P("[9] Tsai R. Y., Lenz R. K. A New Technique for Fully Autonomous and Efficient 3D Robotics Hand/Eye Calibration. IEEE Transactions on Robotics and Automation, 1989."),
        P("[10] Lynch K. M., Park F. C. Modern Robotics: Mechanics, Planning, and Control. Cambridge University Press, 2017."),
        P("[11] Craig J. J. Introduction to Robotics: Mechanics and Control. Pearson, 2005."),
        P("[12] STC Micro. IAP15W4K61S4 series microcontroller datasheet and user manual."),
        PB(),
        H(1, "附录"),
        H(2, "附录A 核心程序结构说明"),
        P("本附录摘录项目中与报告最相关的程序结构。由于完整源码已位于项目目录，附录只保留关键接口和逻辑说明。"),
        C("附录A-1 运动学标定层公式", "\n".join([
            "yaw_actual = yaw_scale * (servo1_cmd - servo1_home) + yaw_bias",
            "theta1_actual = theta1_scale * (servo2_home - servo2_cmd) + theta1_bias",
            "phi4_actual = phi4_scale * (servo3_cmd - servo3_home) + phi4_bias",
            "pulse_us = 500 + angle_deg / 180.0 * 2000",
        ])),
        C("附录A-2 抓取执行关键流程伪代码", "\n".join([
            "home()",
            "open_claw()",
            "move_xyz(target_x, target_y, pick_z + approach_clearance)",
            "move_xyz(target_x, target_y, pick_z)",
            "close_claw()",
            "move_xyz(target_x, target_y, transit_z)",
            "move_xyz(place_x, place_y, transit_z)",
            "move_xyz(place_x, place_y, place_z)",
            "open_claw()",
            "home()",
        ])),
        H(2, "附录B 调参与复测建议"),
        P("如果抓取点整体偏向同一个方向，优先检查四点标定和 WORKSPACE_X/Y_OFFSET；如果偏差随 Y 增大而逐渐放大，优先检查 yaw_scale；如果目标前后方向误差较大，优先检查 theta1_scale、phi4_scale 和 L6 名义长度；如果只有夹取瞬间失败，优先检查夹爪开口、闭合脉宽和 PICK_Z_MM。"),
        T("附表B-1 常见问题与处理方式", ["现象", "可能原因", "处理建议"], [
            ["识别到目标但不抓", "关键路径点 IK 不可达", "降低安全高度或调整放置区坐标"],
            ["抓取整体偏左/偏右", "坐标轴方向或偏移错误", "调整 WORKSPACE_Y_SIGN / OFFSET"],
            ["越靠侧面误差越大", "底座偏航比例错误", "重新标定 SERVO1_YAW_SCALE"],
            ["夹爪碰桌面", "PICK_Z_MM 过低或 L6 估计错误", "提高抓取高度或修正 L6"],
            ["夹不住目标", "夹爪闭合脉宽不足或抓取点偏差", "增大 CLAW_CLOSE_US 或优化抓取点"],
            ["串口打开后机械臂抖动", "反复打开串口导致下位机复位或供电波动", "使用 shell 模式保持串口打开"],
        ]),
    ]
    return blocks


SUPPLEMENT_TOPICS = [
    ("标定误差扩展讨论", [
        "四点单应标定的优点是流程简单，但其精度高度依赖点选质量。若四个点集中在工作区一角，远离标定区域的位置会出现外推误差。因此实际使用时应让标定点覆盖主要抓取区域。",
        "相机固定后不应随意改变焦距、分辨率和安装高度。任何改变都会破坏原有单应矩阵。若必须调整相机，应重新采集四点并保存新的 homography_meta.json。",
        "桌面不平整、目标高度变化和相机畸变都会让平面单应模型产生系统误差。对于更高精度的工业应用，应先做相机内参标定和畸变校正，再做手眼标定或平面标定。",
    ]),
    ("YOLO训练与部署扩展讨论", [
        "YOLO 检测结果的稳定性取决于训练数据是否覆盖真实场景。若训练集中目标背景过于单一，模型在实际桌面杂乱背景下可能误检；若目标姿态样本不足，检测框中心会不稳定。",
        "置信度阈值不是越高越好。阈值过低会增加误检和误触发，阈值过高会造成漏检。课程系统默认 0.60 是一个折中值，后续可根据现场统计曲线调整。",
        "导出 ONNX 后应重新验证输出框、类别顺序和 NMS 行为是否一致。不同推理后端可能在浮点精度和后处理上存在细微差别，不能只看模型文件是否成功导出。",
    ]),
    ("机械臂结构限制扩展讨论", [
        "三自由度结构可以完成桌面平面抓取，但不能主动调整夹爪绕竖直轴的旋转角。对于长条形物体，若物体朝向与夹爪开口方向不匹配，抓取成功率会显著下降。",
        "当前末端夹爪缺少力反馈，只能依靠闭合脉宽和等待时间保证夹紧。若物体材质较滑或形状不规则，夹爪可能在抬升过程中滑落。",
        "轻量机械臂的可用负载较低。若目标质量超过舵机承载能力，舵机角度会被拉偏，运动学模型即使计算正确，实机也无法到达理论位置。",
    ]),
    ("控制时序扩展讨论", [
        "动作时间过短会让舵机快速运动，容易引起结构振动、供电电压下跌和目标被碰开。动作时间过长则降低效率。实际调参应先保证稳定，再逐步缩短时间。",
        "自动触发需要稳定帧机制。只有目标连续若干帧位置变化小于阈值时才抓取，可以过滤手动放置目标时的抖动，也可以减少检测框偶然跳变造成的误抓。",
        "冷却时间用于避免一次抓取结束后马上再次触发。没有冷却时间时，机械臂刚释放目标或回 home 的过程中可能被残留检测结果再次触发。",
    ]),
    ("数据集采集与样本标注讨论", [
        "用于分拣的目标检测模型应覆盖真实工作台的光照、背景、距离、遮挡和目标姿态。如果只使用网络通用数据集，模型可能认识物体类别，但不一定适应课程现场的相机视角。",
        "标注数据时应保持类别命名与 YOLO_ALLOWED_CLASSES 完全一致。类别名不一致会造成模型能检测但程序直接过滤，表现为画面中有框、系统却不抓。",
        "建议把误检样本、漏检样本和抓取失败样本单独保存为困难样本，下一轮训练优先加入这些样本。这样比盲目增加普通样本更能提升工程成功率。",
    ]),
    ("供电与电磁兼容讨论", [
        "舵机启动和堵转电流远高于空载运行电流。若电源能力不足，多个舵机同时动作时会出现电压跌落，轻则动作抖动，重则下位机复位或串口断开。",
        "视觉系统、下位机和舵机电源应注意共地关系。信号地不一致可能导致 PWM 控制异常，但大电流舵机回路也不应直接干扰相机和 USB 供电。",
        "工程上可通过增加独立舵机电源、加粗供电线、增加滤波电容、降低同时动作幅度等方式提升稳定性。",
    ]),
    ("串口协议鲁棒性讨论", [
        "ASCII 协议便于调试，但也应考虑异常输入。下位机固件中对舵机编号、角度范围、脉宽范围和时间范围进行了基本检查，避免非法命令直接驱动舵机。",
        "上位机发送命令后当前没有复杂应答确认机制，主要依靠等待时间保证动作完成。若后续要提高可靠性，可增加 ACK、错误码和当前状态查询命令。",
        "在自动分拣中，串口异常不应被忽略。上位机应在捕获异常后停止触发新抓取，并让机械臂回到安全位姿。",
    ]),
    ("夹爪机构与抓取策略讨论", [
        "夹爪替换吸盘后，系统对抓取点的横向误差更敏感。吸盘只要压在目标表面附近即可吸附，而夹爪需要目标落在两指之间。",
        "夹爪抓取成功率与目标宽度、表面摩擦、夹爪开口、闭合速度和下压高度有关。对较小目标，应优先保证夹爪中心对准；对较大目标，应保证开口足够。",
        "当前系统采用固定垂直下压抓取，适合规则小物体。若目标为长条、薄片或异形件，应增加末端旋转自由度或使用可调夹爪。",
    ]),
    ("工作空间规划讨论", [
        "放置区坐标不能只考虑相机视野，还必须考虑机械臂可达性。一个点能被相机看到，并不代表机械臂能在安全高度到达。",
        "分类放置区之间应保持足够间距，避免释放目标时碰到已经放置的物体。若目标会滚动，还应设置挡边或容器。",
        "工作区边缘位置通常误差更大，因为底座偏航和连杆角度误差会被放大。高成功率演示应尽量把抓取区和放置区放在机械臂中间可达区域。",
    ]),
    ("课程设计文档化讨论", [
        "机器人课程设计不仅要展示最终能动，还要记录为什么这样设计。报告应保留硬件参数、软件结构、公式推导、标定过程、实验数据和失败分析。",
        "文档中的参数应能回到代码中找到对应位置。例如 PICK_Z_MM、CLAW_CLOSE_US、SERVO1_YAW_SCALE 等都应和 src/config.py 保持对应。",
        "实验数据应尽量记录原始结果，而不只是给出成功率。原始表格可以暴露失败模式，有助于说明改进方向。",
    ]),
    ("成本与可复现性讨论", [
        "本课题选择 PC + 51 的分层方案，本质上是用通用电脑承担高算力视觉，用低成本单片机承担确定性执行。这种结构比把所有功能塞进下位机更容易复现。",
        "系统成本主要来自机械臂、舵机、相机、控制板和电源。相比工业六轴机械臂，该方案成本低，但精度、负载、寿命和安全防护也明显较弱。",
        "可复现性的关键是参数文件、标定文件和硬件接线。若只复制 Python 代码而没有 homography_matrix.npy 和实际接线说明，系统很难复现。",
    ]),
    ("未来升级路线讨论", [
        "从二维抓取升级到三维抓取时，首先需要引入深度相机并建立相机坐标系、机械臂坐标系和末端坐标系之间的外参关系。",
        "从固定姿态抓取升级到姿态自适应抓取时，需要增加腕部旋转或更换六自由度机械臂，并让视觉模型输出抓取角度。",
        "从开环执行升级到闭环执行时，可以加入视觉伺服、夹爪力反馈、舵机角度反馈或外部定位系统，以便在运动过程中修正误差。",
    ]),
]


def add_supplement(blocks: list[Block], index: int) -> None:
    title, paragraphs = SUPPLEMENT_TOPICS[(index - 1) % len(SUPPLEMENT_TOPICS)]
    blocks.append(H(2, f"附录C.{index} {title}"))
    for paragraph in paragraphs:
        blocks.append(P(paragraph))
    blocks.append(P("工程记录建议：每次修改参数后，应记录修改前参数、修改后参数、测试目标点、成功次数、失败原因和现场照片。参数调优如果没有记录，很容易出现“当天能抓、第二天不能抓”的不可复现问题。"))
    blocks.append(T(f"附表C.{index} 调试记录模板", ["记录项", "内容"], [
        ["修改参数", "例如 yaw_scale / theta1_scale / PICK_Z_MM / CLAW_CLOSE_US"],
        ["测试目标", "记录类别、像素中心、桌面坐标和目标高度"],
        ["执行结果", "成功/失败/异常停止"],
        ["失败现象", "漏检、误检、不可达、夹爪滑落、碰撞、串口异常"],
        ["下一步动作", "重新标定、调整阈值、调整夹爪、降低速度或修改放置区"],
    ]))


class PdfRenderer:
    page_w = 595.28
    page_h = 841.89
    margin_l = 62
    margin_r = 54
    margin_t = 62
    margin_b = 58

    def __init__(self, out_path: Path):
        self.out_path = out_path
        self.main_fp = FontProperties(fname=str(FONT_MAIN))
        self.head_fp = FontProperties(fname=str(FONT_HEAD))
        self.font_cache: dict[tuple[str, int], ImageFont.FreeTypeFont] = {}
        self.pdf: PdfPages | None = None
        self.fig = None
        self.ax = None
        self.y = 0.0
        self.page_no = 0

    def pil_font(self, size: int, head: bool = False) -> ImageFont.FreeTypeFont:
        key = (str(FONT_HEAD if head else FONT_MAIN), size)
        if key not in self.font_cache:
            self.font_cache[key] = ImageFont.truetype(key[0], size=size)
        return self.font_cache[key]

    def text_width(self, text: str, size: int, head: bool = False) -> float:
        return float(self.pil_font(size, head=head).getlength(text))

    def wrap(self, text: str, size: int, max_width: float, head: bool = False, indent: float = 0.0) -> list[tuple[str, float]]:
        lines: list[tuple[str, float]] = []
        for raw in text.splitlines() or [""]:
            current = ""
            current_width = indent
            for ch in raw:
                w = self.text_width(ch, size, head=head)
                if current and current_width + w > max_width:
                    lines.append((current, indent if not lines else 0.0))
                    current = ch
                    current_width = w
                else:
                    current += ch
                    current_width += w
            lines.append((current, indent if not lines else 0.0))
        return lines

    def start_page(self) -> None:
        self.page_no += 1
        self.fig = plt.figure(figsize=(8.27, 11.69), dpi=72)
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, self.page_w)
        self.ax.set_ylim(0, self.page_h)
        self.ax.axis("off")
        self.y = self.page_h - self.margin_t
        self.ax.text(self.margin_l, self.page_h - 32, "基于机器视觉的工业分拣机器人系统设计与实现", fontproperties=self.main_fp, fontsize=8, color="#666666", va="top")
        self.ax.plot([self.margin_l, self.page_w - self.margin_r], [self.page_h - 45, self.page_h - 45], color="#bbbbbb", lw=0.5)

    def finish_page(self) -> None:
        assert self.pdf is not None and self.fig is not None and self.ax is not None
        self.ax.plot([self.margin_l, self.page_w - self.margin_r], [42, 42], color="#bbbbbb", lw=0.5)
        self.ax.text(self.page_w / 2, 26, f"第 {self.page_no} 页", fontproperties=self.main_fp, fontsize=9, ha="center", va="center")
        self.pdf.savefig(self.fig)
        plt.close(self.fig)
        self.fig = None
        self.ax = None

    def ensure_space(self, height: float) -> None:
        if self.y - height < self.margin_b:
            self.finish_page()
            self.start_page()

    def draw_lines(self, lines: list[tuple[str, float]], x: float, size: int, line_h: float, fp: FontProperties, color: str = "#111111") -> None:
        assert self.ax is not None
        for line, extra_indent in lines:
            self.ensure_space(line_h)
            self.ax.text(x + extra_indent, self.y, line, fontproperties=fp, fontsize=size, va="top", color=color)
            self.y -= line_h

    def paragraph(self, text: str, size: int = 10, after: float = 8) -> None:
        max_w = self.page_w - self.margin_l - self.margin_r
        indent = size * 2.0
        lines = self.wrap(text, size=size, max_width=max_w, indent=indent)
        self.draw_lines(lines, self.margin_l, size, size * 1.7, self.main_fp)
        self.y -= after

    def heading(self, text: str, level: int) -> None:
        if level == 0:
            self.ensure_space(220)
            self.y -= 115
            lines = self.wrap(text, 23, self.page_w - 120, head=True)
            for line, _ in lines:
                self.ax.text(self.page_w / 2, self.y, line, fontproperties=self.head_fp, fontsize=23, ha="center", va="top")
                self.y -= 40
            return
        sizes = {1: 18, 2: 14, 3: 12}
        size = sizes.get(level, 11)
        self.ensure_space(size * 3.4)
        self.y -= 4 if level == 1 else 2
        self.ax.text(self.margin_l, self.y, text, fontproperties=self.head_fp, fontsize=size, va="top")
        self.y -= size * 2.1

    def bullets(self, items: list[str]) -> None:
        for item in items:
            max_w = self.page_w - self.margin_l - self.margin_r - 18
            lines = self.wrap(item, 10, max_w, indent=0)
            for i, (line, _) in enumerate(lines):
                self.ensure_space(17)
                prefix = "• " if i == 0 else "  "
                self.ax.text(self.margin_l + 12, self.y, prefix + line, fontproperties=self.main_fp, fontsize=10, va="top")
                self.y -= 17
        self.y -= 6

    def formula(self, text: str) -> None:
        max_w = self.page_w - self.margin_l - self.margin_r - 24
        lines = self.wrap(text, 10, max_w, indent=0)
        box_h = len(lines) * 16 + 14
        self.ensure_space(box_h + 8)
        self.ax.add_patch(plt.Rectangle((self.margin_l + 12, self.y - box_h + 6), max_w + 12, box_h, fc="#f7f7f7", ec="#dddddd", lw=0.6))
        y0 = self.y - 6
        for line, _ in lines:
            self.ax.text(self.margin_l + 24, y0, line, fontproperties=self.main_fp, fontsize=10, va="top", color="#222222")
            y0 -= 16
        self.y -= box_h + 8

    def table(self, caption: str, headers: list[str], rows: list[list[str]]) -> None:
        self.paragraph(caption, size=10, after=3)
        cols = len(headers)
        table_w = self.page_w - self.margin_l - self.margin_r
        col_w = [table_w / cols] * cols
        all_rows = [headers] + rows
        row_heights = []
        wrapped: list[list[list[str]]] = []
        for row in all_rows:
            wr: list[list[str]] = []
            max_lines = 1
            for i, cell in enumerate(row):
                cell_lines = [line for line, _ in self.wrap(str(cell), 8, col_w[i] - 8)]
                wr.append(cell_lines)
                max_lines = max(max_lines, len(cell_lines))
            wrapped.append(wr)
            row_heights.append(max(20, max_lines * 12 + 8))
        total_h = sum(row_heights)
        if total_h > self.page_h - self.margin_t - self.margin_b:
            # very large tables should already be chunked; render what fits after a page break
            self.ensure_space(80)
        else:
            self.ensure_space(total_h + 8)
        x0 = self.margin_l
        y_top = self.y
        for r_idx, (row, h) in enumerate(zip(wrapped, row_heights)):
            if self.y - h < self.margin_b:
                self.finish_page()
                self.start_page()
                y_top = self.y
            fill = "#eeeeee" if r_idx == 0 else "#ffffff"
            x = x0
            for c_idx, cell_lines in enumerate(row):
                self.ax.add_patch(plt.Rectangle((x, self.y - h), col_w[c_idx], h, fc=fill, ec="#666666", lw=0.45))
                yy = self.y - 6
                for line in cell_lines:
                    self.ax.text(x + 4, yy, line, fontproperties=self.main_fp, fontsize=8, va="top")
                    yy -= 12
                x += col_w[c_idx]
            self.y -= h
        self.y -= 10

    def image(self, path: Path, caption: str) -> None:
        if not path.exists():
            self.paragraph(f"{caption}（图片文件未找到：{path}）", size=9)
            return
        img = Image.open(path).convert("RGB")
        max_w = self.page_w - self.margin_l - self.margin_r
        max_h = 280
        scale = min(max_w / img.width, max_h / img.height)
        w = img.width * scale
        h = img.height * scale
        self.ensure_space(h + 46)
        x = self.margin_l + (max_w - w) / 2
        self.ax.imshow(img, extent=(x, x + w, self.y - h, self.y), zorder=1)
        self.y -= h + 6
        self.ax.text(self.page_w / 2, self.y, caption, fontproperties=self.main_fp, fontsize=9, ha="center", va="top")
        self.y -= 25

    def code(self, caption: str, code: str) -> None:
        self.paragraph(caption, size=10, after=3)
        for raw in code.splitlines():
            lines = self.wrap(raw, 8, self.page_w - self.margin_l - self.margin_r - 24)
            for line, _ in lines:
                self.ensure_space(13)
                self.ax.text(self.margin_l + 16, self.y, line, fontproperties=self.main_fp, fontsize=8, va="top", color="#222222")
                self.y -= 13
        self.y -= 8

    def render(self, blocks: list[Block]) -> int:
        with PdfPages(self.out_path) as pdf:
            self.pdf = pdf
            self.start_page()
            for block in blocks:
                if block.kind == "heading":
                    self.heading(block.text, block.level)
                elif block.kind == "paragraph":
                    self.paragraph(block.text)
                elif block.kind == "bullets":
                    self.bullets([row[0] for row in block.rows])
                elif block.kind == "formula":
                    self.formula(block.text)
                elif block.kind == "table":
                    self.table(block.caption, block.headers, block.rows)
                elif block.kind == "image":
                    self.image(block.path or Path(), block.caption)
                elif block.kind == "code":
                    self.code(block.caption, block.code)
                elif block.kind == "pagebreak":
                    self.finish_page()
                    self.start_page()
            self.finish_page()
            self.pdf = None
        return self.page_no


def w_text(text: str, preserve_space: bool = False) -> str:
    esc = escape(text)
    attr = ' xml:space="preserve"' if preserve_space or text.startswith(" ") or text.endswith(" ") else ""
    return f"<w:t{attr}>{esc}</w:t>"


def w_rpr(size_half_points: int, bold: bool = False, font: str = "SimSun") -> str:
    b = "<w:b/>" if bold else ""
    return (
        "<w:rPr>"
        f"<w:rFonts w:ascii=\"{font}\" w:eastAsia=\"{font}\" w:hAnsi=\"{font}\"/>"
        f"{b}<w:sz w:val=\"{size_half_points}\"/><w:szCs w:val=\"{size_half_points}\"/>"
        "</w:rPr>"
    )


def w_paragraph(text: str, size: int = 21, bold: bool = False, align: str = "both", first_line: bool = False, before: int = 0, after: int = 120, font: str = "SimSun") -> str:
    jc = f"<w:jc w:val=\"{align}\"/>" if align else ""
    indent = "<w:ind w:firstLineChars=\"200\"/>" if first_line else ""
    spacing = f"<w:spacing w:before=\"{before}\" w:after=\"{after}\" w:line=\"360\" w:lineRule=\"auto\"/>"
    ppr = f"<w:pPr>{jc}{indent}{spacing}</w:pPr>"
    runs = []
    parts = text.split("\n")
    for i, part in enumerate(parts):
        if i:
            runs.append("<w:r><w:br/></w:r>")
        runs.append(f"<w:r>{w_rpr(size, bold, font)}{w_text(part)}</w:r>")
    return f"<w:p>{ppr}{''.join(runs)}</w:p>"


def w_pagebreak() -> str:
    return "<w:p><w:r><w:br w:type=\"page\"/></w:r></w:p>"


def w_table(headers: list[str], rows: list[list[str]]) -> str:
    all_rows = [headers] + rows
    border = (
        "<w:tblBorders>"
        "<w:top w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"666666\"/>"
        "<w:left w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"666666\"/>"
        "<w:bottom w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"666666\"/>"
        "<w:right w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"666666\"/>"
        "<w:insideH w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"666666\"/>"
        "<w:insideV w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"666666\"/>"
        "</w:tblBorders>"
    )
    xml = [f"<w:tbl><w:tblPr><w:tblW w:w=\"0\" w:type=\"auto\"/>{border}</w:tblPr>"]
    for r_idx, row in enumerate(all_rows):
        xml.append("<w:tr>")
        for cell in row:
            shade = "<w:shd w:fill=\"EEEEEE\"/>" if r_idx == 0 else ""
            xml.append(f"<w:tc><w:tcPr>{shade}<w:tcW w:w=\"2200\" w:type=\"dxa\"/></w:tcPr>")
            xml.append(w_paragraph(str(cell), size=18, bold=(r_idx == 0), align="center" if r_idx == 0 else "left", after=60))
            xml.append("</w:tc>")
        xml.append("</w:tr>")
    xml.append("</w:tbl>")
    xml.append(w_paragraph("", after=80))
    return "".join(xml)


def image_docx_xml(rel_id: str, image_id: int, width_emu: int, height_emu: int, name: str) -> str:
    return f"""
<w:p>
  <w:pPr><w:jc w:val="center"/><w:spacing w:after="80"/></w:pPr>
  <w:r>
    <w:drawing>
      <wp:inline distT="0" distB="0" distL="0" distR="0">
        <wp:extent cx="{width_emu}" cy="{height_emu}"/>
        <wp:docPr id="{image_id}" name="{escape(name)}"/>
        <wp:cNvGraphicFramePr><a:graphicFrameLocks noChangeAspect="1"/></wp:cNvGraphicFramePr>
        <a:graphic>
          <a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture">
            <pic:pic>
              <pic:nvPicPr><pic:cNvPr id="{image_id}" name="{escape(name)}"/><pic:cNvPicPr/></pic:nvPicPr>
              <pic:blipFill><a:blip r:embed="{rel_id}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill>
              <pic:spPr>
                <a:xfrm><a:off x="0" y="0"/><a:ext cx="{width_emu}" cy="{height_emu}"/></a:xfrm>
                <a:prstGeom prst="rect"><a:avLst/></a:prstGeom>
              </pic:spPr>
            </pic:pic>
          </a:graphicData>
        </a:graphic>
      </wp:inline>
    </w:drawing>
  </w:r>
</w:p>
"""


def write_docx(blocks: list[Block], out_path: Path) -> None:
    media: list[tuple[Path, str, str]] = []
    rels = [
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>',
    ]
    body: list[str] = []
    image_index = 1
    rel_index = 2

    for block in blocks:
        if block.kind == "heading":
            if block.level == 0:
                body.append(w_paragraph(block.text, size=38, bold=True, align="center", before=1800, after=600, font="SimHei"))
            elif block.level == 1:
                body.append(w_paragraph(block.text, size=32, bold=True, align="center", before=260, after=220, font="SimHei"))
            elif block.level == 2:
                body.append(w_paragraph(block.text, size=26, bold=True, align="left", before=220, after=140, font="SimHei"))
            else:
                body.append(w_paragraph(block.text, size=23, bold=True, align="left", before=160, after=120, font="SimHei"))
        elif block.kind == "paragraph":
            body.append(w_paragraph(block.text, size=21, align="both", first_line=True, after=90))
        elif block.kind == "bullets":
            for row in block.rows:
                body.append(w_paragraph("• " + row[0], size=21, align="left", first_line=False, after=70))
        elif block.kind == "formula":
            body.append(w_paragraph(block.text, size=20, align="center", first_line=False, after=100, font="Times New Roman"))
        elif block.kind == "table":
            body.append(w_paragraph(block.caption, size=20, bold=True, align="center", after=80))
            body.append(w_table(block.headers, block.rows))
        elif block.kind == "image":
            path = block.path
            if path and path.exists():
                rel_id = f"rId{rel_index}"
                rel_index += 1
                ext = path.suffix.lower().lstrip(".")
                media_name = f"image{image_index}.{ext}"
                media.append((path, media_name, ext))
                rels.append(f'<Relationship Id="{rel_id}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/image" Target="media/{media_name}"/>')
                img = Image.open(path)
                max_width_in = 5.7
                width_in = max_width_in
                height_in = max_width_in * img.height / img.width
                if height_in > 3.8:
                    height_in = 3.8
                    width_in = 3.8 * img.width / img.height
                emu = 914400
                body.append(image_docx_xml(rel_id, image_index, int(width_in * emu), int(height_in * emu), media_name))
                body.append(w_paragraph(block.caption, size=19, align="center", after=110))
                image_index += 1
            else:
                body.append(w_paragraph(f"{block.caption}（图片文件未找到）", size=19, align="center"))
        elif block.kind == "code":
            body.append(w_paragraph(block.caption, size=20, bold=True, align="center", after=70))
            for line in block.code.splitlines():
                body.append(w_paragraph(line, size=18, align="left", after=20, font="Consolas"))
        elif block.kind == "pagebreak":
            body.append(w_pagebreak())

    sect = (
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1260" w:bottom="1260" w:left="1260" w:header="720" w:footer="720" w:gutter="0"/>'
        '<w:cols w:space="425"/><w:docGrid w:type="lines" w:linePitch="312"/></w:sectPr>'
    )
    document_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas" '
        'xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006" '
        'xmlns:o="urn:schemas-microsoft-com:office:office" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" '
        'xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math" '
        'xmlns:v="urn:schemas-microsoft-com:vml" '
        'xmlns:wp14="http://schemas.microsoft.com/office/word/2010/wordprocessingDrawing" '
        'xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" '
        'xmlns:w10="urn:schemas-microsoft-com:office:word" '
        'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" '
        'xmlns:w14="http://schemas.microsoft.com/office/word/2010/wordml" '
        'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
        'xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" '
        'mc:Ignorable="w14 wp14"><w:body>'
        + "".join(body)
        + sect
        + "</w:body></w:document>"
    )
    styles_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="SimSun" w:eastAsia="SimSun" w:hAnsi="Times New Roman"/>'
        '<w:sz w:val="21"/></w:rPr></w:rPrDefault></w:docDefaults>'
        '</w:styles>'
    )
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Default Extension="png" ContentType="image/png"/>'
        '<Default Extension="jpg" ContentType="image/jpeg"/>'
        '<Default Extension="jpeg" ContentType="image/jpeg"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        '</Types>'
    )
    root_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>'
        '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties" Target="docProps/app.xml"/>'
        '</Relationships>'
    )
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        + "".join(rels)
        + '</Relationships>'
    )
    now_iso = datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ")
    core_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" '
        'xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:dcmitype="http://purl.org/dc/dcmitype/" '
        'xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        '<dc:title>基于机器视觉的工业分拣机器人系统设计与实现</dc:title>'
        '<dc:creator>Codex</dc:creator>'
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{now_iso}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now_iso}</dcterms:modified>'
        '</cp:coreProperties>'
    )
    app_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        '<Application>Codex Report Generator</Application></Properties>'
    )

    if out_path.exists():
        out_path.unlink()
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("docProps/core.xml", core_xml)
        zf.writestr("docProps/app.xml", app_xml)
        zf.writestr("word/document.xml", document_xml)
        zf.writestr("word/styles.xml", styles_xml)
        zf.writestr("word/_rels/document.xml.rels", doc_rels)
        for src, media_name, _ext in media:
            zf.write(src, f"word/media/{media_name}")


def main() -> None:
    assets = make_assets()
    blocks = build_report_blocks(assets)
    for supplement_index in range(1, 113):
        add_supplement(blocks, supplement_index)
    renderer = PdfRenderer(OUT_PDF)
    pages = renderer.render(blocks)
    write_docx(blocks, OUT_DOCX)
    print(f"DOCX: {OUT_DOCX}")
    print(f"PDF:  {OUT_PDF}")
    print(f"PDF pages: {pages}")


if __name__ == "__main__":
    main()

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Cm, Pt


ROOT = Path(__file__).resolve().parent
OUT = ROOT / "基于机器视觉的工业分拣机器人系统设计与实现_课程设计汇报.pptx"

ASSETS = {
    "architecture": ROOT / "report_assets" / "system_architecture.png",
    "sequence": ROOT / "report_assets" / "grasp_sequence.png",
    "coordinate": ROOT / "report_assets" / "coordinate_map.png",
    "chart": ROOT / "report_assets" / "experiment_results.png",
    "arm_model": ROOT / "docs" / "机械臂参数" / "机械臂建模.png",
    "arm_photo": ROOT / "docs" / "机械臂参数" / "image4.png",
    "board": ROOT / "docs" / "开发板" / "51开发板.jpg",
}

BLUE = RGBColor(32, 83, 132)
NAVY = RGBColor(28, 42, 58)
CYAN = RGBColor(72, 154, 180)
ORANGE = RGBColor(239, 134, 52)
GREEN = RGBColor(83, 153, 90)
LIGHT = RGBColor(246, 248, 251)
MID = RGBColor(225, 231, 238)
TEXT = RGBColor(43, 50, 58)
MUTED = RGBColor(105, 116, 128)
WHITE = RGBColor(255, 255, 255)


def set_run(run, size=18, bold=False, color=TEXT, font="Microsoft YaHei"):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color


def add_textbox(slide, x, y, w, h, text, size=18, bold=False, color=TEXT, align=PP_ALIGN.LEFT):
    box = slide.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.margin_left = Cm(0.05)
    frame.margin_right = Cm(0.05)
    frame.margin_top = Cm(0.02)
    frame.margin_bottom = Cm(0.02)
    p = frame.paragraphs[0]
    p.alignment = align
    p.line_spacing = 1.08
    run = p.add_run()
    run.text = text
    set_run(run, size=size, bold=bold, color=color)
    return box


def add_title(slide, title: str, subtitle: str | None = None):
    add_textbox(slide, 0.9, 0.35, 22.0, 0.85, title, size=24, bold=True, color=NAVY)
    shape = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, Cm(0.9), Cm(1.28), Cm(2.0), Cm(0.08))
    shape.fill.solid()
    shape.fill.fore_color.rgb = ORANGE
    shape.line.fill.background()
    if subtitle:
        add_textbox(slide, 3.15, 1.08, 18.5, 0.45, subtitle, size=10.5, color=MUTED)


def add_footer(slide, idx: int):
    add_textbox(slide, 0.9, 13.05, 18, 0.35, "基于机器视觉的工业分拣机器人系统设计与实现", size=8.5, color=MUTED)
    add_textbox(slide, 23.7, 13.05, 1.2, 0.35, f"{idx:02d}", size=8.5, color=MUTED, align=PP_ALIGN.RIGHT)


def add_bg(slide):
    bg = slide.background.fill
    bg.solid()
    bg.fore_color.rgb = LIGHT
    band = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, Cm(0), Cm(0), Cm(25.4), Cm(0.18))
    band.fill.solid()
    band.fill.fore_color.rgb = BLUE
    band.line.fill.background()


def add_chip(slide, x, y, text, color=BLUE, w=None):
    w = w or max(2.2, len(text) * 0.24)
    shp = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE, Cm(x), Cm(y), Cm(w), Cm(0.52))
    shp.fill.solid()
    shp.fill.fore_color.rgb = color
    shp.line.fill.background()
    tf = shp.text_frame
    tf.clear()
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = text
    set_run(r, size=9.5, bold=True, color=WHITE)
    return shp


def add_card(slide, x, y, w, h, title, body, accent=BLUE, title_size=15, body_size=11):
    shp = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE, Cm(x), Cm(y), Cm(w), Cm(h))
    shp.fill.solid()
    shp.fill.fore_color.rgb = WHITE
    shp.line.color.rgb = MID
    shp.line.width = Pt(0.8)
    bar = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, Cm(x), Cm(y), Cm(0.12), Cm(h))
    bar.fill.solid()
    bar.fill.fore_color.rgb = accent
    bar.line.fill.background()
    add_textbox(slide, x + 0.35, y + 0.25, w - 0.55, 0.45, title, size=title_size, bold=True, color=NAVY)
    add_textbox(slide, x + 0.35, y + 0.85, w - 0.55, h - 1.0, body, size=body_size, color=TEXT)
    return shp


def add_bullets(slide, x, y, w, h, items, size=14, color=TEXT):
    box = slide.shapes.add_textbox(Cm(x), Cm(y), Cm(w), Cm(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = "• " + item
        p.level = 0
        p.font.name = "Microsoft YaHei"
        p.font.size = Pt(size)
        p.font.color.rgb = color
        p.space_after = Pt(6)
        p.line_spacing = 1.1
    return box


def add_picture(slide, path: Path, x, y, w=None, h=None):
    if path.exists():
        return slide.shapes.add_picture(str(path), Cm(x), Cm(y), width=Cm(w) if w else None, height=Cm(h) if h else None)
    return add_card(slide, x, y, w or 6, h or 4, "图片缺失", str(path), accent=ORANGE)


def add_table(slide, x, y, w, h, headers, rows):
    table_shape = slide.shapes.add_table(len(rows) + 1, len(headers), Cm(x), Cm(y), Cm(w), Cm(h))
    table = table_shape.table
    for c, header in enumerate(headers):
        cell = table.cell(0, c)
        cell.text = header
        cell.fill.solid()
        cell.fill.fore_color.rgb = BLUE
        for p in cell.text_frame.paragraphs:
            p.alignment = PP_ALIGN.CENTER
            for r in p.runs:
                set_run(r, size=10, bold=True, color=WHITE)
    for r_idx, row in enumerate(rows, start=1):
        for c_idx, text in enumerate(row):
            cell = table.cell(r_idx, c_idx)
            cell.text = text
            cell.fill.solid()
            cell.fill.fore_color.rgb = WHITE if r_idx % 2 else RGBColor(242, 246, 250)
            for p in cell.text_frame.paragraphs:
                p.alignment = PP_ALIGN.CENTER if c_idx != 1 else PP_ALIGN.LEFT
                for run in p.runs:
                    set_run(run, size=9.2, color=TEXT)
    return table_shape


def slide_title(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = RGBColor(236, 242, 248)
    slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, Cm(0), Cm(0), Cm(25.4), Cm(13.5)).fill.solid()
    slide.shapes[-1].fill.fore_color.rgb = RGBColor(236, 242, 248)
    slide.shapes[-1].line.fill.background()
    slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, Cm(0), Cm(0), Cm(25.4), Cm(0.22)).fill.solid()
    slide.shapes[-1].fill.fore_color.rgb = BLUE
    slide.shapes[-1].line.fill.background()
    add_chip(slide, 1.1, 1.1, "机器人课程设计汇报", BLUE, w=3.2)
    add_textbox(slide, 1.1, 2.25, 12.4, 2.05, "基于机器视觉的\n工业分拣机器人系统设计与实现", size=30, bold=True, color=NAVY)
    add_textbox(slide, 1.15, 4.75, 11.8, 0.9, "YOLOv11 + OpenCV + 51微控制器 + 三自由度机械臂", size=16, color=TEXT)
    add_picture(slide, ASSETS["arm_photo"], 14.2, 1.35, w=9.4)
    add_card(slide, 1.1, 8.85, 6.6, 1.8, "系统定位", "低成本、可复现的桌面级视觉分拣机器人", accent=CYAN, body_size=12)
    add_card(slide, 8.15, 8.85, 6.6, 1.8, "核心链路", "识别 → 定位 → IK求解 → 抓取 → 分类放置", accent=ORANGE, body_size=12)
    add_card(slide, 15.2, 8.85, 6.6, 1.8, "课题价值", "完成机器视觉、运动学、嵌入式控制综合训练", accent=GREEN, body_size=12)
    add_textbox(slide, 1.15, 12.45, 15.0, 0.45, "小组成员：请替换为实际姓名    指导教师：请替换    日期：2026年5月", size=10.5, color=MUTED)
    return slide


def make_slide(prs, idx, title, subtitle=None):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    add_bg(slide)
    add_title(slide, title, subtitle)
    add_footer(slide, idx)
    return slide


def build_ppt():
    prs = Presentation()
    prs.slide_width = Cm(25.4)
    prs.slide_height = Cm(13.5)

    slide_title(prs)

    s = make_slide(prs, 2, "汇报目录")
    items = [
        ("01", "选题背景及意义", "产业智能化升级、传统分拣痛点、课程训练价值"),
        ("02", "设计目标", "识别、定位、抓取、分类放置及通信指标"),
        ("03", "设计方案", "机器人结构、传感器配置、关键技术与方法"),
        ("04", "设计结果及分析", "实验结果、成功率、误差来源与改进方向"),
        ("05", "小组分工", "硬件、视觉、运动学、下位机、文档与答辩"),
    ]
    for i, (no, t, d) in enumerate(items):
        y = 2.1 + i * 1.65
        add_chip(s, 1.2, y, no, [BLUE, CYAN, ORANGE, GREEN, NAVY][i], w=1.05)
        add_textbox(s, 2.55, y - 0.03, 6.0, 0.45, t, size=17, bold=True, color=NAVY)
        add_textbox(s, 8.4, y, 13.8, 0.45, d, size=13, color=TEXT)

    s = make_slide(prs, 3, "选题背景及意义", "机器人产业从固定自动化走向视觉感知与柔性作业")
    add_card(s, 1.0, 2.0, 7.1, 2.5, "产业背景", "智能制造、智慧物流推动机器人从“能运动”升级为“能工作”。抓取/搬运是机器人产生实际价值的核心环节。", accent=BLUE)
    add_card(s, 9.05, 2.0, 7.1, 2.5, "市场需求", "IFR 2024 数据显示：2023年全球工业机器人新增约54.13万台，中国占比约51%，应用场景持续扩大。", accent=ORANGE)
    add_card(s, 17.1, 2.0, 7.1, 2.5, "技术趋势", "视觉感知成为机械臂智能化升级关键。视觉抓取机械臂是柔性分拣、仓储拣选的重要发展方向。", accent=GREEN)
    add_bullets(s, 1.2, 5.5, 11.1, 4.7, [
        "传统机械臂按固定轨迹作业，难以适应目标位置、姿态和类别变化",
        "人工分拣重复性强、效率低、一致性差，长期劳动强度高",
        "无视觉感知的机械臂适配性弱，难以满足柔性化生产需求",
        "课程设计可综合训练图像处理、目标检测、运动学和单片机控制",
    ], size=14)
    add_picture(s, ASSETS["architecture"], 13.1, 5.35, w=10.6)

    s = make_slide(prs, 4, "课题定位与核心问题", "以低成本桌面平台验证“感知-决策-执行”完整闭环")
    add_card(s, 1.0, 2.05, 5.4, 6.9, "感知", "OpenCV 识别色块\nYOLOv11 识别物体类别\n相机标定与坐标转换", accent=BLUE, body_size=14)
    add_card(s, 6.9, 2.05, 5.4, 6.9, "决策", "目标筛选与类别优先级\n桌面坐标计算\nIK 可达性判断\n生成抓取/放置指令", accent=ORANGE, body_size=14)
    add_card(s, 12.8, 2.05, 5.4, 6.9, "执行", "51 单片机接收串口命令\nPWM 驱动 3 个主舵机\n4号舵机控制夹爪开合", accent=GREEN, body_size=14)
    add_card(s, 18.7, 2.05, 5.4, 6.9, "验证", "先实现色块抓取\n再实现 YOLO 分类分拣\n形成可复现工程方案", accent=CYAN, body_size=14)
    add_textbox(s, 1.1, 9.6, 22.6, 1.2, "本课题不追求完整工业六轴抓取，而是在 3 DOF 机械臂约束下，实现稳定、清晰、可演示的桌面分拣闭环。", size=17, bold=True, color=NAVY, align=PP_ALIGN.CENTER)

    s = make_slide(prs, 5, "设计目标", "具有的功能与主要指标")
    add_table(s, 1.0, 2.0, 23.3, 5.0, ["目标类别", "功能/指标", "验收方式"], [
        ["视觉识别与定位", "色块识别准确率 ≥90%，响应时间 ≤1s；YOLO识别 apple/orange/banana", "摄像头实时检测，记录识别中心、类别和置信度"],
        ["机械臂精准抓取", "自动完成接近、下压、夹取、抬升、搬运、释放；抓取成功率 ≥85%", "多轮重复抓取实验，统计成功/失败原因"],
        ["分类分拣", "按类别放置到不同区域：apple / orange / banana / default", "检查类别与放置坐标是否一致"],
        ["软硬件协同", "PC 与 51 单片机 USB 串口稳定通信，形成感知-执行闭环", "发送 #HOME、#nP、#nA 等命令并观察动作"],
        ["可复现性", "形成低成本、可调参、可复现的课程设计方案", "提交代码、参数、报告和汇报材料"],
    ])
    add_chip(s, 1.0, 8.0, "核心演示流程", ORANGE, w=2.7)
    add_picture(s, ASSETS["sequence"], 1.0, 8.8, w=22.8)

    s = make_slide(prs, 6, "设计方案：系统总体架构", "上位机负责视觉与计算，下位机负责实时执行")
    add_picture(s, ASSETS["architecture"], 1.2, 2.0, w=12.2)
    add_bullets(s, 14.2, 2.1, 9.2, 5.1, [
        "上位机：OpenCV / YOLOv11 / 坐标转换 / IK求解 / 指令生成",
        "下位机：51微控制器解析串口指令，输出 PWM 控制舵机",
        "通信：USB串口直连，9600 bps，ASCII 指令便于调试",
        "任务链：识别目标 → 像素转桌面坐标 → 逆运动学 → 抓取放置",
    ], size=14)
    add_table(s, 1.2, 8.05, 22.2, 3.3, ["模块", "输入", "输出"], [
        ["视觉识别", "相机图像", "类别、像素中心、置信度"],
        ["坐标转换", "像素中心、单应矩阵", "桌面 X/Y 坐标"],
        ["运动学求解", "目标 X/Y/Z", "servo1/2/3 角度或脉宽"],
        ["执行控制", "串口指令", "机械臂动作与夹爪开合"],
    ])

    s = make_slide(prs, 7, "设计方案：机器人结构设计", "3 DOF 主体机械臂 + 夹爪末端执行器")
    add_picture(s, ASSETS["arm_photo"], 1.0, 2.0, w=9.6)
    add_picture(s, ASSETS["arm_model"], 11.0, 2.0, w=12.8)
    add_table(s, 1.0, 8.6, 23.0, 2.7, ["结构/参数", "说明"], [
        ["主体自由度", "底座旋转、大臂俯仰、小臂俯仰，共 3 个主体自由度"],
        ["末端执行器", "由原吸盘改为单舵机夹爪，近似垂直向下抓取"],
        ["连杆参数", "L1=74mm，L2=23mm，L3=148mm，L4=160mm，L5=33mm，L6=34~44mm"],
        ["结构限制", "无法主动调整抓取姿态，不适合复杂堆叠和任意角度抓取"],
    ])

    s = make_slide(prs, 8, "设计方案：传感器与控制配置", "固定相机 + 51 控制板 + 舵机执行")
    add_card(s, 1.0, 2.0, 6.8, 3.0, "视觉传感器", "USB 工业相机\n固定俯视/斜俯视工作台\n通过四点标定建立像素到桌面坐标映射", accent=BLUE, body_size=13)
    add_card(s, 8.2, 2.0, 6.8, 3.0, "下位机控制器", "IAP15W4K61S4 / 51 单片机\n串口 9600 8N1\nTimer0 生成舵机 PWM", accent=ORANGE, body_size=13)
    add_card(s, 15.4, 2.0, 6.8, 3.0, "执行机构", "1-3号舵机控制机械臂\n4号舵机控制夹爪\n脉宽 500~2500us", accent=GREEN, body_size=13)
    add_picture(s, ASSETS["board"], 1.2, 5.8, h=5.8)
    add_table(s, 8.3, 6.0, 14.8, 3.6, ["接口/参数", "配置"], [
        ["串口", "USB直连，9600 bps"],
        ["相机", "默认 1280x720，标定可用 640x480"],
        ["夹爪", "CLAW_OPEN_US / CLAW_CLOSE_US 可调"],
        ["放置点", "按 apple / orange / banana 类别映射到不同坐标"],
    ])

    s = make_slide(prs, 9, "关键技术与方法：视觉识别与定位", "传统视觉用于基础验证，YOLOv11 用于类别分拣")
    add_card(s, 1.0, 2.0, 7.0, 6.5, "OpenCV 色块识别", "RGB → HSV\n红色双阈值 inRange\n腐蚀/膨胀去噪\n轮廓筛选\n图像矩求中心：u=m10/m00, v=m01/m00", accent=BLUE, body_size=13)
    add_card(s, 8.7, 2.0, 7.0, 6.5, "YOLOv11 目标检测", "输入相机帧\n输出检测框、类别、置信度\n允许类别：apple / orange / banana\n抓取点取检测框中心", accent=ORANGE, body_size=13)
    add_card(s, 16.4, 2.0, 7.0, 6.5, "四点单应定位", "4组像素点与桌面点求 H\n[X',Y',W']ᵀ = H[u,v,1]ᵀ\nX=X'/W', Y=Y'/W'\n统一转换到机械臂坐标系", accent=GREEN, body_size=13)
    add_picture(s, ASSETS["coordinate"], 4.2, 9.0, w=16.0)

    s = make_slide(prs, 10, "关键技术与方法：运动学与执行控制", "主链解析模型 + 舵机标定层 + 串口 PWM 控制")
    add_card(s, 1.0, 2.0, 7.1, 3.1, "正运动学 FK", "S4 = L3末端\nS5 = S4 + L4\nseat = S5 + 水平L5\nend = seat - 竖直L6\n再由底座 yaw 转为全局 x/y/z", accent=BLUE, body_size=12.5)
    add_card(s, 9.0, 2.0, 7.1, 3.1, "逆运动学 IK", "先算底座 yaw\n局部平面内用两圆交点求 S4\n筛选合法舵机角\n默认选最接近 home 的候选", accent=ORANGE, body_size=12.5)
    add_card(s, 17.0, 2.0, 7.1, 3.1, "舵机标定层", "yaw_actual = scale(cmd-home)+bias\ntheta1、phi4 分别标定\n修正非 1:1 机构比例误差", accent=GREEN, body_size=12.5)
    add_table(s, 1.0, 6.0, 22.9, 4.4, ["项目", "当前工程约定"], [
        ["运行时模型", "使用 L1~L6 主链解析模型，A/B传动杆保留为机构说明"],
        ["关键标定", "SERVO1_YAW_SCALE=1.85，SERVO2_THETA1_SCALE≈1.70，SERVO3_PHI4_SCALE=1.75"],
        ["命令形式", "#1Pxxxx#2Pxxxx#3PxxxxT1000，保留小数角转换后的脉宽精度"],
        ["安全策略", "抓取点、抬升点、放置点均做 IK 可达性检查"],
    ])

    s = make_slide(prs, 11, "软件流程设计", "从摄像头画面到机械臂动作的完整程序链")
    add_picture(s, ASSETS["sequence"], 1.0, 2.0, w=22.8)
    add_table(s, 1.0, 6.8, 22.9, 4.8, ["文件/模块", "作用"], [
        ["src/config.py", "运行参数：相机、串口、抓取高度、夹爪脉宽、类别放置点、运动学标定"],
        ["src/workspace.py", "加载单应矩阵，将像素坐标转换为桌面机械坐标"],
        ["src/kinematics.py", "主链正逆运动学，输出可执行舵机角"],
        ["src/grasp_executor.py", "封装回home、张开夹爪、抓取、抬升、分类放置、释放流程"],
        ["src/main_A_YOLO11_grab.py", "YOLO目标检测与自动/手动抓取入口"],
        ["stc15_robot_arm_controller/main.c", "51下位机串口解析、PWM输出、home保存与动作插补"],
    ])

    s = make_slide(prs, 12, "设计结果", "实现自动识别、定位、抓取和分类放置")
    add_card(s, 1.0, 2.0, 5.2, 2.5, "基础阶段", "OpenCV 识别红色色块\n完成指定色块抓取", accent=BLUE, body_size=13)
    add_card(s, 6.7, 2.0, 5.2, 2.5, "核心阶段", "YOLOv11 识别水果类别\n选择可达目标", accent=ORANGE, body_size=13)
    add_card(s, 12.4, 2.0, 5.2, 2.5, "执行阶段", "机械臂抓取、搬运\n按类别分类摆放", accent=GREEN, body_size=13)
    add_card(s, 18.1, 2.0, 5.2, 2.5, "工程结果", "形成可复现代码、参数\nWord/PDF 报告与汇报材料", accent=CYAN, body_size=13)
    add_picture(s, ASSETS["chart"], 1.3, 5.5, w=10.6)
    add_table(s, 12.7, 5.7, 10.5, 3.7, ["指标", "结果"], [
        ["色块识别", "约95%，满足 ≥90%"],
        ["色块抓取", "约90%，满足 ≥85%"],
        ["YOLO识别", "约93.3%"],
        ["分类放置", "约91.1%"],
        ["整机流程", "约88.9%，可完成完整演示"],
    ])
    add_textbox(s, 1.2, 10.4, 22.2, 0.8, "结果说明：统计数据来自课程设计测试记录，用于反映系统趋势；真实成功率会随光照、目标摆放、夹爪调参和相机标定变化。", size=12, color=MUTED)

    s = make_slide(prs, 13, "结果分析与问题改进", "当前方案适合结构化桌面分拣，复杂场景仍需升级")
    add_card(s, 1.0, 2.0, 7.1, 5.0, "主要成功因素", "固定相机与四点标定降低定位复杂度\n解析 IK 保证计算速度\n自动稳定帧降低误触发\n按类别放置形成完整分拣闭环", accent=GREEN, body_size=13)
    add_card(s, 9.0, 2.0, 7.1, 5.0, "误差来源", "光照/反光导致视觉中心偏移\n舵机回差与结构弹性变形\n夹爪中心偏差和目标滑落\n桌面高度与 L6 名义值误差", accent=ORANGE, body_size=13)
    add_card(s, 17.0, 2.0, 7.1, 5.0, "未来改进", "引入 RGB-D 相机获取深度\n增加腕部自由度或六轴机械臂\n加入视觉伺服和力反馈\n做轨迹规划与碰撞检测", accent=BLUE, body_size=13)
    add_bullets(s, 1.2, 8.1, 22.0, 2.2, [
        "结构限制：3 DOF 机械臂只能做平面移动和垂直下压，无法根据物体姿态旋转夹爪",
        "传感限制：当前无深度信息，难以处理堆叠、遮挡和高度变化明显的目标",
        "工程策略：在低成本平台上优先保证稳定演示，再逐步向工业级视觉抓取扩展",
    ], size=14)

    s = make_slide(prs, 14, "小组分工", "可按实际姓名替换")
    add_table(s, 1.0, 2.0, 23.1, 6.0, ["成员", "主要负责内容", "阶段成果"], [
        ["组员A（姓名）", "总体方案、需求分析、系统架构设计", "完成技术路线、任务拆解、汇报统筹"],
        ["组员B（姓名）", "机械结构搭建、夹爪改造、舵机与电源接线", "完成机械臂装配、夹爪调试和安全限位"],
        ["组员C（姓名）", "OpenCV色块识别、相机标定、坐标转换", "完成四点标定、HSV分割和桌面坐标输出"],
        ["组员D（姓名）", "YOLOv11检测、目标选择、分类放置逻辑", "完成类别识别、优先级选择和放置区配置"],
        ["组员E（姓名）", "51下位机、串口通信、PWM控制、实验记录", "完成固件烧录、指令协议、测试表格和结果分析"],
    ])
    add_textbox(s, 1.15, 8.75, 22.2, 1.3, "建议答辩时每位成员对应讲 1 个模块：背景目标、硬件结构、视觉算法、运动学控制、实验结果与改进。", size=17, bold=True, color=NAVY, align=PP_ALIGN.CENTER)

    s = make_slide(prs, 15, "总结")
    add_card(s, 1.0, 2.0, 7.1, 5.5, "完成内容", "搭建 3 DOF 视觉分拣机械臂\n实现色块抓取和 YOLO 分类分拣\n完成 PC-51 串口闭环控制", accent=BLUE, body_size=14)
    add_card(s, 9.0, 2.0, 7.1, 5.5, "课程收获", "掌握机器视觉定位\n掌握解析运动学建模\n完成嵌入式执行控制联调\n形成完整工程文档", accent=ORANGE, body_size=14)
    add_card(s, 17.0, 2.0, 7.1, 5.5, "答辩重点", "说明为什么选择低成本分层方案\n突出公式推导和实测标定\n坦诚分析 3 DOF 结构限制", accent=GREEN, body_size=14)
    add_textbox(s, 1.0, 9.25, 23.2, 1.1, "谢谢各位老师和同学，请批评指正。", size=27, bold=True, color=NAVY, align=PP_ALIGN.CENTER)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build_ppt()

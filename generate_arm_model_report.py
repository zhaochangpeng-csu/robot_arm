from __future__ import annotations

from pathlib import Path

from generate_course_report import B, C, F, H, I, P, PB, T, PdfRenderer, write_docx
from src.config import (
    APPROACH_CLEARANCE_MM,
    CLASS_PLACE_POSITIONS,
    KINEMATICS_L6_NOMINAL_MM,
    LIFT_CLEARANCE_MM,
    PICK_Z_MM,
    SERVO1_YAW_BIAS_DEG,
    SERVO1_YAW_SCALE,
    SERVO2_THETA1_BIAS_DEG,
    SERVO2_THETA1_SCALE,
    SERVO3_PHI4_BIAS_DEG,
    SERVO3_PHI4_SCALE,
)
from src.kinematics import PalletizingArmKinematics


ROOT = Path(__file__).resolve().parent
OUT_DOCX = ROOT / "机械臂建模与运动学原理报告.docx"
OUT_PDF = ROOT / "机械臂建模与运动学原理报告.pdf"


def fmt_tuple(value):
    if value is None:
        return "不可达"
    return f"({value[0]:.2f}, {value[1]:.2f}, {value[2]:.2f})"


def build_blocks():
    arm = PalletizingArmKinematics()
    home_fk = arm.forward_kinematics(60, 65, 55)
    sample_points = [
        ("标定点/抓取点A", (300.0, 0.0, PICK_Z_MM)),
        ("标定点/抓取点B", (300.0, -50.0, PICK_Z_MM)),
        ("标定点/抓取点C", (350.0, 50.0, PICK_Z_MM)),
        ("apple放置点", CLASS_PLACE_POSITIONS["apple"]),
        ("orange放置点", CLASS_PLACE_POSITIONS["orange"]),
        ("banana放置点", CLASS_PLACE_POSITIONS["banana"]),
        ("default放置点", CLASS_PLACE_POSITIONS["default"]),
    ]
    ik_rows = []
    for name, point in sample_points:
        ik = arm.inverse_kinematics(*point)
        if ik is None:
            fk = "-"
            error = "-"
        else:
            fk_value = arm.forward_kinematics(*ik)
            fk = f"({fk_value[0]:.1f}, {fk_value[1]:.1f}, {fk_value[2]:.1f})"
            error = f"{((fk_value[0]-point[0])**2 + (fk_value[1]-point[1])**2 + (fk_value[2]-point[2])**2) ** 0.5:.2f}"
        ik_rows.append([name, f"({point[0]:.1f}, {point[1]:.1f}, {point[2]:.1f})", fmt_tuple(ik), fk, error])

    blocks = [
        H(0, "机械臂建模与运动学原理报告"),
        P("基于项目代码的机械臂数学建模、正逆运动学推导与执行原理说明"),
        P("适用项目：基于机器视觉的工业分拣机器人系统设计与实现"),
        P("代码依据：src/kinematics.py、src/config.py、src/workspace.py、src/grasp_executor.py、tools/control/robot_arm_controller.py"),
        PB(),
        H(1, "摘要"),
        P("本文依据项目当前代码实现，对桌面级三自由度分拣机械臂的建模方法和运动学原理进行系统说明。项目中的机械臂实际具有 L1-L6 六段主要结构和 A、B 两组传动杆，但运行时控制并不对完整闭链机构做数值约束求解，而是采用“主链解析模型 + 舵机标定层”的工程模型。该模型以二号舵机轴 S 为局部平面原点，以 L3、L4、L5、L6 构成末端主链，通过底座偏航确定目标所在竖直平面，再在该平面内求解末端位置。"),
        P("报告首先定义全局坐标系、局部平面坐标系和舵机角变量；随后推导正运动学公式，给出由 servo1、servo2、servo3 计算末端全局坐标的过程；再利用两圆交点法推导逆运动学，说明如何由目标坐标反求最多两个几何候选并筛选合法舵机角。最后结合项目代码说明舵机比例标定、PWM 脉宽映射、视觉坐标映射和抓取路径可达性检查。"),
        P("关键词：机械臂建模；正运动学；逆运动学；两圆交点；舵机标定；PWM控制；抓取路径规划"),
        H(1, "1 建模对象与代码依据"),
        H(2, "1.1 机械臂结构与工程简化"),
        P("项目使用的是桌面级轻量机械臂，主体执行自由度为 3 个：一号舵机控制底座绕竖直轴旋转，二号舵机控制 L3 在竖直平面内摆动，三号舵机控制 L4 的下压角。末端原吸盘结构已替换为夹爪，夹爪由 4 号舵机控制开合。由于机械结构通过外部传动杆使末端执行器近似保持竖直向下，系统并不对夹爪姿态做主动控制。"),
        P("从机构说明看，机械臂包含 L1-L6 主体连杆，并存在 A1-A8、B1-B3 等传动杆。完整物理机构属于带闭链约束的平面连杆机构，如果严格建模，需要列写多个杆长约束方程并求解传动杆角度。但课程系统的控制目标是桌面平面内的目标抓取，末端姿态由机械结构被动保证，因此项目代码采用主链解析模型：运行时只使用 L1-L6 的等效几何位置求解，A/B 传动杆作为结构说明保留，不参与 FK/IK 数值计算。"),
        B([
            "优点：模型简单、参数少、计算快，适合上位机实时调用和课程设计调试。",
            "代价：不能精确描述传动杆受力、间隙、弹性变形和末端姿态微小变化。",
            "适用条件：目标放在桌面平面附近，夹爪垂直下压抓取，对末端姿态自由度要求不高。",
        ]),
        I(ROOT / "docs" / "机械臂参数" / "机械臂建模.png", "图1-1 机械臂主链与传动杆结构示意"),
        H(2, "1.2 连杆参数与舵机参数"),
        T("表1-1 主链连杆参数", ["符号", "物理含义", "数值"], [
            ["L1", "底座底部到第一个水平连杆 L2 的高度", "74 mm"],
            ["L2", "L1 顶部到二号舵机轴 S 的水平距离", "23 mm"],
            ["L3", "二号舵机轴 S 到三号关节轴 S4 的距离", "148 mm"],
            ["L4", "三号关节轴 S4 到四号关节轴 S5 的距离", "160 mm"],
            ["L5", "四号关节轴 S5 到夹爪座/末端座的水平距离", "33 mm"],
            ["L6", "夹爪等效竖直长度，弹簧/末端结构等效", f"物理范围 34~44 mm，当前代码名义值 {KINEMATICS_L6_NOMINAL_MM:.1f} mm"],
        ]),
        T("表1-2 舵机 home、范围与代码参数", ["参数", "代码变量/约定", "当前值"], [
            ["一号舵机 home", "servo1_home", "60 deg"],
            ["二号舵机 home", "servo2_home", "65 deg"],
            ["三号舵机 home", "servo3_home", "55 deg"],
            ["一号舵机范围", "servo1_cmd_min/max", "20~100 deg"],
            ["二号舵机范围", "servo2_min/max", "20~80 deg"],
            ["三号舵机范围", "servo3_min/max", "50~90 deg"],
            ["底座偏航比例", "SERVO1_YAW_SCALE", f"{SERVO1_YAW_SCALE:.2f}"],
            ["L3 几何角比例", "SERVO2_THETA1_SCALE", f"{SERVO2_THETA1_SCALE:.2f}"],
            ["L4 下压角比例", "SERVO3_PHI4_SCALE", f"{SERVO3_PHI4_SCALE:.2f}"],
        ]),
        H(1, "2 坐标系与变量定义"),
        H(2, "2.1 全局坐标系"),
        P("项目代码约定全局坐标系以 L1 与地面的接触点为原点 O。X 轴指向机械臂前方，Y 轴指向机械臂左侧，Z 轴竖直向上。视觉系统最终输出的桌面坐标也会转换到该全局坐标系下，因此抓取目标可表示为 P=(x,y,z)。"),
        P("底座一号舵机只改变机械臂所在的竖直工作平面。给定目标点 (x,y,z)，平面内径向距离为 r=sqrt(x^2+y^2)，偏航角为 yaw=atan2(y,x)。"),
        F("r = sqrt(x^2 + y^2),    yaw = atan2(y, x)"),
        H(2, "2.2 局部平面坐标系"),
        P("为了简化二号、三号舵机的运动学求解，代码在内部使用局部平面坐标系。局部原点为二号舵机轴中心 S，局部 x 轴沿机械臂前方水平，局部 z 轴竖直向上。全局坐标中的径向 r 和高度 z 通过 L2、L1 偏移转换到局部坐标："),
        F("end_local_x = r - L2,    end_local_z = z - L1"),
        P("局部坐标系把三维问题化成二维平面问题。servo1 负责选择竖直平面，servo2 和 servo3 负责在该平面内调节末端位置。"),
        H(2, "2.3 舵机命令角与几何角"),
        P("项目中舵机命令角不直接等于真实几何角。代码通过三个比例标定层把舵机命令角转换成几何角："),
        F(f"yaw_actual = {SERVO1_YAW_SCALE:.2f} * (servo1_cmd - 60) + {SERVO1_YAW_BIAS_DEG:.1f}"),
        F(f"theta1_actual = {SERVO2_THETA1_SCALE:.2f} * (65 - servo2_cmd) + {SERVO2_THETA1_BIAS_DEG:.1f}"),
        F(f"phi4_actual = {SERVO3_PHI4_SCALE:.2f} * (servo3_cmd - 55) + {SERVO3_PHI4_BIAS_DEG:.1f}"),
        P("其中 theta1 表示 L3 相对竖直方向的转角。servo2 增大时，theta1 减小，L3 向后收缩。phi4 表示 L4 相对 home 水平位姿的下压角，phi4 为正时 L4 下压。代码中又定义 alpha4=-phi4，把“下压为正”的工程角转换成数学平面内的方向角。"),
        F("alpha4 = -phi4"),
        H(1, "3 正运动学模型推导"),
        H(2, "3.1 局部平面内主链求解"),
        P("正运动学的输入是三个主体舵机命令角 servo1、servo2、servo3，输出是末端夹爪等效点在全局坐标系下的位置 (x,y,z)。首先由标定层得到 yaw、theta1、phi4，并转换为弧度。"),
        F("theta1_rad = theta1 * pi / 180,    alpha4_rad = -phi4 * pi / 180"),
        P("L3 从局部原点 S 出发，以竖直方向为零角。根据三角关系，L3 末端 S4 的局部坐标为："),
        F("S4_x = L3 * sin(theta1),    S4_z = L3 * cos(theta1)"),
        P("L4 从 S4 出发，其方向角 alpha4 以局部 +x 水平向前为零角，向上为正。因此 S5 坐标为："),
        F("S5_x = S4_x + L4 * cos(alpha4),    S5_z = S4_z + L4 * sin(alpha4)"),
        P("L5 被建模为末端座前方的水平偏移，L6 被建模为夹爪/末端执行器的竖直向下偏移。因此："),
        F("seat_x = S5_x + L5,    seat_z = S5_z"),
        F("end_local_x = seat_x,    end_local_z = seat_z - L6"),
        H(2, "3.2 从局部坐标回到全局坐标"),
        P("局部末端坐标需要加回 L2、L1 偏移，得到底座坐标系下的径向距离 radial 和高度 z："),
        F("radial = L2 + end_local_x,    z = L1 + end_local_z"),
        P("最后用底座偏航角 yaw 将径向距离展开到全局 X-Y 平面："),
        F("x = radial * cos(yaw),    y = radial * sin(yaw),    z = z"),
        P("这就是 src/kinematics.py 中 forward_state() 和 forward_kinematics() 的核心。forward_kinematics() 最终把结果四舍五入到 0.1 mm，用于调试输出。"),
        T("表3-1 home 位姿正运动学计算结果", ["输入舵机角", "代码输出末端坐标"], [
            ["servo=(60, 65, 55)", f"({home_fk[0]:.1f}, {home_fk[1]:.1f}, {home_fk[2]:.1f}) mm"],
        ]),
        H(1, "4 逆运动学模型推导"),
        H(2, "4.1 逆运动学问题拆解"),
        P("逆运动学的输入是目标末端全局坐标 P=(x,y,z)，输出是使末端到达该点的 servo1、servo2、servo3。代码采用解析求解，步骤为：先由 x、y 求底座 yaw 和 servo1；再把目标转入局部平面；最后在局部平面内用两圆交点求 servo2、servo3。"),
        F("servo1_cmd = 60 + (atan2(y,x) - yaw_bias) / yaw_scale"),
        P("如果 servo1 不在 20~100 deg 范围内，目标直接判定为不可达。"),
        H(2, "4.2 由目标点反推 S5"),
        P("目标点先转换为局部末端点 end_local："),
        F("radial = sqrt(x^2 + y^2)"),
        F("end_local = (radial - L2, z - L1)"),
        P("由于正运动学中 end = seat - (0,L6)，seat = S5 + (L5,0)，因此可以反推 S5："),
        F("seat = (end_local_x, end_local_z + L6)"),
        F("S5 = (seat_x - L5, seat_z)"),
        P("这样，逆运动学问题转化为：已知 S、S5、L3、L4，求中间关节 S4，使得 |S4-S|=L3 且 |S5-S4|=L4。"),
        H(2, "4.3 两圆交点法推导"),
        P("设圆1圆心为 S=(x0,z0)，半径 R0=L3；圆2圆心为 S5=(x1,z1)，半径 R1=L4。令："),
        F("dx = x1 - x0,    dz = z1 - z0,    d = sqrt(dx^2 + dz^2)"),
        P("两圆存在交点需要满足："),
        F("|R0 - R1| <= d <= R0 + R1,    d > 0"),
        P("沿两圆圆心连线方向，交点投影到圆心连线上的距离为："),
        F("a = (R0^2 - R1^2 + d^2) / (2d)"),
        P("交点相对投影点的垂直距离为："),
        F("h = sqrt(R0^2 - a^2)"),
        P("投影点 M 为："),
        F("M_x = x0 + a * dx / d,    M_z = z0 + a * dz / d"),
        P("圆心连线的单位法向量可取 (-dz/d, dx/d)，因此两个交点为："),
        F("S4 = (M_x, M_z) ± h * (-dz/d, dx/d)"),
        P("这对应代码中的 _circle_intersections()。当 h=0 时两圆相切，只有一个候选；当 h>0 时存在两个候选，通常对应肘上/肘下两种构型。"),
        H(2, "4.4 由 S4 反求舵机角"),
        P("得到 S4 后，先根据 L3 的方向计算 theta1："),
        F("theta1 = atan2(S4_x, S4_z)"),
        P("再根据 S4 到 S5 的方向计算 L4 的数学方向角 alpha4："),
        F("alpha4 = atan2(S5_z - S4_z, S5_x - S4_x)"),
        P("由于工程定义中 phi4 为下压角，且 alpha4 向上为正，所以："),
        F("phi4 = -alpha4"),
        P("最后由标定层反算舵机命令角："),
        F("servo2_cmd = 65 - (theta1 - theta1_bias) / theta1_scale"),
        F("servo3_cmd = 55 + (phi4 - phi4_bias) / phi4_scale"),
        P("候选解还必须经过舵机范围检查：servo1 在 20~100 deg，servo2 在 20~80 deg，servo3 在 50~90 deg。代码会用正运动学回代计算误差，并将合法候选按与 home 位姿的角度差排序，默认选择动作幅度最小的一组。"),
        T("表4-1 当前参数下的逆运动学样例", ["点位", "目标坐标/mm", "IK输出 servo1/2/3 deg", "FK回代坐标/mm", "回代误差/mm"], ik_rows),
        P("从表4-1可以看到，某些配置点可能在当前 L6、舵机比例和角度限制下被判定为不可达。这不是程序错误，而是 IK 模型与机械臂工作空间共同作用的结果。实际分拣前应使用 can_execute_target() 对抓取点和放置点做预检查，并根据实机情况调整放置区坐标或安全高度。"),
        H(1, "5 视觉坐标到机械坐标的建模关系"),
        P("机械臂建模最终要服务视觉抓取。视觉模块输出目标像素中心 (u,v)，workspace.py 使用 OpenCV 的 perspectiveTransform 和四点单应矩阵 H 将像素坐标变换到桌面机械坐标。齐次形式为："),
        F("[X', Y', W']^T = H [u, v, 1]^T"),
        F("X = X' / W',    Y = Y' / W'"),
        P("四点标定文件 homography_meta.json 中保存了图像点和对应机器人桌面点。当前标定点为："),
        T("表5-1 当前四点标定数据", ["序号", "图像点(u,v)", "机器人桌面点(X,Y) mm"], [
            ["1", "(138, 179)", "(300, -50)"],
            ["2", "(403, 161)", "(300, 50)"],
            ["3", "(407, 292)", "(350, 50)"],
            ["4", "(145, 303)", "(350, -50)"],
        ]),
        P("为了补偿标定坐标轴和机械臂基座坐标轴之间可能存在的方向差，workspace.py 在单应变换后还提供轴修正：是否交换 X/Y、X/Y 符号翻转、X/Y 平移偏置。当前 config.py 中这些修正均为默认值：不交换、不翻转、偏置为 0。"),
        F("if swap_xy: X,Y = Y,X"),
        F("X_robot = X * WORKSPACE_X_SIGN + WORKSPACE_X_OFFSET_MM"),
        F("Y_robot = Y * WORKSPACE_Y_SIGN + WORKSPACE_Y_OFFSET_MM"),
        I(ROOT / "report_assets" / "coordinate_map.png", "图5-1 机器人桌面坐标系与放置区示意"),
        H(1, "6 舵机执行与 PWM 控制原理"),
        H(2, "6.1 角度到脉宽映射"),
        P("上位机最终需要把 IK 输出的舵机角发送给下位机。tools/control/robot_arm_controller.py 中定义舵机脉宽范围为 500~2500 us，角度范围为 0~180 deg，线性映射关系为："),
        F("pulse_us = 500 + angle_deg / 180 * (2500 - 500)"),
        P("即："),
        F("pulse_us = 500 + 11.111... * angle_deg"),
        P("move_angles_precise() 会先把浮点角度转成整数脉宽，再使用 #nPxxxxTyyyy 形式下发。这样比直接发送整数角度更能保留 IK 求解得到的小数角精度。"),
        H(2, "6.2 串口指令与动作插补"),
        P("下位机接收 ASCII 指令，例如 #1P1500#2P1600#3P1400T800。T 后面的时间表示目标动作时长。固件中每 20 ms 作为一个舵机控制帧，根据 move_time_ms 计算需要插补的帧数，再逐步把当前脉宽逼近目标脉宽。"),
        F("frames = move_time_ms / 20"),
        F("step = (target_pulse - current_pulse) / frames"),
        P("这种简单插补可以避免舵机瞬间大幅跳变，降低机械冲击。夹爪也通过 4 号舵机脉宽控制：CLAW_OPEN_US 表示张开，CLAW_CLOSE_US 表示闭合。当前配置为张开 1000 us，闭合 2000 us，动作时间 1000 ms。"),
        T("表6-1 执行层关键参数", ["参数", "当前值", "含义"], [
            ["CLAW_OPEN_US", "1000 us", "夹爪张开脉宽"],
            ["CLAW_CLOSE_US", "2000 us", "夹爪闭合脉宽"],
            ["CLAW_MOVE_MS", "1000 ms", "夹爪开合动作时间"],
            ["HOME_MOVE_MS", "1000 ms", "回 home 动作时间"],
            ["MOVE_SETTLE_SEC", "2.0 s", "机械臂运动后稳定等待"],
        ]),
        H(1, "7 抓取路径规划与可达性检查"),
        P("grasp_executor.py 把视觉目标转换为可执行动作序列。给定目标 GraspTarget(x,y,z,label)，系统先根据 label 查询分类放置点，再计算抓取上方点、放置上方点和中转高度："),
        F(f"pick_above_z = z + approach_clearance = z + {APPROACH_CLEARANCE_MM:.1f}"),
        F(f"place_above_z = place_z + approach_clearance = place_z + {APPROACH_CLEARANCE_MM:.1f}"),
        F(f"transit_z = max(z + lift_clearance, pick_above_z, place_above_z), lift_clearance={LIFT_CLEARANCE_MM:.1f}"),
        P("执行前，can_execute_target() 会检查以下关键点是否都有 IK 解："),
        B([
            "(x, y, pick_above_z)：目标正上方安全点",
            "(x, y, z)：实际夹取点",
            "(x, y, transit_z)：抓取后抬升点",
            "(place_x, place_y, transit_z)：转移到放置区上方",
            "(place_x, place_y, place_z)：实际释放点",
        ]),
        P("只有所有关键点都可达，系统才执行抓取。该策略虽然不是连续轨迹规划，但可以在低成本平台上有效避免明显不可达动作。"),
        I(ROOT / "report_assets" / "grasp_sequence.png", "图7-1 项目代码中的抓取-搬运-释放动作序列"),
        H(1, "8 误差来源与模型适用边界"),
        P("本项目模型是面向课程设计和桌面分拣的工程近似模型，误差主要来自以下几个方面。"),
        B([
            "几何参数误差：L1-L6 的测量误差、夹爪等效长度 L6 的变化会直接影响 FK/IK。",
            "舵机比例误差：实机舵机命令角和机构几何角不是严格 1:1，因此需要 yaw_scale、theta1_scale、phi4_scale 标定。",
            "结构误差：轻量机械臂存在齿隙、传动杆间隙、塑料件弹性形变和负载下垂。",
            "视觉误差：单应矩阵假设目标位于同一桌面平面，物体高度、相机畸变和标定点误差都会造成坐标偏移。",
            "末端约束：3 DOF 结构不能主动调节夹爪绕竖直轴的旋转角，不适合任意姿态物体抓取。",
        ]),
        P("因此，该模型最适合以下场景：目标较轻、目标高度变化不大、桌面平面固定、抓取姿态可用垂直下压近似、相机安装稳定。若要扩展到复杂堆叠和任意姿态抓取，应引入 RGB-D 深度信息、六自由度机械臂、末端姿态控制和视觉伺服。"),
        H(1, "9 结论"),
        P("项目代码中的机械臂建模采用了清晰的分层思想：视觉模块负责输出目标桌面坐标，运动学模块负责把目标坐标转换为舵机角，执行模块负责把舵机角转换为脉宽并控制机械臂运动。数学上，正运动学由 L3、L4、L5、L6 主链逐段累加得到末端局部坐标，再由 L1、L2 和 yaw 转为全局坐标；逆运动学则先求 yaw，再在局部平面中用两圆交点法求 S4，并由 S4 反推出 theta1、phi4 和舵机命令角。"),
        P("这种模型没有追求完整闭链机构的高精度描述，而是针对课程设计中的桌面抓取任务做了合理简化。结合舵机标定层和关键点可达性检查后，模型能够支撑机器人完成识别、定位、抓取、搬运和分类放置流程。后续提升方向主要是增加机械自由度、引入深度视觉、加入闭环伺服和更完整的误差标定。"),
        PB(),
        H(1, "附录：关键代码逻辑摘录"),
        C("附录A 正运动学核心逻辑（对应 src/kinematics.py）", "\n".join([
            "theta1 = theta1_scale * (servo2_home - servo2_cmd) + theta1_bias",
            "phi4 = phi4_scale * (servo3_cmd - servo3_home) + phi4_bias",
            "alpha4 = -phi4",
            "S4 = (L3 * sin(theta1), L3 * cos(theta1))",
            "S5 = S4 + (L4 * cos(alpha4), L4 * sin(alpha4))",
            "seat = (S5.x + L5, S5.z)",
            "end_local = (seat.x, seat.z - L6)",
            "radial = L2 + end_local.x",
            "z = L1 + end_local.z",
            "x = radial * cos(yaw)",
            "y = radial * sin(yaw)",
        ])),
        C("附录B 逆运动学核心逻辑（对应 src/kinematics.py）", "\n".join([
            "servo1 = servo1_home + (atan2(y, x) - yaw_bias) / yaw_scale",
            "radial = hypot(x, y)",
            "end_local = (radial - L2, z - L1)",
            "seat = (end_local.x, end_local.z + L6)",
            "S5 = (seat.x - L5, seat.z)",
            "S4_candidates = circle_intersections(center=S, radius=L3, center=S5, radius=L4)",
            "theta1 = atan2(S4.x, S4.z)",
            "alpha4 = atan2(S5.z - S4.z, S5.x - S4.x)",
            "phi4 = -alpha4",
            "servo2 = servo2_home - (theta1 - theta1_bias) / theta1_scale",
            "servo3 = servo3_home + (phi4 - phi4_bias) / phi4_scale",
            "filter by servo ranges, then choose candidate closest to home",
        ])),
        C("附录C 抓取可达性检查（对应 src/grasp_executor.py）", "\n".join([
            "pick_above_z = target_z + approach_clearance",
            "place_above_z = place_z + approach_clearance",
            "transit_z = max(target_z + lift_clearance, pick_above_z, place_above_z)",
            "checkpoints = [",
            "    (target_x, target_y, pick_above_z),",
            "    (target_x, target_y, target_z),",
            "    (target_x, target_y, transit_z),",
            "    (place_x, place_y, transit_z),",
            "    (place_x, place_y, place_z),",
            "]",
            "return all(inverse_kinematics(point) is not None for point in checkpoints)",
        ])),
    ]
    return blocks


def main() -> None:
    blocks = build_blocks()
    PdfRenderer(OUT_PDF).render(blocks)
    write_docx(blocks, OUT_DOCX)
    print(f"DOCX: {OUT_DOCX}")
    print(f"PDF:  {OUT_PDF}")


if __name__ == "__main__":
    main()

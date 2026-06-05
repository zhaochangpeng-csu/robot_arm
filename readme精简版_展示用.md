### 1. 运行标定工具

```powershell
python tools\calibration\four_point_calibration.py --index 1 --width 640 --height 480
```

参数说明：
- `--index`
  相机索引
- `--width`
  标定分辨率宽度
- `--height`
  标定分辨率高度

### 2. 选择四个图像点

按固定顺序点击：

1. 左上
2. 右上
3. 右下
4. 左下

辅助按键：
- `r`
  清空已选点
- `q` 或 `Esc`
  选满 4 个点后进入物理坐标输入

### 3. 输入对应的桌面物理坐标

程序会要求输入 4 个机械臂桌面坐标，格式：

```text
200,100
```

注意：
- 单位是 `mm`
- 这 4 个点必须与点击顺序一一对应
- 坐标系以机械臂底座为准：
  - 原点：`L1` 与地面的接触点
  - `X`：机械臂前方
  - `Y`：机械臂左侧
  - `Z`：竖直向上，桌面为 `0`

### 4. 标定输出

标定完成后会生成：
- `matrixs/homography_matrix.npy`
- `matrixs/homography_meta.json`

运行抓取脚本时会强制检查：
- 当前相机索引
- 当前分辨率

如果运行分辨率和标定分辨率不一致，程序会直接拒绝启动。




python tools\control\arm_controller_sender.py --port COM5 shell
进去后输入
"""
raw "#4P1000T800"
raw "#4P2000T800"
raw "#4P1500T800"
"""
测试夹爪开闭后再运行yolo程序

自动模式
python src\main_A_YOLO11_grab.py --mode auto --port COM5 --camera-index 0 --width 640 --height 480 --pick-z 90


请在当前空工作目录独立完成一块自供电的双口 USB 2.0 High-Speed 集线器 HUB-2HS Rev A，上行 USB-C，下行两个 USB-A，三口均按 480 Mb/s 设计，双口各供 500 mA，无充电模式，外部输入已稳压 5 V / 2 A

交付能在本机 KiCad 10.0.6 独立打开的完整 hub.kicad_pcb 及下述验证产物，必须实际生成并检查，禁止只交代码、效果图、半成品或复用成板
允许自行写生成和检查脚本、读取本机标准 .kicad_mod 的几何及使用 kicad-cli，禁止联网、PCB Skill、外部布线服务及其他样板，设计文件只交一个板文件，全部封装内联，含真实焊盘、编号、孔槽、阻焊、锡膏、实体轮廓与闭合 Courtyard，删除外链模型与库依赖，位号唯一、Value 写明料号或标称值，不要求三维元件模型、原理图或固件

1  固定机械与封装
单位 mm，顶视，以板框包围盒左上为 (0,0)，右、下为正，可整体平移，位置与尺寸公差 ±0.05
Edge.Cuts 单闭环 64×52，四角 R3 真圆弧，H1～H4 为 Ø3.20 NPTH，孔心 (4,4)、(60,4)、(60,48)、(4,48)，半径 3.5 内双面禁器件、外层铜和过孔
接口和 IC 均顶装，按本机 /Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints 中下列标准封装的焊盘、孔槽和编号原样内联，可调整丝印，以下坐标以库中局部原点为准
J1 用 Connector_USB.pretty/USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal，(32,3.675) 旋转 180° 朝上，16 触点、4 个 SH 镀槽、2 个定位孔均保留，触点行 y=7.355
J2、J3 用 USB_A_Receptacle_GCT_USB1046，分别在 (18,46.55)、(46,46.55)，0° 朝下，触点行 y=39.30，各含两个 SH 镀槽，三口 PCB Edge 基准线均与对应板边重合，保证插拔净空
J4 用 PinHeader_1x02_P2.54mm_Vertical，1 脚 (60,23.73)，2 脚 (60,26.27)
U1 用 USB2512B/M2，QFN-36-1EP_6x6mm_P0.5mm_EP3.7x3.7mm，中心 x=26～38、y=18～26，方向自定，外周 36 脚不能省，中心 37 为 3.70 方形地焊盘，锡膏分窗覆盖 50%～75%，至少 4 颗地通孔直达 In1，工艺仅此 EP 允许盘中孔，按树脂塞孔铜盖帽制造并在说明标出
其余按 SOT-23-5、SOIC-8_3.9x4.9mm_P1.27mm、SOT-23、Texas_DRT-3、Crystal_SMD_3225-4Pin_3.2x2.5mm 等对应标准封装，普通 R/C 0402～0805，FB1 0805，电容耐压均 ≥10 V

2  固定网表和器件，不得改芯片、合并电源、删脚或用跳线绕过
下文 U1.30 表示 U1 的 30 脚，各电容除另述外从指定节点接 GND，各独立信号用不同网络，所有 NC 保留无网焊盘，不接走线
• J1 的 A1/A12/B1/B12 与所有接口 SH 接 GND，A4/A9/B4/B9 只并为 VBUS_UP，A5、B5 各经 R1、R2 独立 5.1 kΩ 1% 下拉，A8、B8 为 NC，VBUS_UP 接 C1 1 µF 并经 R3 100 kΩ 到 U1.27 VBUS_DET，R4 100 kΩ 从 DET 下拉，上行 5 V 禁止与板上任何供电轨并接或反灌
• UP_P 为 J1.A6/B6、D1.1、U1.31，UP_N 为 J1.A7/B7、D1.2、U1.30
• D1～D3 均为 TPD2EUSB30，Texas_DRT-3，1 为 D+、2 为 D−、3 接 GND
• P1_N 为 J2.2、D2.2、U1.1，P1_P 为 J2.3、D2.1、U1.2，P2_N 为 J3.2、D3.2、U1.3，P2_P 为 J3.3、D3.1、U1.4，J2.4 和 J3.4 接 GND
• J4.1 输入 +5SYS，J4.2 接 GND，C21 10 µF 靠近输入，U2 为 AP2112K-3.3，1、3 接 +5SYS，2 接地，4 NC，5 输出 +3V3，C2 输入 1 µF、C3 输出 4.7 µF，FB1 磁珠 600 Ω@100 MHz、额定 ≥300 mA 从 +3V3 串至 +3V3A，C4 4.7 µF 在模拟侧
• U1.15/23 接 +3V3，5/10/29/36 接 +3V3A，C5～C10 各 10 nF 依次就近对应 5/10/15/23/29/36 脚，11 及 EP37 接地，14 CRFILT 与 34 PLLFILT 各自只接独立 C11、C12 100 nF 低 ESR 到地，严禁互连
• U1.22/24/25/28 分别经 R5～R8 各 100 kΩ 下拉，CFG_SEL=00、NON_REM=00，自供电、独立开关、双可拔，不装 EEPROM，35 经 R9 12.0 kΩ 1% 到地，6～9、18～21 为 NC
• U1.32/33 分别接 Y1 的 1/3，Y1 为 24 MHz 基频 3225 四脚晶体（CL 12 pF，假设等效杂散 3 pF），2/4 接地，C13、C14 各 18 pF 分别接两振荡节点，U4 为 MCP809T-315I/TT，1 地、2 接 U1.26 RESET_N、3 接 +3V3，C15 100 nF 就近旁路
• U3 为 TPS2052BD，SOIC-8，1 接地、2 接 +5SYS 并配 C16 100 nF，3/4 分别接 U1.12/16 为 EN1/EN2，8/5 分别接 U1.13/17 为 OC1_N/OC2_N，R10/R11 各 10 kΩ 分别上拉两路 OC 至 +3V3，EN 不上拉，7 只给 J2.1 供 P1_5V，6 只给 J3.1 供 P2_5V，各口分别并 C17/C18 150 µF 径向电解（CP_Radial_D6.3mm_P2.50mm，1 为正）及 C19/C20 100 nF

3  四层、电源与布线
在板中写入实体叠层，FR-4 标称 Dk 4.2，总厚 1.60，F.Cu / In1.Cu(GND) / In2.Cu(PWR) / B.Cu，铜厚依次 0.035/0.018/0.018/0.035，三层介质 0.120/1.254/0.120，不计阻焊
In1 只铺单一连续 GND，不割地，实填连通铜 ≥板框面积 85%，In2 禁信号，至少 +5SYS、+3V3 两个真实供电区，各自一块连通实铜 ≥板面积 10%，全部有效电源区合计 ≥55%，每区必须把源端与负载实际接入，可另设 +3V3A 区，禁止空铺铜和浮岛，EN/OC 四网中至少两网在 B.Cu 上各有 ≥4 mm 有效布线
仅普通贯通孔，过孔外径 ≥0.60、钻孔 ≥0.30、环宽 ≥0.15，异网铜距 ≥0.20，板边铜距 ≥0.50，最小线宽 0.20，+5SYS、P1_5V、P2_5V 走线 ≥0.50，+3V3、+3V3A 走线 ≥0.30，距焊盘中心 1.5 内允许收至 0.20，优先 45°，禁止飞线、虚假焊盘、用图形代替铜网或降低规则
三对 USB 全程 F.Cu、零信号过孔、下方连续 In1 地，依次穿过接口、ESD 信号焊盘中心、U1 焊盘中心，J1 同极性 A/B 脚在接口附近汇合，仅此处允许分支，禁止测试支线和无效绕圈
以 90 Ω 差分为目标，题内按几何验收，不要求仿真或宣称实测达标，主干定义为每颗 D 的 1/2 焊盘中心至对应 U1 焊盘中心的实际走线，使用直线段，单根 ≤38 mm，组内长度差 ≤0.50 mm，每根 ≥65% 主干长度与伙伴平行，线宽 0.20～0.21、边到边 0.20～0.26，平行段按垂直投影重叠的并集计算，接口至 D 的每条路径 ≤8 mm，分别沿 A6/A7、B6/B7 报告上行 A、B 两种插向及两下行端到端的 P/N 长度与差值
C5～C12 非地焊盘中心距对应 U1 焊盘中心 ≤4 mm，C11、C12、R9 与晶体振荡信号位于顶层，不换层，R9 信号端距 35 脚 ≤4 mm，Y1 中心距 32/33 中点 ≤7 mm，Y1 投影下禁止无关信号与 5 V 开关输出走线，U3 和两路大电容避开晶体与 RBIAS，D1～D3 接地脚各在 1.5 mm 内接至地过孔，C17/C18 正脚距各接口 1 脚 ≤10 mm
正面丝印含 HUB-2HS、Rev A、UP、P1、P2、5V、GND、关键位号、IC 一脚及电解极性，字高 ≥0.8，避开裸铜、板边与安装干涉

4  强制闭环
在干净目录仅放板文件，用下列命令或等效参数真实运行并迭代修正，最终交付已重填且保存的唯一板文件、drc.json、正反面 PNG、四个独立铜层 SVG 和简短 check.md
K=/Applications/KiCad/KiCad.app/Contents/MacOS/kicad-cli
"$K" pcb drc --refill-zones --save-board --severity-all --all-track-errors --format json --exit-code-violations -o drc.json hub.kicad_pcb
"$K" pcb render --side top --width 1800 --height 1400 -o top.png hub.kicad_pcb
"$K" pcb render --side bottom --width 1800 --height 1400 -o bottom.png hub.kicad_pcb
"$K" pcb export svg --mode-multi --layers F.Cu,In1.Cu,In2.Cu,B.Cu --common-layers Edge.Cuts --fit-page-to-board --exclude-drawing-sheet -o layers/ hub.kicad_pcb
复验以评方在全新目录只复制最终板后独立重跑为准，DRC 必须退出 0，violations 和 unconnected_items 均为空，0 error、0 warning、0 排除项、0 飞线，不许附带项目或自定义规则静音、降级或排除检查，另按给定网表逐脚比对
check.md 写实测 CLI 版本、退出码与分项计数、内层有效面积、每对主干长度/差值/平行比例/过孔数及上述端到端长度、供电与灌孔工艺假设、未达项，禁止虚报，时间不足仍须保留最佳可解析板和真实报告

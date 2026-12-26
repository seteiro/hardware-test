# 02 · Christmas Pelican Bike Light PCB · 圣诞鹈鹕夜骑彩灯板

**[English](#english) · [中文](#中文)**

> 🎬 **Companion 30s 3D Comedy Short (Video & Blender Workflow)**: [`seteiro/animation-test/projects/xmas-pelican-pcb-comedy-m4`](https://github.com/seteiro/animation-test/tree/main/projects/xmas-pelican-pcb-comedy-m4) — a 30s Pixar-style short where a plump 3D Christmas pelican gets pressed by a hydraulic ram straight into this exact `xmas_pelican.glb` PCB!

<p align="center">
  <img src="./build/iso.png" alt="Isometric 3D render" width="49%">
  <img src="./build/top.png" alt="Top view render" width="49%">
</p>
<p align="center">
  <img src="./build/bottom.png" alt="Bottom view render" width="49%">
  <img src="./docs/reference_design.png" alt="Concept reference" width="49%">
</p>

---

## English

A functional **2-layer festive art PCB** shaped like a Christmas-hat pelican riding a bicycle (`131.58 × 108.18 mm`, 1.6 mm FR-4, ENIG gold finish, matte green soldermask, white silkscreen).

### Highlights & Verification
- **KiCad 10.0.6 Standalone DRC**: **`0 violations / 0 warnings / 0 exclusions / 0 unconnected items`** (see [`build/drc.json`](./build/drc.json) & [`build/verification.json`](./build/verification.json)).
- **Circuit Function**: 5 V USB-C power-only ornament (`J1` GCT USB4125 with `5.1 kΩ` CC1/CC2 pulldowns). The exposed chest photoresistor (`LDR1`) is a light-activated switch driving a `74HC132D` Schmitt-trigger NAND gate + `AO3401` P-MOSFET:
  - **In daylight**: all 6 LEDs stay off.
  - **Covered / at night**: steady 5 mm cool-white headlight (`D1`) and deep-red taillight (`D2`) turn on, while the 4 Santa-hat brim SMD LEDs (`D3/D5` Phase A vs `D4/D6` Phase B) alternate in a holiday flash cycle.
- **Board Complexity**: 23 footprints · 67 verified pad-to-net assignments · 17 nets · 154 routed tracks · 12 tented vias · 45 ENIG exposed-gold art openings · 10 spoked wheel cutouts + Ø3.20 mm lanyard hole.
- **Ready to Manufacture & Render**: Complete Gerbers & Excellon drills ([`build/xmas_pelican_fab.zip`](./build/xmas_pelican_fab.zip) & [`build/fab/`](./build/fab/)), KiCad PCB/project files, full 31-mesh 3D model ([`build/xmas_pelican.glb`](./build/xmas_pelican.glb)), and exact millimeter component manifest ([`build/components_manifest.json`](./build/components_manifest.json)).

### Directory Layout
```text
pcb/02-xmas-pelican-bike-light/
├── build/
│   ├── xmas_pelican_bike_light.kicad_pcb   # Editable KiCad 10 board
│   ├── xmas_pelican_bike_light.kicad_pro   # KiCad project
│   ├── xmas_pelican.glb                    # 31-mesh 3D PCB model (for Blender / viewers)
│   ├── components_manifest.json            # Exact coordinates for D1-D6, LDR1, J1, etc.
│   ├── xmas_pelican_fab.zip                # Ready-to-order fabrication package
│   ├── fab/                                # Gerbers, drill files, stackup job
│   ├── drc.json / verification.json        # Machine-verified 0/0 DRC & netlist audit
│   └── top.png / bottom.png / iso.png      # KiCad raytraced 3D renders
├── tools/                                  # Pure-Python procedural PCB generator & release scripts
└── docs/
    ├── check.md                            # Full manufacturing, pad-audit & electrical notes
    └── reference_design.png                # Concept reference artwork
```

---

## 中文

一块可直接打样点亮的 **双层圣诞艺术 PCB**（`131.58 × 108.18 mm`，1.6 mm FR-4，ENIG 沉金，哑光深绿阻焊，白丝印），外形为戴圣诞帽骑单车的鹈鹕。

### 核心亮点与验证
- **KiCad 10.0.6 独立 DRC**：**`0 违规 / 0 警告 / 0 豁免 / 0 未连接项`**（详见 [`build/drc.json`](./build/drc.json) 与 [`build/verification.json`](./build/verification.json)）。
- **完整硬件电路**：5V USB-C 供电（`J1` 带 `5.1 kΩ` CC1/CC2 下拉），胸口金色光敏电阻 `LDR1` 作为「遮光开关」驱动 `74HC132D` 施密特与非门 + `AO3401` P-MOSFET：
  - **明亮环境**：6 颗 LED 全部熄灭；
  - **遮住光敏电阻 / 夜晚**：前 5 mm 冷白大灯（`D1`）与后 5 mm 深红尾灯（`D2`）常亮，圣诞帽檐 4 颗 0805 贴片彩灯（`D3/D5` 与 `D4/D6`）交替闪烁。
- **工程与制造文件齐全**：23 个封装、67 个核验焊盘、17 条网络、154 条走线、12 个盖油过孔、45 处沉金开窗艺术纹样，提供完整 Gerber/钻孔包（[`build/xmas_pelican_fab.zip`](./build/xmas_pelican_fab.zip)）、KiCad 工程、31 网格真 3D 模型（[`build/xmas_pelican.glb`](./build/xmas_pelican.glb)）、精确元件坐标清单（[`build/components_manifest.json`](./build/components_manifest.json)）以及全套纯 Python 生成脚本（[`tools/`](./tools/)）和详细核验文档（[`docs/check.md`](./docs/check.md)）。
- **联动视频与工作流**：本硬件工程的真实 3D 模型被直接导入到了 [`seteiro/animation-test`](https://github.com/seteiro/animation-test/tree/main/projects/xmas-pelican-pcb-comedy-m4) 的 30 秒 3D 喜剧短片《鹈鹕被液压机按成圣诞 PCB》中。

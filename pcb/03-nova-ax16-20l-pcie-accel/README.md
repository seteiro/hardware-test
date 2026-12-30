# 03 · NOVA-AX16 20-Layer PCIe Gen5 x16 Accelerator PCB & 3D Code-to-Silicon Visualizer · 20 层 PCIe Gen5 加速卡与代码生长 3D 可视化

**[English](#english) · [中文](#中文)**

> 📦 **Full 6-Revision Hardware History (Rev 0.1 → Rev 0.6 + Manufacturing Gerbers / STEP / Scripts)**: [`seteiro/nova-ax16-20l-pcb`](https://github.com/seteiro/nova-ax16-20l-pcb) — this archive packages the final **Rev 0.6** KiCad 10 design, verification artifacts, and a **100% offline Three.js + GLSL 3D "Code-on-3D-Planes" visualizer** that replays how code constructs a 20-layer accelerator board layer by layer.

<p align="center">
  <img src="./viz-3d/previews/large_4.png" alt="Chapter 1 — Board silhouette and code planes" width="49%">
  <img src="./viz-3d/previews/large_24.png" alt="Chapter 3 — 20-layer exploded high-speed trace growth" width="49%">
</p>
<p align="center">
  <img src="./viz-3d/previews/large_34.png" alt="Chapter 4 — 2,349 VIPPO and backdrilled vias" width="49%">
  <img src="./viz-3d/previews/large_56.png" alt="Chapter 6 — Full 34-mesh CNC mechanical assembly" width="49%">
</p>

---

## English

**NOVA-AX16 Rev 0.6** is a Half-Height, Half-Length (**HHHL**) **20-layer PCIe Gen5 x16 AI/Compute Accelerator PCB** (`167.65 × 68.90 × 1.60 mm`, Panasonic Megtron 6 `Dk 3.34 / Df 0.0037`) with complete high-speed fanout, multi-rail power delivery, VIPPO & backdrill engineering, and a 34-mesh CNC thermal/mechanical assembly.

### Highlights & Verification (Rev 0.6)
- **Board Geometry & Stackup**: 20 copper layers (`167.65 × 68.90 × 1.60 mm`), **8,196** real copper trace segments across **293** routed nets (out of 2,754 total netlist entries), **2,349** real vias (**1,616** VIPPO + **102** backdrilled high-speed stubs), and **524** placed footprints.
- **DRC & 3D Mechanical Clearance**: **`0` KiCad DRC violations** and **`0` mechanical collisions** across 1,572 checked 3D mesh pairs (see [`rev06/mechanical_clearance_rev06.json`](./rev06/mechanical_clearance_rev06.json) and [`rev06/rev06_comparison.json`](./rev06/rev06_comparison.json)).
- **Engineering Status Note**: Tagged `production_ready: false / FAB_HOLD` as an open engineering review reference (preserved faithfully without fabricating fab sign-off).

### Interactive 3D "Code-to-Silicon" Visualizer (`viz-3d/`)
Built by **`GPT-6.3 Astra [MAX]`** (`xhigh` reasoning), [`viz-3d/`](./viz-3d/) is a **100% offline** Three.js + custom GLSL experience (zero CDN dependencies) driven directly by real geometry extracted from [`rev06/pcie_accel_20l_rev06.kicad_pcb`](./rev06/pcie_accel_20l_rev06.kicad_pcb) and the 34-mesh mechanical GLB ([`viz-3d/assets/nova_ax16_mech_rev06.glb`](./viz-3d/assets/nova_ax16_mech_rev06.glb)):

- **6-Chapter 56-Second Narrative**:
  1. `0:00–0:08` **Board Outline & Foundation** — HHHL PCIe Gen5 x16 edge fingers & mounting silhouette
  2. `0:08–0:18` **20-Layer Stackup Explosion** — Live floating Python code planes interleaved with Megtron 6 copper layers
  3. `0:18–0:30` **High-Speed Differential & Power Routing** — All 8,196 real copper segments growing progressively by net class
  4. `0:30–0:40` **VIPPO & Backdrill Matrix** — 2,349 real vias with highlighted VIPPO (1,616) and backdrilled stubs (102)
  5. `0:40–0:49` **524 Components & Core Silicon** — BGA ASIC, VRM power stages, QSFP-DD/PCIe interfaces, and SMD array
  6. `0:49–0:56` **34-Mesh CNC Mechanical Assembly** — Anodized heatsink, copper heat-pipes, retention backplate, and PCIe bracket locking onto the board
- **Public Domain Score**: Synchronized with **Antonín Dvořák — Symphony No. 9 in E minor, Op. 95 ("From the New World"), IV. *Allegro con fuoco*** (`Public domain`, Wikimedia Commons).

#### Quick Start (Local Browser)
```bash
cd pcb/03-nova-ax16-20l-pcie-accel/viz-3d
python3 -m http.server 8080
# Open http://127.0.0.1:8080 in Chrome / Safari / Firefox
```

- **Interactive Controls**:
  - `Space` — Play / Pause · `1`–`6` — Jump to chapter · Drag / Scroll — Free 3D Orbit
  - `D` — Director camera vs. free orbit · `C` — Toggle 3D code planes · `M` — Toggle mechanical GLB assembly
  - `A` — Toggle Dvořák score & contact SFX · `H` — Hide/show HUD controls
  - **Explode Slider / Auto** — Manually scrub 20-layer vertical separation at any moment
- **Deterministic Recording API**: Open `?record=1` to lock HUD/controls for headless capture and drive exact timestamps via `window.__novaViz.setTime(t)`.

### Directory Layout
```text
pcb/03-nova-ax16-20l-pcie-accel/
├── README.md                               # This document
├── rev06/
│   ├── pcie_accel_20l_rev06.kicad_pcb      # Real 20-layer KiCad 10 PCB (18.3 MB)
│   ├── pcie_accel_20l_rev06.kicad_pro      # KiCad project file
│   ├── pcie_accel_20l_rev06.kicad_sch      # Schematic entry file
│   ├── render_top_3d_rev06.png             # KiCad 3D raytraced top view
│   ├── render_bottom_3d_rev06.png          # KiCad 3D raytraced bottom view
│   ├── mech_exploded_rev06.png             # Mechanical exploded stack render
│   ├── mechanical_clearance_rev06.json     # 1,572-pair 3D clearance audit (0 collisions)
│   └── rev06_comparison.json               # Rev 0.5 → Rev 0.6 delta & DRC verification
└── viz-3d/
    ├── index.html / styles.css             # Offline Three.js 3D code-growth app
    ├── src/                                # glb_loader, code_planes, pcb_scene, director, audio, main
    ├── data/                               # Extracted 20-layer geometry (pcb_20l.json) & timeline
    ├── assets/                             # 34-mesh mechanical GLB + Public Domain Dvořák MP3
    ├── vendor/                             # Bundled Three.js + OrbitControls (100% offline)
    └── previews/                           # 1080p keyframe screenshots
```

---

## 中文

**NOVA-AX16 Rev 0.6** 是一块半高半长（**HHHL**）**20 层 PCIe Gen5 x16 加速卡 PCB**（`167.65 × 68.90 × 1.60 mm`，Panasonic Megtron 6 高速板材 `Dk 3.34 / Df 0.0037`），涵盖高速差分扇出、多相供电、盘中孔（VIPPO）与背钻（Backdrill）工艺以及 34 网格 CNC 散热结构件总成。

> 📦 完整的 **Rev 0.1 → Rev 0.6 六代演进历史、制造 Gerber / STEP / 构建脚本** 请参见独立硬件仓库：[`seteiro/nova-ax16-20l-pcb`](https://github.com/seteiro/nova-ax16-20l-pcb)。本目录归档最终 **Rev 0.6** 核心板件、检验报告，以及基于真实 KiCad 几何数据构建的 **纯离线 Three.js + GLSL「代码平面生长 3D 可视化」**。

### 核心数据与验证（Rev 0.6）
- **真实 20 层板级规模**：`167.65 × 68.90 × 1.60 mm`、**20 层铜箔**、**8,196 段**真实铜走线（覆盖 293 条已布线网络 / 2,754 条总网表项）、**2,349 颗**真实过孔（含 **1,616 颗 VIPPO 盘中孔** 与 **102 处高速背钻**）、**524 个**真实封装。
- **DRC 与结构干涉审计**：KiCad DRC **`0` 违规**，3D 结构件 1,572 对网格全量碰撞检测 **`0` 干涉**（详见 [`rev06/mechanical_clearance_rev06.json`](./rev06/mechanical_clearance_rev06.json) 与 [`rev06/rev06_comparison.json`](./rev06/rev06_comparison.json)）。
- **工程状态说明**：如实保留 `production_ready: false / FAB_HOLD` 工程评审参考标记，不虚标量产签收。

### 离线 3D「代码生长」交互演示（`viz-3d/`）
由 **`GPT-6.3 Astra [MAX]`**（最高推理档位 `xhigh`）编写实现，全程零外部 CDN 依赖，直接从 [`rev06/pcie_accel_20l_rev06.kicad_pcb`](./rev06/pcie_accel_20l_rev06.kicad_pcb) 解析真实铜箔与过孔坐标，并以 `< 0.01 mm` 精度对齐加载 34 网格真实结构件 GLB：

- **六章 56 秒建造演进**：
  1. `0:00–0:08` **板框与金手指奠基** — HHHL 轮廓与 PCIe Gen5 x16 边沿金手指
  2. `0:08–0:18` **20 层叠层垂直展开** — 悬浮 3D Python 代码平面与 20 层 Megtron 6 铜层逐层穿插
  3. `0:18–0:30` **高速差分与供电网络生长** — 8,196 段真实走线按网络类别流光生长
  4. `0:30–0:40` **VIPPO 与背钻过孔矩阵** — 2,349 颗过孔中分层高亮 1,616 颗盘中孔与 102 处背钻残桩
  5. `0:40–0:49` **524 颗器件落位** — 主控 BGA、多相 VRM、高速连接器与阻容阵列成型
  6. `0:49–0:56` **34 网格 CNC 散热结构合体** — 阳极氧化鳍片、铜热管、加固背板与挡片精准合拢
- **公版领域激昂配乐**：同步配乐采用 **安东宁·德沃夏克《第九交响曲“自新大陆”》第四乐章（*Allegro con fuoco*）**（Wikimedia Commons 100% `Public domain` 公版录音）。

#### 本地一键运行
```bash
cd pcb/03-nova-ax16-20l-pcie-accel/viz-3d
python3 -m http.server 8080
# 浏览器打开 http://127.0.0.1:8080 即可交互体验
```

- **交互快捷键**：`Space` 播放/暂停 · `1`–`6` 跳转章节 · 鼠标拖拽/滚轮自由环绕 · `D` 切换导演运镜/自由视角 · `C` 开关 3D 代码平面 · `M` 开关 3D 散热结构件 · `A` 开关德沃夏克配乐与音效 · `H` 隐藏/显示 HUD · 支持 **Explode 滑块**随时手动拉爆 20 层叠层。
- **逐帧录制接口**：URL 追加 `?record=1` 可进入无干扰录制模式，通过 `window.__novaViz.setTime(t)` 确定性驱动任意时间戳并导出 1080p60 视频。

### 致谢 · Acknowledgements
- 3D 平面逐行代码生长视觉灵感致谢 **[@andrew_dizenzo](https://x.com/andrew_dizenzo)** 与 **[@_chinaflow](https://x.com/_chinaflow)**。
- 交互式 3D 代码可视化前端由 **GPT-6.3 Astra [MAX]** 生成实现。
- 背景交响配乐源自 Wikimedia Commons 公版领域（Public Domain）录音：*Antonín Dvořák — Symphony No. 9 in E minor, Op. 95, IV. Allegro con fuoco*。

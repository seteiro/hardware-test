# 03 · NOVA-AX16 20-Layer PCIe Gen5 x16 Accelerator PCB & Multi-Agent 3D Code-to-Silicon Visualizer · 20 层 PCIe Gen5 加速卡完整源码归档与多智能体 3D 可视化

**[English](#english) · [中文](#中文)**

> 🛠️ **Reusable Skill Included**: Want to generate this exact 5-terminal Multi-Agent 3D "Code-to-Silicon" visualization and 1080p60 showcase video for your own KiCad PCB? Use [`skills/pcb-3d-code-viz/`](../../skills/pcb-3d-code-viz/)!
>
> 📦 **Standalone Original Repository & Full Release ZIP (IPC-2581C / 49× Touchstone / Combined STEP)**: [`seteiro/nova-ax16-20l-pcb`](https://github.com/seteiro/nova-ax16-20l-pcb)

<p align="center">
  <img src="./viz-3d/previews/large_4.png" alt="Chapter 1 — Orchestrator & Sub-Agent spawn on HHHL substrate" width="49%">
  <img src="./viz-3d/previews/large_24.png" alt="Chapter 3 — 20-layer exploded routing with 3-way Red-Team FAIL wave" width="49%">
</p>
<p align="center">
  <img src="./viz-3d/previews/large_34.png" alt="Chapter 4 — 2,349 VIPPO and backdrill vias with Red-Team PATCHING wave" width="49%">
  <img src="./viz-3d/previews/large_56.png" alt="Chapter 6 — Full 34-mesh CNC heatsink mechanical assembly" width="49%">
</p>

---

## English

**NOVA-AX16** is a Half-Height, Half-Length (**HHHL**) **20-layer PCIe Gen5 x16 AI/Compute Accelerator PCB** (`167.65 × 68.90 × 1.57 mm`, Panasonic Megtron 6 `Dk 3.34 / Df 0.0037`) spanning **six complete KiCad revisions (`Rev 0.1` → `Rev 0.6`)**, full Python SI/PI/DFM/mechanical simulation & fix scripts, independent 3-way Red-Team audit logs, manufacturing Gerbers/drawings, and a **100% offline Three.js + GLSL Multi-Agent 3D Visualizer**.

### Archived Raw Engineering Files (Complete Rev 0.1 → Rev 0.6)
- **KiCad 10 Sources (`hardware/`)**: All 6 revisions (`pcie_accel_20l.kicad_pcb` through `hardware/rev06/pcie_accel_20l_rev06.kicad_pcb`), 8-sheet schematics, design rules (`.kicad_dru`), and symbol/footprint libraries (`schematics/`).
- **Rev 0.6 Verified Scale**: 20 copper layers · **8,196** real routed copper segments · **293** routed nets · **2,349** vias (**1,616** VIPPO + **102** backdrills) · **524** footprints · **0 KiCad DRC / 0 ERC violations** · **0 mechanical collisions** across 1,572 checked pairs (`34` CNC mechanical meshes).
- **Simulation, Audit & Mechanical Scripts (`sim/`, `mech/`, `bom/`, `audit/`, `sw/`, `tests/`)**: Complete Python engineering toolchain (~19.6k LOC) plus all independent **Red-Team SI / PI / DFM** Wave 1–3 JSON reports (`audit/redteam_*.json`) and `audit/mechanical_clearance_rev06.json`.
- **Fabrication & Drawings (`releases/rev06/`, `docs/`)**: 27 Gerbers, Excellon drill files, `VIPPO_TABLE.csv`, `BACKDRILL_TABLE.csv`, `FAB_DRAWING_rev06.pdf`, `ASSEMBLY_DRAWING_rev06.pdf`, `BRACKET_DRAWING_rev06.pdf`, `MECH_ASSEMBLY_DRAWING_rev06.pdf`, per-part `heatsink`/`backplate`/`bracket` STEP & STL, BOM/CPL tables, and full Markdown engineering changelogs (`REV02`–`REV06`).
- **Engineering Status Note**: Preserved faithfully as `production_ready: false / FAB_HOLD` engineering review reference (concept U1/DDR5 pin maps block fabrication and power-up).

### Interactive 5-Terminal Multi-Agent 3D Visualizer (`viz-3d/`)
Built with **`GPT-6.3 Astra [MAX]`** (`xhigh` reasoning), [`viz-3d/`](./viz-3d/) is **100% offline** (zero external CDNs) and streams **810 authentic lines** of real repository Python & KiCad geometry across **5 live 3D holographic terminals**:
- **Center-Top `ORCHESTRATOR`**: Streams the main build pipeline (`nova_ax16_20l.py` → `dfm_copper_balance.py` → `si_channel_audit.py` → `apply_rev05/06_fixes.py` → `build_mechanical_assembly.py`) with 60fps continuous sub-pixel scrolling and live typing caret.
- **4 Parallel Sub-Agent Holo-Terminals with Glowing 3D Tether Lines**:
  - `REDTEAM · SI` (`si_channel_audit.py`) → tethered to PCIe Gen5 / 100G QSFP28 `In2.Cu`
  - `REDTEAM · PI` (`pi_ac_pdn.py`) → tethered to 4-phase VRM / `VCCINT In3.Cu`
  - `REDTEAM · DFM` (`dfm_copper_balance.py`) → tethered to U1 BGA VIPPO / 20L mirror plane
  - `SUBAGENT · MECH` (`build_mechanical_assembly.py`) → tethered to mounting / CNC cooler assembly
- **Authentic Red-Team Progression**: Replays the real Rev 0.4 **`▲ REV04 FAIL`** rejection wave → Rev 0.5 **`⚡ PATCHING`** wave → Rev 0.6 **`✓ CAD PASS` / `✓ 0 COLLISIONS`** convergence before dissolving into the 34-mesh CNC heatsink dock, scored with **Public Domain Dvořák Symphony No. 9 IV (*Allegro con fuoco*)**.

#### Quick Start (Local Browser)
```bash
cd pcb/03-nova-ax16-20l-pcie-accel/viz-3d
python3 -m http.server 8080
# Open http://127.0.0.1:8080
```

- **Controls**: `Space` Play/Pause · `1`–`6` Chapters · Drag/Scroll Orbit · `D` Director/Free · `C` Toggle 3D Code Swarm · `M` Toggle Mechanical Assembly · `A` Toggle Dvořák Score & SFX · `H` Hide HUD · **Explode Slider** for manual 20-layer separation.
- **Deterministic Recording API**: `?record=1` + `window.__novaViz.setTime(t)`.

### Directory Layout
```text
pcb/03-nova-ax16-20l-pcie-accel/
├── README.md                  # This document
├── hardware/                  # All 6 KiCad 10 revisions (Rev 0.1 -> Rev 0.6) + schematics & libs
├── sim/                       # Python SI, PI/PDN, DFM copper balance & Rev 0.2-0.6 fix scripts
├── mech/                      # Procedural 34-mesh CNC mechanical assembly & clearance script
├── bom/                       # JLCPCB & Global MPN BOM/CPL generators & CSV tables
├── audit/                     # Independent Red-Team SI/PI/DFM JSONs & clearance audit reports
├── docs/                      # Full Rev 0.2-0.6 changelogs, stackup, errata, pinout & renders
├── releases/rev06/            # Rev 0.6 Gerbers, drills, PDF drawings, per-part STEP/STL & PI CSVs
├── sw/ & tests/               # Bring-up selftest & audit verification suite
└── viz-3d/                    # 100% offline 5-terminal Multi-Agent Three.js + GLSL 3D visualizer
```

---

## 中文

**NOVA-AX16** 是一块半高半长（**HHHL**）**20 层 PCIe Gen5 x16 加速卡 PCB**（`167.65 × 68.90 × 1.57 mm`，Panasonic Megtron 6 `Dk 3.34 / Df 0.0037`）。本目录完整归档了从 **Rev 0.1 到 Rev 0.6 六代原始 KiCad 工程文件**、约 19,600 行真实 Python 仿真/修复/结构脚本、三路独立红队审计 JSON、Rev 0.6 全套 Gerber/工程图纸/分件 STEP，以及 **纯离线 5 屏多智能体 3D「代码生长」交互可视化（`viz-3d/`）**。

> 🛠️ **同款 3D 可视化 Skill 已开源**：想把你自己的任意 KiCad PCB 也做成「多智能体 3D 代码生长交互网页 + 1080p60 视频」，请直接使用本仓库 [`skills/pcb-3d-code-viz/`](../../skills/pcb-3d-code-viz/)。
>
> 📦 **原独立仓库与大体积发布包（含 54MB IPC-2581C / 49 组 Touchstone / 总装 STEP）**：[`seteiro/nova-ax16-20l-pcb`](https://github.com/seteiro/nova-ax16-20l-pcb)。

### 完整归档内容一览
- **六代原始 KiCad 工程（`hardware/`）**：包含 Rev 0.1（A0）至 Rev 0.6 全部 `.kicad_pcb`、8 页原理图、`.kicad_pro`、`.kicad_dru` 与封装符号库。
- **Rev 0.6 核验规模**：20 层铜箔、**8,196 段**走线、**293 条**已布线网络、**2,349 颗**过孔（含 **1,616 颗 VIPPO** 与 **102 处背钻**）、**524 个**封装、KiCad **`0 DRC / 0 ERC`**、1,572 对结构干涉审计 **`0 碰撞`**（如实保留 `production_ready=false / FAB_HOLD` 工程评审参考状态）。
- **全套仿真、红队与制造文档（`sim/`、`mech/`、`bom/`、`audit/`、`docs/`、`releases/rev06/`）**：SI/PI/DFM 全套 Python 源码、三路红队 Wave 1–3 原始 JSON 审计报告、Rev 0.6 全套 27 层 Gerber / 钻孔 / VIPPO 与背钻表 / 制板与装配 PDF 图纸 / 散热器与背板分件 STEP/STL。
- **5 屏多智能体 3D 交互可视化（`viz-3d/`）**：由 **GPT-6.3 Astra [MAX]** 构建，零外网 CDN 依赖，同步运行 **1 个主编排器（`ORCHESTRATOR`）+ 4 个红队/结构子代理（`REDTEAM · SI / PI / DFM`、`SUBAGENT · MECH`）**，通过 3D 发光引线锚定真实电路区域，忠实还原 **Rev 0.4 红队报红 `▲ FAIL` → Rev 0.5 `⚡ PATCHING` → Rev 0.6 `✓ CAD PASS`** 全流程，并同步配乐公版领域 **德沃夏克《第九交响曲“自新大陆”》第四乐章**。

#### 本地一键启动 3D 交互演示
```bash
cd pcb/03-nova-ax16-20l-pcie-accel/viz-3d
python3 -m http.server 8080
# 浏览器访问 http://127.0.0.1:8080
```

### 致谢 · Acknowledgements
- 3D 平面逐行代码生长视觉灵感致谢 **[@andrew_dizenzo](https://x.com/andrew_dizenzo)** 与 **[@_chinaflow](https://x.com/_chinaflow)**。
- 交互式 3D 代码可视化前端由 **GPT-6.3 Astra [MAX]** 构建。
- 同步交响配乐源自 Wikimedia Commons 公版领域（Public Domain）录音：*Antonín Dvořák — Symphony No. 9 in E minor, Op. 95, IV. Allegro con fuoco*。

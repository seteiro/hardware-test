# `pcb-3d-code-viz` · 3D Multi-Agent Code-to-Silicon PCB Visualizer Skill

**[English](#english) · [中文](#中文)**

<p align="center">
  <img src="../../pcb/03-nova-ax16-20l-pcie-accel/viz-3d/previews/large_24.png" alt="Multi-agent Red-Team 3D code-to-silicon visualization" width="49%">
  <img src="../../pcb/03-nova-ax16-20l-pcie-accel/viz-3d/previews/large_34.png" alt="20-layer VIPPO and backdrill patching wave" width="49%">
</p>

---

## English

An open-source agent skill and headless CLI toolchain that turns any **KiCad PCB** (2 to 32 layers), optional **3D mechanical GLB**, and **real build/audit source code** into:

1. A **100% offline interactive Three.js + GLSL web visualizer** where real copper traces, vias, components, and mechanical assemblies grow directly out of live-streaming 3D code planes.
2. A **Multi-Agent Swarm visualization** featuring **1 `ORCHESTRATOR` terminal + up to 4 parallel sub-agent holo-terminals** (e.g., `REDTEAM · SI`, `REDTEAM · PI`, `REDTEAM · DFM`, `SUBAGENT · MECH`) with glowing 3D tether lines pinned to real PCB quadrants and authentic status transitions (`AUDITING` → `FAIL` → `PATCHING` → `PASS`).
3. A **deterministic 1920×1080 @ 60fps MP4 showcase video** recorded via multi-process GPU Chromium (`Metal` / `ANGLE` / `SwiftShader`) + FFmpeg, verified by automated motion, black-frame, and privacy QA.

### Reference Showcase
See [`pcb/03-nova-ax16-20l-pcie-accel/viz-3d/`](../../pcb/03-nova-ax16-20l-pcie-accel/viz-3d/) for a complete live 20-layer reference build (**NOVA-AX16 Rev 0.6** — 8,196 traces, 2,349 vias, 524 footprints, 34 CNC mechanical meshes, 810 lines of real streaming Python & KiCad geometry).

### Quick Start
```bash
# 1. Install dependencies
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium

# 2. Extract real KiCad board geometry
python3 scripts/extract_pcb.py \
  --pcb /path/to/board.kicad_pcb \
  --out work/data/pcb_geometry.json

# 3. Extract AST-filtered real code & multi-agent streams
python3 scripts/extract_streams.py \
  --config config.example.json \
  --pcb-json work/data/pcb_geometry.json \
  --out-dir work/data

# 4. Record deterministic 1080p60 video (master + web)
python3 scripts/record_60fps.py \
  --dir work \
  --out work/showcase_1080p60.mp4 \
  --web-out work/showcase_1080p60_web.mp4 \
  --audio work/assets/bgm.mp3

# 5. Run mandatory motion, black-frame & privacy QA
python3 scripts/verify_video.py \
  --video work/showcase_1080p60_web.mp4 \
  --web-dir work
```

### Files
```text
skills/pcb-3d-code-viz/
├── SKILL.md                  # Agent skill runbook (YAML frontmatter + 5-step workflow)
├── README.md                 # Bilingual guide (this file)
├── config.example.json       # Example multi-agent timeline & source extraction config
├── requirements.txt          # Minimal Python deps (playwright, numpy)
├── template/                 # 100% standalone generic offline Three.js + GLSL 2–32L engine
│   ├── index.html / styles.css
│   ├── build_offline.py      # Packs any project into one double-click file:// offline.html
│   ├── src/                  # pcb_scene, code_planes (STANDBY->LIVE->LOCKED), director, audio, glb_loader, main
│   └── vendor/               # Bundled Three.js + OrbitControls (zero CDN)
└── scripts/
    ├── extract_pcb.py        # Universal 2-32 layer KiCad 7–10 .kicad_pcb geometry extractor
    ├── extract_streams.py    # AST-filtered Python/KiCad code & sub-agent stream builder
    ├── record_60fps.py       # Parallel Playwright + FFmpeg 1080p60 deterministic recorder
    └── verify_video.py       # Motion diff, black-frame, ffprobe & privacy QA verifier
```

---

## 中文

一个面向 AI Agent 与命令行的开源硬件可视化 Skill，可将任意 **KiCad PCB 工程（2～32 层）**、可选 **3D 结构件 GLB** 以及 **真实构建/审计源码** 转化为：

1. **纯离线 Three.js + GLSL 交互式 3D「代码生长」网页**（零 CDN 依赖，支持自由环绕、章节跳转与 20 层垂直拉爆）；
2. **多智能体协同施工全息视效**：**1 个主编排终端（`ORCHESTRATOR`）+ 最多 4 个并行子代理全息小框**（如 `REDTEAM · SI / PI / DFM`、`SUBAGENT · MECH`），通过发光 3D 引线锚定各自负责的电路区，真实呈现 `AUDITING → FAIL → PATCHING → CAD PASS` 演进；
3. **1080p @ 60fps 确定性高帧率成片录制工具链**：多进程无头 Chromium（自动优先 Metal/WebGL GPU）+ FFmpeg 管道录制，内置黑帧、静帧卡顿与隐私脱敏强制质检。

### 完整参考示例
详见本仓库的 20 层加速卡参考成品：[`pcb/03-nova-ax16-20l-pcie-accel/viz-3d/`](../../pcb/03-nova-ax16-20l-pcie-accel/viz-3d/)（真实解析 8,196 段铜走线、2,349 颗过孔、524 个封装、34 网格 CNC 散热器与 810 行实时流淌的仓库源码）。

### 使用方式
- **交给 Agent 使用**：将整个 `skills/pcb-3d-code-viz/` 文件夹放入你的 Agent Skills 目录，或直接让 Agent 读取 [SKILL.md](./SKILL.md)。
- **命令行使用**：参考上方 English Quick Start 五步命令依次完成几何解析、源码流提取、60fps 录制与成片验收。

### 致谢 · Acknowledgements
- 3D 表面逐行代码生长视觉灵感致谢 **[@andrew_dizenzo](https://x.com/andrew_dizenzo)** 与 **[@_chinaflow](https://x.com/_chinaflow)**。
- 参考 20 层 Three.js + GLSL 交互前端由 **GPT-6.3 Astra [MAX]** 生成构建。

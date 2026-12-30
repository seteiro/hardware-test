---
name: pcb-3d-code-viz
description: Turn any KiCad PCB project (2 to 32 layers), optional mechanical GLB, and real build/audit source code into an offline Three.js + GLSL 3D "Code-to-Silicon" interactive visualization with parallel multi-agent holo-terminals, glowing 3D target tethers, and deterministic 1080p @ 60fps MP4 recording.
---

# PCB 3D Code-to-Silicon Visualizer (`pcb-3d-code-viz`)

Work locally and headlessly. Keep raw session logs, API keys, and private working paths outside public repositories. All commands below assume this skill directory is current and `work/` is your project output directory. See [README.md](README.md) and [config.example.json](config.example.json) for field definitions.

## 1. Prerequisites & Inputs

Collect from your target hardware repository:
- A final `.kicad_pcb` file (KiCad 7/8/9/10 S-expression format; 2 to 32 copper layers supported).
- Optional manufacturing tables: `VIPPO_TABLE.csv`, `BACKDRILL_TABLE.csv`.
- Optional 3D mechanical assembly `.glb` (heatsink, bracket, enclosure) aligned to KiCad millimeter coordinates.
- Real source scripts (Python, C, KiCad scripts) and audit/red-team reports (JSON/Markdown) to power the live scrolling code streams.
- Optional royalty-free or Public Domain soundtrack (`.mp3`/`.wav`/`.ogg`) for the 60fps showcase video.

Install Python dependencies (`Python 3.9+`):

```bash
python3 -m pip install -r requirements.txt
python3 -m playwright install chromium
```

Ensure `ffmpeg` (with `libx264` + `aac`) and `ffprobe` are on `$PATH` (or pass `--ffmpeg /path/to/ffmpeg`).

## 2. Extract Real PCB Geometry

Extract 100% real board outline, copper stackup, traces, vias (including optional VIPPO & backdrills), and footprints into a compact web-ready JSON:

```bash
python3 scripts/extract_pcb.py \
  --pcb /path/to/board.kicad_pcb \
  --out work/data/pcb_geometry.json \
  --vippo /path/to/VIPPO_TABLE.csv \
  --backdrill /path/to/BACKDRILL_TABLE.csv
```

Verify the printed summary (board dimensions in mm, copper layer count, segment count, via count, footprint count) matches your KiCad board before proceeding.

## 3. Extract Real Code Streams & Multi-Agent Swarm State

Generate continuous 60fps scrolling code streams using AST-filtered executable code lines (never docstring prose or hardcoded local paths) interleaved with real board coordinates:

```bash
python3 scripts/extract_streams.py \
  --config work/config.json \
  --pcb-json work/data/pcb_geometry.json \
  --out-dir work/data
```

Design principles for fluid motion:
- Target **7–11 lines/sec** per terminal (~60–115 lines per chapter) so code visibly pours and types every fraction of a second.
- Use **1 center-top `ORCHESTRATOR` terminal** plus **up to 4 parallel sub-agent holo-terminals** (e.g., `REDTEAM · SI`, `REDTEAM · PI`, `REDTEAM · DFM`, `SUBAGENT · MECH`), each pinned with a glowing 3D tether line to its nearest PCB quadrant so tethers never cross.
- Reflect authentic engineering history in sub-agent status pills (`● AUDITING` → `▲ FAIL` → `⚡ PATCHING` → `✓ CAD PASS`) — never fabricate DRC pass claims or production sign-off.

## 4. Build / Customize the Offline 3D Viewer

Copy the self-contained generic [`template/`](template/) directory directly into `work/` (100% offline, zero external CDN dependencies, zero project-specific hardcoding — works for any 2-to-32-layer board out of the box):
- Bundled Three.js + `OrbitControls.js` live under `template/vendor/`.
- Single-pass chapter-synced terminals (`STANDBY → LIVE → LOCKED`) in `template/src/code_planes.js`: each sub-agent stays idle until its phase, streams once with 60fps sub-pixel scrolling and typing caret `█`, then locks cleanly on its verdict (never mindlessly looping!).
- Bold kinetic alert/verdict banners (`chapter.banner = { level: "error"|"warn"|"pass", title, subtitle, t0, t1 }`) + optional top-right cost capsule (`timeline.meta.price_label`, hidden automatically if omitted) + optional 3D broken airwires (`data/forensics.json`) and optional mechanical `.glb` (`timeline.meta.mech_glb`).
- Pack a zero-server single-file `offline.html` (works via `file://` double-click) with:

```bash
python3 work/build_offline.py --dir work --out work/offline.html
```

- Reference complex builds: 20-layer [`pcb/03-nova-ax16-20l-pcie-accel/viz-3d/`](../../pcb/03-nova-ax16-20l-pcie-accel/viz-3d/) and 4-layer forensic audit [`pcb/01-usb2hs-hub-4layer/kimi-k3.2-flash/viz-3d/`](../../pcb/01-usb2hs-hub-4layer/kimi-k3.2-flash/viz-3d/).
- Expose a deterministic recording hook on `window`:
  - `?record=1` hides interactive controls and sets `preserveDrawingBuffer: true`.
  - `window.__novaViz.setTime(seconds)` deterministically renders any timestamp `t` (no `Date.now()` drift) and `window.__novaViz.getStats()` reports live counts and `invalidMatrices === 0`.

Before recording full video, run a **1:1 visual framing check** across every chapter (`1920×1080`) and visually inspect native PNGs to confirm:
- Zero console errors, zero 404s, zero `NaN` matrices.
- Zero overlap between the 3D code terminals, top HUD telemetry, layer stackup callouts, and PCB core.

## 5. Record 1080p @ 60fps Video & Run Mandatory QA

Record the master MP4 (and an optional web-optimized CRF 20 delivery MP4) via parallel GPU-accelerated headless Chromium:

```bash
python3 scripts/record_60fps.py \
  --dir work \
  --out work/showcase_1080p60.mp4 \
  --web-out work/showcase_1080p60_web.mp4 \
  --audio work/assets/bgm.mp3 \
  --duration 56 \
  --fps 60 \
  --workers 4
```

Run mandatory pre-publication QA (verifies exact resolution/fps/audio, **0 black frames**, **0 static freeze windows**, and **0 privacy/path leaks** in web assets):

```bash
python3 scripts/verify_video.py \
  --video work/showcase_1080p60_web.mp4 \
  --web-dir work
```

Inspect at least two consecutive encoded frames (0.5 s apart) at native 1:1 resolution before publishing.

## Acknowledgements

- Visual inspiration for 3D code-on-planes growth: **[@andrew_dizenzo](https://x.com/andrew_dizenzo)** and **[@_chinaflow](https://x.com/_chinaflow)**.
- Reference 20-layer Three.js + GLSL implementation (`NOVA-AX16 Rev 0.6`): built with **GPT-6.3 Astra [MAX]** (`xhigh` reasoning).

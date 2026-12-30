# Hardware Evaluation Skills · 硬件评测 Skills

**[English](#english) · [中文](#中文)**

---

## English

Special thanks to **Michael W.** (GitHub: [@mgwalkerjr95](https://github.com/mgwalkerjr95) · X: [@Michaelskywal](https://x.com/Michaelskywal)) for creating the original multi-column coding timelapse that inspired this format, and to **岛岛** (GitHub: [@lychees](https://github.com/lychees) · X: [@MinakoOikawa](https://x.com/MinakoOikawa)) for sharing it. Seeing multiple coding runs play side by side on a shared timeline inspired us to bring the same presentation to KiCad PCB design benchmarks.

### PCB Design Timelapse & Side-by-Side Comparison

[pcb-timelapse](./pcb-timelapse/README.md) turns timestamped agent session logs, KiCad board files, and transparent top-view renders into clean 1080p @ 30 fps timelapse videos:

- **[1-Column Widescreen](./pcb-timelapse/config.1col.example.json)**: full-width board reconstruction on the left (outline, cutouts, footprints, tracks, vias, zones, crossfading to top render) with live redacted code excerpts, DRC trend, board stats, and timeline on the right.
- **[2- or 3-Column Comparison](./pcb-timelapse/config.example.json)**: side-by-side cards on a shared timeline for head-to-head model evaluation.
- **Optional Pricing & Full QA**: displays USD/CNY pills by default when supplied, or hides all prices cleanly with `"show_price": false`; includes a snapshot watcher, synthesized UI sound effects, and pre-publication privacy & encoding QA.

- **Use with an Agent**: place the [pcb-timelapse](./pcb-timelapse/) folder in your agent's skills directory or point directly to [SKILL.md](./pcb-timelapse/SKILL.md).
- **Use via CLI**: follow [pcb-timelapse/README.md](./pcb-timelapse/README.md) to prepare inputs, inspect preview frames, encode, and verify.

### 3D Multi-Agent "Code-to-Silicon" PCB Visualizer

[pcb-3d-code-viz](./pcb-3d-code-viz/README.md) turns any 2-to-32-layer KiCad PCB, optional mechanical GLB, and real build/audit source scripts into an offline Three.js + GLSL 3D interactive showcase and deterministic 1080p @ 60fps MP4 video:

- **Multi-Agent Swarm Holo-Terminals**: 1 center-top `ORCHESTRATOR` + up to 4 parallel sub-agent terminals (`REDTEAM · SI / PI / DFM`, `SUBAGENT · MECH`) with glowing 3D target tethers pinned to real PCB quadrants and authentic status transitions (`AUDITING → FAIL → PATCHING → PASS`).
- **Universal Extractor & 60fps Recorder**: includes a universal 2–32L `.kicad_pcb` geometry parser, AST-filtered code stream extractor, parallel Chromium + FFmpeg 1080p60 recorder, and mandatory motion/black-frame/privacy QA verifier.
- **Use with an Agent**: place [pcb-3d-code-viz](./pcb-3d-code-viz/) in your skills folder or point directly to [SKILL.md](./pcb-3d-code-viz/SKILL.md).

> Keep raw session logs, billing receipts, board snapshots, and private working directories local—never commit them to a public repository.

---

## 中文

感谢 **岛岛（GitHub: [@lychees](https://github.com/lychees) · X: [@MinakoOikawa](https://x.com/MinakoOikawa)）** 分享多列编程延时视频，也特别感谢原视频制作者 **Michael W.（GitHub: [@mgwalkerjr95](https://github.com/mgwalkerjr95) · X: [@Michaelskywal](https://x.com/Michaelskywal)）**。原作让人能在同一时间轴上比较几种编程过程，启发我们把这种呈现方式用到 PCB 设计评测中。

### PCB 设计延时回放与对比

[pcb-timelapse](./pcb-timelapse/README.md) 将会话日志、KiCad 板卡和透明背景渲染图合成为 1080p、30 fps 视频。[单列宽屏](./pcb-timelapse/config.1col.example.json) 在左侧放大板卡，右侧同步显示脱敏代码、DRC 趋势和板卡参数。[双列或三列](./pcb-timelapse/config.example.json) 在同一时间轴上对比各次设计。提供美元和人民币总额时默认展示费用，顶层设置 `"show_price": false` 可在所有布局中关闭费用显示。工具链还包含快照监听、交互音效和成片检查。

- **交给 Agent** 时，将整个 [pcb-timelapse](./pcb-timelapse/) 目录放入 Agent 的技能目录，或直接指定 [SKILL.md](./pcb-timelapse/SKILL.md)。
- **使用命令行** 时，按 [中文指南](./pcb-timelapse/README.md) 准备输入和配置，先检查预览图，再编码并验收。

### 3D 多智能体「代码生长」PCB 可视化

[pcb-3d-code-viz](./pcb-3d-code-viz/README.md) 可将任意 2～32 层 KiCad PCB、可选 3D 结构件 GLB 与真实构建/红队审计源码转化为纯离线 Three.js + GLSL 交互式 3D 网页与 1080p 60fps 确定性成片：

- **5 屏多智能体并行视效**：1 个 `ORCHESTRATOR` 主编排终端 + 最多 4 个并行子代理全息小窗（如 `REDTEAM · SI / PI / DFM`、`SUBAGENT · MECH`），带发光 3D 定位引线直指真实电路区，忠实演绎 `AUDITING → FAIL → PATCHING → PASS` 状态流转；
- **通用工具链与强制质检**：内置 2～32 层通用 KiCad 几何解析器、AST 源码流提取器、多进程无头 Chromium + FFmpeg 60fps 录制脚本与黑帧/静帧/隐私扫描验收器。
- **交给 Agent** 时，将 [pcb-3d-code-viz](./pcb-3d-code-viz/) 目录放入技能目录，或直接指定 [SKILL.md](./pcb-3d-code-viz/SKILL.md)。

> 原始会话、账单、板卡快照和工作目录可能包含隐私信息，请在本地保存。

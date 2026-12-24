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

> Keep raw session logs, billing receipts, board snapshots, and private working directories local—never commit them to a public repository.

---

## 中文

感谢 **岛岛（GitHub: [@lychees](https://github.com/lychees) · X: [@MinakoOikawa](https://x.com/MinakoOikawa)）** 分享多列编程延时视频，也特别感谢原视频制作者 **Michael W.（GitHub: [@mgwalkerjr95](https://github.com/mgwalkerjr95) · X: [@Michaelskywal](https://x.com/Michaelskywal)）**。原作让人能在同一时间轴上比较几种编程过程，启发我们把这种呈现方式用到 PCB 设计评测中。

### PCB 设计延时回放与对比

[pcb-timelapse](./pcb-timelapse/README.md) 将会话日志、KiCad 板卡和透明背景渲染图合成为 1080p、30 fps 视频。[单列宽屏](./pcb-timelapse/config.1col.example.json) 在左侧放大板卡，右侧同步显示脱敏代码、DRC 趋势和板卡参数。[双列或三列](./pcb-timelapse/config.example.json) 在同一时间轴上对比各次设计。提供美元和人民币总额时默认展示费用，顶层设置 `"show_price": false` 可在所有布局中关闭费用显示。工具链还包含快照监听、交互音效和成片检查。

- **交给 Agent** 时，将整个 [pcb-timelapse](./pcb-timelapse/) 目录放入 Agent 的技能目录，或直接指定 [SKILL.md](./pcb-timelapse/SKILL.md)。
- **使用命令行** 时，按 [中文指南](./pcb-timelapse/README.md) 准备输入和配置，先检查预览图，再编码并验收。

> 原始会话、账单、板卡快照和工作目录可能包含隐私信息，请在本地保存。

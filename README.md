# seteiro's hardware test

**[English](#english) · [中文](#中文)**

---

## English

An open archive of AI-designed hardware / PCB benchmark submissions and evaluation skills.

Every PCB submission in this repository is independently generated from the same prompt at maximum reasoning effort (`MAX`, without external PCB skills), complete with original KiCad project/board files and front/back 3D renders so anyone can open, inspect, and re-verify them directly in KiCad.

### Directory Structure

| Category | Project | Description |
| :--- | :--- | :--- |
| `pcb/` | [01-usb2hs-hub-4layer](./pcb/01-usb2hs-hub-4layer/) | Self-powered dual-port USB 2.0 High-Speed 4-layer hub (`HUB-2HS Rev A`, KiCad 10) |
| `pcb/` | [02-xmas-pelican-bike-light](./pcb/02-xmas-pelican-bike-light/) | 2-layer ENIG art PCB ornament with USB-C, LDR light sensor & 6-LED holiday flasher (`DRC 0/0`, KiCad 10 + 3D GLB) |
| `pcb/` | [03-nova-ax16-20l-pcie-accel](./pcb/03-nova-ax16-20l-pcie-accel/) | 20-layer HHHL PCIe Gen5 x16 accelerator PCB (complete `Rev 0.1–0.6` raw KiCad files, Python SI/PI/DFM/mech suite, Red-Team audits, Gerbers) + offline 5-terminal Multi-Agent 3D visualizer |
| `skills/` | [pcb-timelapse](./skills/pcb-timelapse/) | Agent skill & headless toolchain for 1-, 2-, and 3-column KiCad PCB design timelapse videos (editorial data-journalism style) |
| `skills/` | [pcb-3d-code-viz](./skills/pcb-3d-code-viz/) | Agent skill & CLI toolchain for 2–32 layer Three.js + GLSL 3D Multi-Agent "Code-to-Silicon" PCB visualizations & 1080p @ 60fps video capture |

> Future hardware benchmark projects (PCB, CAD, FPGA, embedded, etc.) and open evaluation skills will continue to be archived under top-level directories.

### Acknowledgements

- Huge thanks to **Michael W.** (GitHub: [@mgwalkerjr95](https://github.com/mgwalkerjr95) · X: [@Michaelskywal](https://x.com/Michaelskywal)) for creating the original multi-column coding timelapse format that inspired the `pcb-timelapse` skill.
- Thanks to **岛岛** (GitHub: [@lychees](https://github.com/lychees) · X: [@MinakoOikawa](https://x.com/MinakoOikawa)) for sharing the original video.

---

## 中文

个人 AI 硬件 / PCB 实测原始工程文件与开源评测工具归档。

本仓库收录各模型在统一题面与最高推理档位（MAX、无外部 PCB Skill）下独立生成的原始工程文件与正反面渲染图，欢迎直接下载进 KiCad 自行审阅与复验。

### 目录分类

| 分类 | 项目 | 说明 |
| :--- | :--- | :--- |
| `pcb/` | [01-usb2hs-hub-4layer](./pcb/01-usb2hs-hub-4layer/) | 四层自供电双口 USB 2.0 High-Speed 集线器（HUB-2HS Rev A，KiCad 10） |
| `pcb/` | [02-xmas-pelican-bike-light](./pcb/02-xmas-pelican-bike-light/) | 圣诞鹈鹕夜骑彩灯双层沉金艺术 PCB（USB-C + 光敏开关 + 6 LED 交替闪烁，KiCad 10 零违规 DRC + 完整制造文件与 3D GLB） |
| `pcb/` | [03-nova-ax16-20l-pcie-accel](./pcb/03-nova-ax16-20l-pcie-accel/) | 20 层 HHHL PCIe Gen5 x16 加速卡 PCB（完整 `Rev 0.1–0.6` 原始 KiCad 工程、SI/PI/DFM/结构脚本、红队审计与 Gerber）+ 5 屏多智能体纯离线 3D 代码生长可视化 |
| `skills/` | [pcb-timelapse](./skills/pcb-timelapse/) | AI 硬件/PCB 评测单列宽屏与多列全程延时视频生成 Skill（编辑部数据新闻风） |
| `skills/` | [pcb-3d-code-viz](./skills/pcb-3d-code-viz/) | 2～32 层 KiCad PCB「多智能体 3D 代码生长」交互可视化与 1080p 60fps 确定性成片录制 Skill |

> 后续新增的硬件评测工程（PCB、结构/CAD、FPGA、嵌入式等）与开源评测工具 Skill 将按顶层目录持续归档。

### 致谢

- 特别感谢 **Michael W.（GitHub: [@mgwalkerjr95](https://github.com/mgwalkerjr95) · X: [@Michaelskywal](https://x.com/Michaelskywal)）** 原创的多列编程延时呈现创意，启发了 `pcb-timelapse` Skill 的诞生。
- 感谢 **岛岛（GitHub: [@lychees](https://github.com/lychees) · X: [@MinakoOikawa](https://x.com/MinakoOikawa)）** 分享原视频。

---

## License

[MIT + NO CLAUDE License (MITNC-1.0)](./LICENSE)

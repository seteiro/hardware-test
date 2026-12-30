# 01 · 四层双口 USB 2.0 High-Speed 集线器（HUB-2HS Rev A）

- **完整题面**：[prompt.md](./prompt.md)
- **测试条件**：统一最高推理档位（MAX）、无外部 PCB Skill、独立空目录生成、本机 KiCad 10.0.6 环境
- **文件说明**：各模型目录内提供原始 `hub.kicad_pcb` 及对应渲染的 `top.png` / `bottom.png`

## 收录模型

### DeepSeek V4.1 Flash 1214 (MAX)
- 工程文件：[hub.kicad_pcb](./deepseek-v4.1-flash-1214/hub.kicad_pcb)

| 正面（Top） | 反面（Bottom） |
| :---: | :---: |
| ![Top](./deepseek-v4.1-flash-1214/top.png) | ![Bottom](./deepseek-v4.1-flash-1214/bottom.png) |

### Kimi K3.1 Pro (MAX)
- 工程文件：[hub.kicad_pcb](./kimi-k3.1-pro/hub.kicad_pcb)

| 正面（Top） | 反面（Bottom） |
| :---: | :---: |
| ![Top](./kimi-k3.1-pro/top.png) | ![Bottom](./kimi-k3.1-pro/bottom.png) |

### Kimi K3.2 Flash (MAX)
- 工程文件：[hub.kicad_pcb](./kimi-k3.2-flash/hub.kicad_pcb)
- **3D 法医交互可视化（单文件免服务器离线版）**：[`kimi-k3.2-flash/viz-3d/offline.html`](./kimi-k3.2-flash/viz-3d/offline.html)（基于本仓库 [`skills/pcb-3d-code-viz`](../../skills/pcb-3d-code-viz/) 构建，完整还原 6 条断连飞线 / `U1.15 & U1.29` 供电悬空 / P2 32.6% 平行率 / J1 镀槽过孔切入与 `$9.61 / ¥69.18` 实测账单）

| 正面（Top） | 反面（Bottom） |
| :---: | :---: |
| ![Top](./kimi-k3.2-flash/top.png) | ![Bottom](./kimi-k3.2-flash/bottom.png) |

| 3D 法医预览（第 5 章：6 条红色断连飞线 / U1 供电悬空） | 3D 终审判决（59 / 100 · `$9.61 / ¥69.18`） |
| :---: | :---: |
| ![3D Airwires](./kimi-k3.2-flash/viz-3d/previews/encoded_37.png) | ![3D Final](./kimi-k3.2-flash/viz-3d/previews/encoded_45.png) |

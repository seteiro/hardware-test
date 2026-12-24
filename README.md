# seteiro's hardware test

个人 AI 硬件 / PCB 实测原始工程文件归档。

本仓库收录各模型在统一题面与最高推理档位（MAX、无外部 PCB Skill）下独立生成的原始工程文件与正反面渲染图，欢迎直接下载进 KiCad 自行审阅与复验。

## 目录分类

| 分类 | 项目 | 说明 |
| :--- | :--- | :--- |
| `pcb/` | [01-usb2hs-hub-4layer](./pcb/01-usb2hs-hub-4layer/) | 四层自供电双口 USB 2.0 High-Speed 集线器（HUB-2HS Rev A，KiCad 10） |
| `skills/` | [pcb-timelapse](./skills/pcb-timelapse/) | AI 硬件/PCB 评测单列宽屏与多列全程延时视频生成 Skill（编辑部数据新闻风） |

> 后续新增的硬件评测工程（PCB、结构/CAD、FPGA、嵌入式等）与开源评测工具 Skill 将按顶层目录持续归档。

## 致谢

- 感谢 **Michael W.（GitHub: [@mgwalkerjr95](https://github.com/mgwalkerjr95) · X: [@Michaelskywal](https://x.com/Michaelskywal)）** 原创的多列编程延时呈现创意，启发了 `pcb-timelapse` Skill 的诞生。
- 感谢 **岛岛（[@MinakoOikawa](https://x.com/MinakoOikawa)）** 分享原视频。

## License

[MIT + NO CLAUDE License (MITNC-1.0)](./LICENSE)

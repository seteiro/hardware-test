# 硬件评测 Skills

感谢 **岛岛（[@MinakoOikawa](https://x.com/MinakoOikawa)）** 分享多列编程延时视频，也特别感谢原视频制作者 **Michael W.（GitHub: [@mgwalkerjr95](https://github.com/mgwalkerjr95) · X: [@Michaelskywal](https://x.com/Michaelskywal)）**。原作让人能在同一时间轴上比较几种编程过程，启发我们把这种呈现方式用到 PCB 设计评测中。

## PCB 设计延时回放与对比

[pcb-timelapse](./pcb-timelapse/README.md) 将会话日志、KiCad 板卡和透明背景渲染图合成为 1080p、30 fps 视频。[单列宽屏](./pcb-timelapse/config.1col.example.json) 在左侧放大板卡，右侧同步显示脱敏代码、DRC 趋势和板卡参数。[双列或三列](./pcb-timelapse/config.example.json) 在同一时间轴上对比各次设计。提供美元和人民币总额时默认展示费用，顶层设置 `"show_price": false` 可在所有布局中关闭费用显示。工具链还包含快照监听、交互音效和成片检查。

- **交给 Agent** 时，将整个 [pcb-timelapse](./pcb-timelapse/) 目录放入 Agent 的技能目录，或直接指定 [SKILL.md](./pcb-timelapse/SKILL.md)。
- **使用命令行** 时，按 [中文指南](./pcb-timelapse/README.md) 准备输入和配置，先检查预览图，再编码并验收。

原始会话、账单、板卡快照和工作目录可能包含隐私信息，请在本地保存。

# 02 · 一句话「鹈鹕夜骑」双层异形光感 PCB（Pelican Bike Light）

- **完整题面**：[prompt.md](./prompt.md)（仅一句中文，零额外电路提示）
- **测试条件**：最高推理档位（MAX）、无外部 PCB Skill、本机 KiCad 10.0.6 环境
- **复验方式**：仅复制单个 `.kicad_pcb` 到全新空目录，运行 `kicad-cli pcb drc --refill-zones --save-board --severity-all --all-track-errors --exit-code-violations`

## 收录模型

### DeepSeek V4.1 Flash 1214 (MAX)
- 工程文件：[pelican_bike_light.kicad_pcb](./deepseek-v4.1-flash-1214/pelican_bike_light.kicad_pcb)
- 独立干净目录 KiCad 10 DRC：**退出码 `0` · 0 violations · 0 unconnected · 0 warnings · 0 exclusions**
- 免编程电路：`USB-C`（双 `5.1kΩ` CC 下拉 + `0.5A` 自恢复保险丝 + `10µF`/`100nF` 去耦）+ 头顶太阳凸耳 3D 光敏电阻 `LDR` + `100kΩ` 下拉 + `AO3401` P-MOSFET 高边开关 → 见光关断、捂住太阳导通点亮前 `5 mm` 白灯（`150Ω`）与后 `5 mm` 红灯（`220Ω`）

| 正面（Top） | 反面（Bottom） |
| :---: | :---: |
| ![Top](./deepseek-v4.1-flash-1214/top.png) | ![Bottom](./deepseek-v4.1-flash-1214/bottom.png) |

| 斜视 3D（Iso） |
| :---: |
| ![Iso](./deepseek-v4.1-flash-1214/iso.png) |

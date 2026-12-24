# PCB Timelapse

**[English](#english) · [中文完整指南](#中文完整指南)**

---

## English

Special thanks to **Michael W.** (GitHub: [@mgwalkerjr95](https://github.com/mgwalkerjr95) · X: [@Michaelskywal](https://x.com/Michaelskywal)) for creating the original multi-column coding timelapse that showed different models solving the same problem on a shared timeline, and to **岛岛** (GitHub: [@lychees](https://github.com/lychees) · X: [@MinakoOikawa](https://x.com/MinakoOikawa)) for sharing it. This skill brings that visual format to **KiCad PCB design**, displaying synchronized code excerpts, reconstructed copper routing, DRC convergence, and optional spending side by side.

The toolchain runs locally and headlessly, outputting **1920 × 1080 @ 30 fps** MP4 (`H.264 High`, `yuv420p`, `+faststart`, `48 kHz` stereo AAC interface sound effects, no background music). For agent-oriented instructions, see [SKILL.md](./SKILL.md).

### Supported Layouts

The number of entries in `models` automatically selects the layout. Set top-level `"show_price": false` to hide cost badges and columns in any layout.

| Models | Layout | Example Config |
| --- | --- | --- |
| 1 | 1836 px widescreen single card: live board reconstruction (outline, cutouts, footprints, tracks, vias, copper fills -> top render) on the left; redacted code feed, DRC sparkline, and board stats on the right | [config.1col.example.json](./config.1col.example.json) |
| 2 | Two 900 px side-by-side cards on a shared timeline | [config.example.json](./config.example.json) (keep 2 entries) |
| 3 | Three 600 px side-by-side cards on a shared timeline | [config.example.json](./config.example.json) (keep 3 entries) |

### Quickstart

Requirements: Python 3.9+, `pip install -r requirements.txt`, FFmpeg/ffprobe with `libx264` & AAC, and KiCad 10 (`kicad-cli` + `KICAD_PYTHON` with `pcbnew`). Keep `work/` in a private folder outside the git repo.

```bash
python3 -m pip install -r requirements.txt
mkdir -p work/model_a
cp config.1col.example.json work/config.json   # or config.example.json for 2–3 models

# 1. Export top render, DRC report, and vector geometry from KiCad 10
kicad-cli pcb render --side top --background transparent --width 1400 --height 1400 -o work/model_a/top.png work/model_a/board.kicad_pcb
kicad-cli pcb drc --refill-zones --format json -o work/model_a/drc.json work/model_a/board.kicad_pcb
"$KICAD_PYTHON" scripts/extract_geometry.py --pcb work/model_a/board.kicad_pcb --drc work/model_a/drc.json --out work/board_0.json

# 2. Parse logs, inspect preview frames, encode, and run automated privacy/encoding QA
python3 scripts/parse_logs.py --config work/config.json --workdir work
python3 scripts/render_video.py --config work/config.json --workdir work --preview 2,9,24,52
python3 scripts/render_video.py --config work/config.json --workdir work --out work/timelapse.mp4
python3 scripts/verify_video.py --config work/config.json --workdir work --video work/timelapse.mp4
```

**How to read the output**: Timestamps, code excerpts, and DRC readings come from real agent session JSONL logs (Pi, Codex, standard `tool_use`/`tool_result`, or generic `role`/`content`). Copper tracks, vias, footprints, and zone fills are extracted from the final KiCad board and reconstructed progressively; `watch_pcb.py` is included to archive private timestamped snapshots during live runs. `verify_video.py` enforces encoding specs, audio headroom (`−25` to `0 dBFS`), and zero sensitive text matches before publication.

---

## 中文完整指南

感谢 **岛岛（GitHub: [@lychees](https://github.com/lychees) · X: [@MinakoOikawa](https://x.com/MinakoOikawa)）** 分享这段多列编程延时视频，特别感谢原制作者 **Michael W.（GitHub: [@mgwalkerjr95](https://github.com/mgwalkerjr95) · X: [@Michaelskywal](https://x.com/Michaelskywal)）** 用同步画面呈现不同模型解决同一问题的过程。这个 Skill 将这一创意带到 KiCad，让观众同时看到代码、板卡、检查结果和费用的变化。

工具链在本地无头运行。输出为 1920 × 1080、30 fps 的 MP4，包含 H.264 High 画面和 48 kHz 立体声 AAC 交互音效，无配乐。给 Agent 的英文操作说明见 [SKILL.md](./SKILL.md)。

配置中 `models` 的条目数自动决定版式。所有版式都可通过顶层 `"show_price": false` 隐藏费用。

| 模型数 | 画面 | 配置模板 |
| --- | --- | --- |
| 1 | 1836 像素宽的单卡。左侧逐步重建板框、内开孔、封装、走线、过孔与铺铜，完工时淡入顶视图。右侧显示滚动代码、检查趋势、板卡参数和状态。底部单行时间轴标出里程碑 | [单列宽屏](./config.1col.example.json) |
| 2 | 两张 900 像素宽的卡片，共用时间轴 | [对比模板](./config.example.json) 保留前两项 |
| 3 | 三张 600 像素宽的卡片，共用时间轴 | [对比模板](./config.example.json) 保留三项 |

**如何解读画面**　日志提供时间、代码片段与检查读数。程序按相邻消息推断模型和工具的活动区间，按各模型的完工时间调整播放速度。板框、封装、焊盘、走线、过孔及各层铺铜来自最终板卡，展示顺序为重建。快照监听器单独保存历史文件，当前渲染器不会自动回放这些快照。

## 准备环境

在本目录下运行以下命令。常规脚本使用 Python 3.9+，几何提取单独使用能导入 `pcbnew` 的 KiCad Python。将环境变量 `KICAD_PYTHON` 设为该解释器的可执行文件。示例命令使用 KiCad 10 和 POSIX shell。

```bash
python3 -m pip install -r requirements.txt
"$KICAD_PYTHON" -c 'import pcbnew; print(pcbnew.GetBuildVersion())'
mkdir -p work
cp config.1col.example.json work/config.json
```

还需提供支持 libx264 和 AAC 的 FFmpeg 及 ffprobe。默认从 PATH 查找，也可在配置里指定可执行文件。字体按字符回退，优先使用 Helvetica Neue、Avenir Next、Menlo 和 PingFang SC。缺少中文字形时可安装 Noto Sans CJK SC。遇到系统无法显示的字符时脚本会停止并提示字符编码。

将 `work` 放在私有工作区。下文为便于阅读使用相对路径。若从代码仓库运行，请将命令中的 `work` 换成仓库外的目录。命令行路径相对于当前目录，**配置中的文件路径相对于配置文件目录**。

## 准备每列输入

上面的命令采用单列模板，只需准备 `work/model_a`。双列和三列请改用 `cp config.example.json work/config.json`，按列数准备 `work/model_a`、`work/model_b` 和可选的 `work/model_c`。各目录内放置已保存铺铜的 `board.kicad_pcb` 与时间戳日志 `session.jsonl`。配置里的标题、费用、用时、评分、状态和审阅意见都是示例，请按实际评测替换。

可选的快照监听器能在板卡首次出现后开始记录。以下命令常驻运行，可交给后台进程管理器。按 Ctrl-C 停止。每个不同的 SHA-256 保存一份带 UTC 时间戳的原件，内容回退或重启后也会去重。

```bash
python3 scripts/watch_pcb.py --pcb work/model_a/board.kicad_pcb --out work/model_a/snapshots --interval 10
```

导出透明 PNG、DRC 报告和几何。下例生成单列的 `board_0.json`。双列或三列时，在 `for` 行的 `model_a` 后按配置顺序添加 `model_b` 或 `model_b model_c`。已有透明 PNG 时可跳过渲染命令。若不需要最终 DRC 数量，省略 DRC 命令和 `--drc` 即可。

```bash
i=0
for model in model_a; do
  dir="work/$model"
  kicad-cli pcb render --side top --background transparent --width 1400 --height 1400 -o "$dir/top.png" "$dir/board.kicad_pcb"
  kicad-cli pcb drc --refill-zones --format json -o "$dir/drc.json" "$dir/board.kicad_pcb"
  "$KICAD_PYTHON" scripts/extract_geometry.py --pcb "$dir/board.kicad_pcb" --drc "$dir/drc.json" --out "work/board_$i.json"
  i=$((i+1))
done
```

板框必须闭合。提取器输出毫米坐标、`bbox`（最小 x、最小 y、最大 x、最大 y）、铜层数量和矢量几何。它只读取已保存在板卡中的填充多边形。DRC 命令中的重铺只影响报告，不会写回板卡。`--drc` 记录最终违规和未连接项数量，回放折线只使用日志里的实测读数。单列开场和完工页优先显示报告中的最终数值。板卡参数为最终设计的统计值，走线按提取后的线段计数。

## 配置与日志

保留一至三个 `models` 条目。数组顺序决定画面从左到右的顺序。

**费用开关**　顶层 `"show_price": false` 会关闭所有价格徽章、费用列和开场费用对比，也可在单个模型中设为 `false`。默认仅在模型同时提供 `cost_usd` 和 `cost_cny` 时显示，缺一项或为 `null` 就隐藏，数值 0 会正常显示。任一模型隐藏费用时，多列开场改用活动时间轴，保留其他模型各自的价格徽章。单列模板默认关闭费用，如需开启请将顶层开关改为 `true` 并补齐两个金额。自定义页脚为原样文字，关闭费用时请一并删去费用说明。

| 字段 | 含义 |
| --- | --- |
| `title_en`、`title_zh`、`subtitle`、`board_tag`、`board_subtag` | 主标题、可选中文标题、副标题和右上角板卡标记 |
| `footer_left`、`footer_intro_right`、`footer_replay_right` | 保留左侧的走线重建声明，右侧分别说明时间和费用口径 |
| `repo_label`、`repo_url` | 可选片尾链接。留空则继续显示回放页脚 |
| `video` | `width`、`height`、`fps` 固定为 1920、1080、30。`intro_seconds` 和 `outro_seconds` 可为零，`replay_seconds` 为正数。总帧数四舍五入至最近整帧。`crf` 控制画质，`ffmpeg_bin`、`ffprobe_bin` 指定命令 |
| `logs.max_gap_seconds` | 相邻有效消息间隔大于此值时移除整段，默认 600 秒。若移除后时长为零，请检查时间戳和阈值 |
| `logs.usage_jsonl` | 可选的共享逐次账单文件，设为 `null` 时按模型活动时长平滑估算累计费用。全部隐藏费用时跳过读取 |
| `privacy.extra_deny_patterns` | 按项目填写大小写不敏感的 Python 正则表达式，覆盖内部名称、域名、账号等 |
| `privacy.allow_literals` | 仅放行整条完全相等的已审核公开字符串。带协议的公开网址需要单独列入 |

模型字段如下。

| 字段 | 含义 |
| --- | --- |
| `id`、`name`、`short_name`、`effort_badge` | 唯一公开标识、列标题、可选的多列时间轴简称、可选推理档位 |
| `accent_color`、`dark_color` | 六位十六进制强调色和深色文字色 |
| `geometry_json`、`hero_png`、`session_logs` | 几何、顶视图和一个或多个日志文件。多段按时间戳合并 |
| `cost_usd`、`cost_cny` | 可选的美元、人民币非负最终费用，按相同占比展示，不自动换汇 |
| `est_time`、`score`、`raw_score` | 可选预计时间、百分制评分、原始分。未设预计时间时开场显示压缩空闲后的日志时长 |
| `finished_ok`、`status_badge`、`summary_note` | 完工或停止图标、状态文字和可选审阅说明 |
| `sparkline_metric`、`diff_pair_nets` | 折线选择 `violations` 或 `unconnected`。高亮网络名须与 KiCad 完全一致 |
| `milestones` | 可选的阶段标题列表，例如 `[[0, "Planning"], [20, "Placement"]]`，数字是剔除长间隔后的日志秒数，须在本模型时长内 |

日志支持 Pi 消息、标准 `tool_use` / `tool_result` 工具块、Codex 的消息及函数调用记录，以及通用 `role` 和 `content` JSONL。时间戳可用 ISO 8601 或 Unix 秒、毫秒。无时区时视为 UTC。每个模型至少要有两个能形成有效区间的时间点。下面的三行演示通用格式。

```jsonl
{"timestamp":0,"role":"user","content":"Start"}
{"timestamp":10,"role":"assistant","tool_calls":[{"function":{"arguments":{"code":"import pcbnew\nboard = pcbnew.BOARD()"}}}]}
{"timestamp":15,"role":"tool","content":"Found 3 violations\nFound 1 unconnected item"}
```

逐次账单每行形如 `{"model_id":"model_a","timestamp":10,"cost_usd":0.04}`。只使用本次日志时间范围内匹配模型的正数增量，按各次金额占比缩放至配置总额。没有匹配记录时优先按模型活动时长插值，缺少模型活动时使用其他活动或总时长。`events.json` 的 `pricing` 标明 `usage` 或 `activity`。隐藏费用的模型标记为 `hidden`，不写入金额和账单明细。

## 预览、编码与验收

```bash
python3 scripts/parse_logs.py --config work/config.json --workdir work
python3 scripts/render_video.py --config work/config.json --workdir work --preview 2,9,24,52
python3 scripts/render_video.py --config work/config.json --workdir work --out work/timelapse.mp4
python3 scripts/verify_video.py --config work/config.json --workdir work --video work/timelapse.mp4
```

预览参数使用视频秒数，需随片长调整。检查开场、回放和片尾的 `preview_*.png` 后再整片编码。单列重点检查代码换行、内开孔轮廓、里程碑和价格开关。验收会额外抽取铺铜帧 `qa/copper.png` 和淡入帧 `qa/dissolve.png`。更改配置或日志后重新解析。每部视频使用独立工作目录，保留同一轮生成的 `events.json`、`screen_text.json`、几何和成片，避免混用。

也可单独查看几何、完工时点或合成立体声音效。`graphics.py`、`cards.py` 与 `wide.py` 是绘图模块，所有脚本都支持 `--help`。

```bash
python3 scripts/board.py --geometry work/board_0.json --progress 1 --out work/board.png
python3 scripts/timeline.py --config work/config.json --workdir work
python3 scripts/synth_audio.py --config work/config.json --workdir work --out work/effects.wav
```

**发布前检查**　验收脚本检查编码、帧数、时长、`moov` 在 `mdat` 之前，以及解码后的双声道与各完工提示峰值是否在 −25 到 0 dBFS 之间。它扫描事件、上屏文字、配置指定的几何和工作目录中的 `board_*.json`。只有 `qa/verification.json` 中 `ok` 为 `true` 且 `sensitive_matches` 为 0 才通过自动检查。

默认规则拦截常见本机路径、邮箱、电话、IP、UUID、凭据与部分内部标识。代码过滤器丢弃风险行并隐藏字符串，未提取到代码或 DRC 时显示等待状态。正则无法识别所有专有名称，也不会读取图片里的文字。请人工核对代码、网络名、板卡丝印、顶视图和 `qa/` 抽帧，确认可公开后再发布。

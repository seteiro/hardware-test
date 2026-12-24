---
name: pcb-timelapse
description: Create a two- or three-column KiCad PCB design timelapse from timestamped agent JSONL sessions, board files, top-view renders and supplied costs. Use for side-by-side hardware benchmark videos with code excerpts, reconstructed routing, DRC trends, spending, interface sounds and pre-publication QA.
---

# PCB timelapse

Work locally and headlessly. Use a private project directory outside the skill. The commands below assume the skill directory is current and use `work` as the project directory. Read [the input guide](README.md) and [configuration template](config.example.json) for field definitions and JSONL examples.

## Gather inputs

1. Collect two or three independent runs. Each needs a final KiCad board with a closed outline and saved zone fills, a top PNG, one or more timestamped session logs and final USD and CNY totals. Use only confirmed titles, costs, effort levels, status and review results. Remove optional estimates and scores if unavailable. Treat every value in the template as illustrative.
2. For new runs, optionally record distinct revisions with `python3 scripts/watch_pcb.py --pcb work/model_a/board.kicad_pcb --out work/model_a/snapshots --interval 10`. Stop with Ctrl-C when the run ends. Snapshots are a private archive. The renderer reconstructs routing from the final geometry.
3. Use Python 3.9+ with `python3 -m pip install -r requirements.txt`. Check that FFmpeg supports libx264 and AAC, that ffprobe is available and that installed fonts cover all captions. Set `KICAD_PYTHON` to an interpreter with the KiCad `pcbnew` bindings.

## Prepare geometry and configuration

Copy `config.example.json` to `work/config.json`. Match the order of `models` to the columns. Resolve file paths inside the JSON relative to the config file. Command arguments use the current directory. For each model, substitute its folder and zero-based geometry index in these KiCad 10 commands.

```bash
kicad-cli pcb render --side top --background transparent --width 1400 --height 1400 -o work/model_a/top.png work/model_a/board.kicad_pcb
kicad-cli pcb drc --refill-zones --format json -o work/model_a/drc.json work/model_a/board.kicad_pcb
"$KICAD_PYTHON" scripts/extract_geometry.py --pcb work/model_a/board.kicad_pcb --drc work/model_a/drc.json --out work/board_0.json
```

Skip the render command when a clean PNG exists. The DRC report and `--drc` are optional. Check the extracted layer count and millimetre bounding box. Use exact net names in `diff_pair_nets`. The optional `milestones` are pairs of compressed elapsed seconds and public captions. Supply only corroborated milestones.

Use ISO 8601 or Unix second or millisecond timestamps across all logs. The parser merges Pi, standard `tool_use`/`tool_result`, Codex and generic role/content messages by time and removes entire gaps exceeding `logs.max_gap_seconds`. It infers the interval leading to each response or tool result. Verify that the threshold does not remove legitimate long operations. With `logs.usage_jsonl`, each row supplies `model_id`, `timestamp` and incremental `cost_usd`. Matching positive charges determine the fraction of each currency total. Otherwise activity determines the estimate. Check `pricing` in the events for each run.

## Render and inspect

Add private names and domains to `privacy.extra_deny_patterns` before parsing. Each `privacy.allow_literals` entry exempts one complete, case-sensitive public string. Keep `footer_left` explicit about reconstructed routing and identify inferred timing and scaled costs. Keep raw sessions, receipts, snapshots, configuration and geometry private.

```bash
python3 scripts/parse_logs.py --config work/config.json --workdir work
python3 scripts/timeline.py --config work/config.json --workdir work
python3 scripts/render_video.py --config work/config.json --workdir work --preview 2,9,24,52
```

Choose preview seconds inside the configured intro, replay and outro. Inspect `preview_*.png` for readable labels, glyphs, board framing and price pills. Compare the extracted checks with the source summaries. Missing code or readings should stay unavailable. Re-run parsing after changing logs or configuration.

```bash
python3 scripts/render_video.py --config work/config.json --workdir work --out work/timelapse.mp4
python3 scripts/verify_video.py --config work/config.json --workdir work --video work/timelapse.mp4
```

Require a successful exit and `qa/verification.json` with `ok` true and `sensitive_matches` zero. Verify 1920 × 1080 at 30 fps, H.264 High, yuv420p, faststart, stereo AAC at 48 kHz and decoded peaks strictly between −25 and 0 dBFS. Scan results cover `events.json`, `screen_text.json`, configured geometry and all `board_*.json` in the working directory. Inspect `qa/` PNGs and source images for private silkscreen, logos and captions that text scanning cannot detect. On a failure, correct the input or filter and repeat the affected steps before delivery.

## Acknowledgements

Thanks to 岛岛 ([@MinakoOikawa](https://x.com/MinakoOikawa)) for sharing the video and to [@Michaelskywal](https://x.com/Michaelskywal) for creating the original multi-column coding timelapse that inspired this PCB comparison.

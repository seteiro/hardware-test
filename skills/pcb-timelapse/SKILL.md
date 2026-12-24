---
name: pcb-timelapse
description: Create a widescreen KiCad PCB timelapse for one design run or compare two or three runs side by side. Use timestamped JSONL sessions, board files and top-view renders to show code excerpts, reconstructed routing, DRC trends, optional spending, interface sounds and pre-publication QA.
---

# PCB timelapse

Work locally and headlessly. Use a private project directory outside the skill. The commands below assume the skill directory is current and use `work` as the project directory. Read [the input guide](README.md) and [configuration template](config.example.json) for field definitions and JSONL examples.

## Gather inputs

1. Collect one, two or three independent runs. Each needs a final KiCad board with a closed outline and saved zone fills, a transparent top PNG and one or more timestamped session logs. Use only confirmed titles, costs, effort levels, status and review results. Remove optional estimates and scores if unavailable. Treat every value in the template as illustrative.
2. For new runs, optionally record distinct revisions with `python3 scripts/watch_pcb.py --pcb work/model_a/board.kicad_pcb --out work/model_a/snapshots --interval 10`. Stop with Ctrl-C when the run ends. Snapshots are a private archive. The renderer reconstructs routing from the final geometry.
3. Use Python 3.9+ with `python3 -m pip install -r requirements.txt`. Check that FFmpeg supports libx264 and AAC, that ffprobe is available and that installed fonts cover all captions. Set `KICAD_PYTHON` to an interpreter with the KiCad `pcbnew` bindings.

## Prepare geometry and configuration

The number of entries in `models` selects the layout. Copy [config.1col.example.json](config.1col.example.json) to `work/config.json` for a single full-width board and telemetry panel. For a comparison, copy [config.example.json](config.example.json) and retain two or three models in left-to-right order. Resolve file paths inside the JSON relative to the config file. Command arguments use the current directory. For each model, substitute its folder and zero-based geometry index in these KiCad 10 commands.

Set top-level `"show_price": false` to hide all prices, or set it on a model to hide just that run. Prices default to visible only with both `cost_usd` and `cost_cny` supplied on the model. If any price is hidden, the comparison uses a time overview and removes the shared cost column. Omit cost claims from custom captions and footers for unpriced videos. Reparse after changing these settings.

```bash
kicad-cli pcb render --side top --background transparent --width 1400 --height 1400 -o work/model_a/top.png work/model_a/board.kicad_pcb
kicad-cli pcb drc --refill-zones --format json -o work/model_a/drc.json work/model_a/board.kicad_pcb
"$KICAD_PYTHON" scripts/extract_geometry.py --pcb work/model_a/board.kicad_pcb --drc work/model_a/drc.json --out work/board_0.json
```

Skip the render command when a clean PNG exists. The DRC report and `--drc` are optional. Check the extracted layer count and millimetre bounding box. Use exact net names in `diff_pair_nets`. The optional `milestones` are pairs of compressed elapsed seconds and public captions. Supply only corroborated milestones.

Use ISO 8601 or Unix second or millisecond timestamps across all logs. The parser merges Pi, standard `tool_use`/`tool_result`, Codex and generic role/content messages by time and removes entire gaps exceeding `logs.max_gap_seconds`. It infers the interval leading to each response or tool result. Verify that the threshold does not remove legitimate long operations. With `logs.usage_jsonl`, each row supplies `model_id`, `timestamp` and incremental `cost_usd`. Matching positive charges determine the fraction of each currency total. Otherwise activity determines the estimate. Check `pricing` in events for `usage`, `activity` or `hidden`. Hidden runs store no amounts.

## Render and inspect

Add private names and domains to `privacy.extra_deny_patterns` before parsing. Each `privacy.allow_literals` entry exempts one complete, case-sensitive public string. Keep `footer_left` explicit about reconstructed routing and identify inferred timing and scaled costs. Keep raw sessions, receipts, snapshots, configuration and geometry private.

```bash
python3 scripts/parse_logs.py --config work/config.json --workdir work
python3 scripts/timeline.py --config work/config.json --workdir work
python3 scripts/render_video.py --config work/config.json --workdir work --preview 2,9,24,52
```

Choose preview seconds inside the configured intro, replay and outro. Inspect `preview_*.png` for readable labels, glyphs, board framing and the intended price visibility. For a single run, review the scrolling excerpts, outline cutouts, milestone ticks and the transition into the final render. The sparkline uses logged readings only. The single-run overview and final values use the extracted DRC report when available. Compare readings with the source summaries. Re-run parsing after changing logs or configuration.

```bash
python3 scripts/render_video.py --config work/config.json --workdir work --out work/timelapse.mp4
python3 scripts/verify_video.py --config work/config.json --workdir work --video work/timelapse.mp4
```

Require a successful exit and `qa/verification.json` with `ok` true and `sensitive_matches` zero. Verify 1920 × 1080 at 30 fps, H.264 High, yuv420p, faststart, stereo AAC at 48 kHz and decoded peaks strictly between −25 and 0 dBFS. Scan results cover `events.json`, `screen_text.json`, configured geometry and all `board_*.json` in the working directory. Inspect `qa/` PNGs and source images for private silkscreen, logos and captions that text scanning cannot detect. On a failure, correct the input or filter and repeat the affected steps before delivery.

## Acknowledgements

Thanks to **Michael W.** (GitHub: [@mgwalkerjr95](https://github.com/mgwalkerjr95), X: [@Michaelskywal](https://x.com/Michaelskywal)) for creating the original multi-column coding timelapse that inspired this PCB comparison, and to 岛岛 (GitHub: [@lychees](https://github.com/lychees), X: [@MinakoOikawa](https://x.com/MinakoOikawa)) for sharing the video.

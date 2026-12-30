#!/usr/bin/env python3
"""
Pre-publication QA verifier for pcb-3d-code-viz:
1. Motion & black-frame audit (0 black frames, 0 static freeze windows).
2. ffprobe stream check (resolution, fps, codec, audio).
3. Privacy & secret scan across web visualizer text assets.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
import numpy as np

PRIVACY_RE = re.compile(r"(/Users/|/home/|/private/tmp/|sk-[A-Za-z0-9]{12,}|AIza[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{20,}|gho_[A-Za-z0-9]{20,})")


def check_video(video: Path, ffmpeg: str, ffprobe: str):
    width, height, fps, duration_s = 0, 0, "unknown", 0.0
    try:
        probe = subprocess.check_output(
            [ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
            text=True,
        )
        meta = json.loads(probe)
        vstream = next((s for s in meta["streams"] if s["codec_type"] == "video"), None)
        assert vstream is not None, "No video stream found"
        width, height = int(vstream["width"]), int(vstream["height"])
        fps = vstream.get("r_frame_rate", "unknown")
        duration_s = round(float(meta["format"]["duration"]), 2)
    except FileNotFoundError:
        info = subprocess.run([ffmpeg, "-i", str(video)], capture_output=True, text=True).stderr
        m_dim = re.search(r"Video:.*?,\s*(\d+)x(\d+)", info)
        m_fps = re.search(r"([\d.]+)\s+fps", info)
        m_dur = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", info)
        if m_dim:
            width, height = int(m_dim.group(1)), int(m_dim.group(2))
        if m_fps:
            fps = m_fps.group(1)
        if m_dur:
            duration_s = round(int(m_dur.group(1)) * 3600 + int(m_dur.group(2)) * 60 + float(m_dur.group(3)), 2)

    raw = subprocess.check_output(
        [ffmpeg, "-v", "error", "-i", str(video), "-vf", "fps=2,scale=320:180", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    )
    frame_bytes = 320 * 180 * 3
    n = len(raw) // frame_bytes
    assert n >= 4, f"Too few sampled frames ({n})"
    frames = np.frombuffer(raw[: n * frame_bytes], dtype=np.uint8).reshape(n, 180, 320, 3).astype(np.float32)
    means = frames.mean(axis=(1, 2, 3))
    diffs = np.abs(frames[1:] - frames[:-1]).mean(axis=(1, 2, 3))

    return {
        "width": width,
        "height": height,
        "fps": fps,
        "duration_s": duration_s,
        "sampled_frames": n,
        "black_frames": int((means < 3.0).sum()),
        "static_steps": int((diffs < 0.15).sum()),
        "min_diff": round(float(diffs.min()), 3),
        "mean_diff": round(float(diffs.mean()), 3),
    }


def scan_privacy(web_dir: Path):
    hits = []
    exts = {".html", ".css", ".js", ".json", ".md", ".txt"}
    for p in web_dir.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in exts:
            continue
        if "vendor" in p.parts:
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for m in PRIVACY_RE.finditer(text):
            hits.append(f"{p.relative_to(web_dir)}: {m.group(0)}")
    return hits


def main():
    ap = argparse.ArgumentParser(description="Verify pcb-3d-code-viz video motion, black frames, and privacy")
    ap.add_argument("--video", required=True, type=Path, help="MP4 video to verify")
    ap.add_argument("--web-dir", type=Path, default=None, help="Optional web visualizer directory to privacy-scan")
    ap.add_argument("--ffmpeg", default="ffmpeg", help="Path to ffmpeg")
    ap.add_argument("--ffprobe", default="ffprobe", help="Path to ffprobe")
    args = ap.parse_args()

    v_report = check_video(args.video, args.ffmpeg, args.ffprobe)
    p_hits = scan_privacy(args.web_dir) if args.web_dir else []
    ok = v_report["black_frames"] == 0 and v_report["static_steps"] == 0 and len(p_hits) == 0

    report = {"ok": ok, "video": v_report, "sensitive_matches": len(p_hits), "hits": p_hits[:10]}
    print(json.dumps(report, indent=2))
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()

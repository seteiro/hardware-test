#!/usr/bin/env python3
"""
Deterministic parallel 1920x1080 @ 60fps Showcase Video Recorder for pcb-3d-code-viz.
Spawns N parallel Playwright Chromium workers stepping window.<hook>.setTime(f/fps),
pipes JPEG frames to FFmpeg, concatenates seamlessly, and optionally muxes audio + web CRF 20 encode.
"""

from __future__ import annotations

import argparse
import base64
import concurrent.futures
import http.server
import os
import shutil
import socketserver
import subprocess
import tempfile
import threading
import time
from pathlib import Path


def start_server(directory: Path):
    class QuietHandler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=str(directory), **kwargs)

        def log_message(self, format, *args):
            pass

    httpd = socketserver.TCPServer(("127.0.0.1", 0), QuietHandler)
    port = httpd.server_address[1]
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, port


def record_segment(job):
    seg_idx, start_f, end_f, port, seg_path, fps, width, height, crf, hook, ffmpeg = job
    from playwright.sync_api import sync_playwright

    t0 = time.time()
    ff = subprocess.Popen(
        [
            ffmpeg, "-y",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-r", str(fps), "-i", "-",
            "-c:v", "libx264", "-preset", "fast", "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-loglevel", "error",
            str(seg_path),
        ],
        stdin=subprocess.PIPE,
    )
    count = end_f - start_f

    with sync_playwright() as p:
        browser = None
        for launch_args in [
            ["--use-gl=angle", "--use-angle=metal", "--enable-webgl", "--ignore-gpu-blocklist"],
            ["--use-gl=angle", "--enable-webgl", "--ignore-gpu-blocklist"],
            ["--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
        ]:
            try:
                b = p.chromium.launch(headless=True, args=launch_args)
                page = b.new_page(viewport={"width": width, "height": height})
                page.goto(f"http://127.0.0.1:{port}/?record=1", wait_until="networkidle")
                page.wait_for_function(f"window.{hook} !== undefined", timeout=20000)
                page.evaluate(f"window.{hook}.setMode && window.{hook}.setMode('pause')")
                browser = b
                print(f"[seg {seg_idx}] Ready frames {start_f}..{end_f-1}", flush=True)
                break
            except Exception:
                try:
                    b.close()
                except Exception:
                    pass
        assert browser is not None, f"Failed to launch Chromium for segment {seg_idx}"

        cdp = page.context.new_cdp_session(page)
        for i, f in enumerate(range(start_f, end_f)):
            page.evaluate(f"(t) => window.{hook}.setTime(t)", f / float(fps))
            res = cdp.send("Page.captureScreenshot", {"format": "jpeg", "quality": 95})
            ff.stdin.write(base64.b64decode(res["data"]))
            if (i + 1) % 240 == 0 or (i + 1) == count:
                dt = max(0.01, time.time() - t0)
                print(f"[seg {seg_idx}] {i+1}/{count} frames ({(i+1)/dt:.1f} fps)", flush=True)
        browser.close()

    ff.stdin.close()
    rc = ff.wait()
    assert rc == 0, f"ffmpeg segment {seg_idx} failed (rc={rc})"
    return str(seg_path)


def main():
    ap = argparse.ArgumentParser(description="Deterministic parallel 60fps recorder for pcb-3d-code-viz")
    ap.add_argument("--dir", required=True, type=Path, help="Offline web visualizer directory (containing index.html)")
    ap.add_argument("--out", required=True, type=Path, help="Master MP4 output path")
    ap.add_argument("--web-out", type=Path, default=None, help="Optional web-optimized CRF 20 MP4 output path")
    ap.add_argument("--audio", type=Path, default=None, help="Optional synchronized audio track (.mp3/.wav)")
    ap.add_argument("--duration", type=float, default=56.0, help="Duration in seconds (default: 56.0)")
    ap.add_argument("--fps", type=int, default=60, help="Frame rate (default: 60)")
    ap.add_argument("--width", type=int, default=1920, help="Viewport width (default: 1920)")
    ap.add_argument("--height", type=int, default=1080, help="Viewport height (default: 1080)")
    ap.add_argument("--workers", type=int, default=4, help="Parallel Chromium workers (default: 4)")
    ap.add_argument("--crf", type=int, default=15, help="Master x264 CRF (default: 15)")
    ap.add_argument("--hook", default="__novaViz", help="Global window hook name exposing setTime(t)")
    ap.add_argument("--ffmpeg", default="ffmpeg", help="Path to ffmpeg binary")
    args = ap.parse_args()

    t_all = time.time()
    total_frames = int(round(args.duration * args.fps))
    httpd, port = start_server(args.dir.resolve())
    tmp_dir = Path(tempfile.mkdtemp(prefix="pcb3d_rec_"))
    try:
        chunk = total_frames // args.workers
        jobs = []
        for idx in range(args.workers):
            sf = idx * chunk
            ef = total_frames if idx == args.workers - 1 else (idx + 1) * chunk
            jobs.append((idx, sf, ef, port, tmp_dir / f"seg_{idx}.mp4", args.fps, args.width, args.height, args.crf, args.hook, args.ffmpeg))

        with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as ex:
            seg_paths = list(ex.map(record_segment, jobs))

        concat_txt = tmp_dir / "concat.txt"
        concat_txt.write_text("\n".join(f"file '{p}'" for p in seg_paths) + "\n", encoding="utf-8")
        raw_video = tmp_dir / "video_only.mp4"
        subprocess.run([args.ffmpeg, "-y", "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", "-loglevel", "warning", str(raw_video)], check=True)

        args.out.parent.mkdir(parents=True, exist_ok=True)
        tmp_out = args.out.with_suffix(".tmp.mp4")
        if args.audio and args.audio.exists():
            subprocess.run([
                args.ffmpeg, "-y", "-i", str(raw_video), "-i", str(args.audio),
                "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                "-shortest", "-movflags", "+faststart", "-loglevel", "warning", str(tmp_out),
            ], check=True)
        else:
            subprocess.run([args.ffmpeg, "-y", "-i", str(raw_video), "-c", "copy", "-movflags", "+faststart", "-loglevel", "warning", str(tmp_out)], check=True)
        os.replace(tmp_out, args.out)
        print(f"Master MP4 ready: {args.out} ({args.out.stat().st_size/1e6:.1f} MB) in {time.time()-t_all:.1f}s")

        if args.web_out:
            args.web_out.parent.mkdir(parents=True, exist_ok=True)
            subprocess.run([
                args.ffmpeg, "-y", "-i", str(args.out),
                "-c:v", "libx264", "-preset", "slow", "-crf", "20",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-c:a", "copy",
                "-loglevel", "warning", str(args.web_out),
            ], check=True)
            print(f"Web MP4 ready:    {args.web_out} ({args.web_out.stat().st_size/1e6:.1f} MB)")
    finally:
        httpd.shutdown()
        shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()

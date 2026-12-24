"""Verify stream parameters, faststart, audio peaks and privacy, then extract QA PNGs."""
import json
import math
import struct
import subprocess
from pathlib import Path

from parse_logs import Privacy, arguments, read, save
from timeline import project


def atoms(movie):
    """Walk top-level MP4 boxes, including extended and final sizes."""
    size = movie.stat().st_size
    order = []
    with movie.open("rb") as stream:
        while stream.tell() < size:
            start = stream.tell()
            n, name = struct.unpack(">I4s", stream.read(8))
            if n == 1:
                n, = struct.unpack(">Q", stream.read(8))
            elif n == 0:
                n = size-start
            if not stream.tell() <= start+n <= size:
                raise ValueError("Invalid box length")
            order.append(name.decode("ascii", errors="replace"))
            stream.seek(start+n)
    return order


def privacy_scan(cfg, directory):
    scan = Privacy(cfg)
    captions, events = read(directory/"screen_text.json"), read(directory/"events.json")
    if not isinstance(captions, list) or not captions:
        raise ValueError("Missing screen text")
    counts = {"screen_text.json": scan.count(captions), "events.json": scan.count(events)}
    boards = {m["geometry_json"].resolve() for m in cfg["models"]}
    boards.update(p.resolve() for p in directory.glob("board_*.json"))
    # Do not reproduce potentially private paths in the QA report.
    for i, board in enumerate(sorted(boards)):
        counts[f"geometry_{i}"] = scan.count(read(board))
    return dict(captions_checked=len(captions), matches_by_input=counts,
                sensitive_matches=sum(counts.values()))


def streams(probe, movie):
    command = [probe, "-v", "error", "-show_entries",
               "stream=codec_type,codec_name,profile,width,height,pix_fmt,r_frame_rate,"
               "avg_frame_rate,nb_frames,duration,sample_rate,channels:format=duration,size",
               "-of", "json", str(movie)]
    data = json.loads(subprocess.check_output(command))
    return data["streams"], data["format"]


def peaks(ff, movie, clock):
    import numpy as np
    cmd = [ff, "-nostdin", "-v", "error", "-i", str(movie), "-vn", "-f", "f32le", "-"]
    samples = np.frombuffer(subprocess.check_output(cmd), dtype="<f4").reshape(-1, 2)

    def level(value):
        return round(20*math.log10(max(float(value), 1e-10)), 3)

    channels = [level(a) for a in np.max(np.abs(samples), axis=0)]
    cues = []
    for t in clock.stops:
        start = max(0, min(int(t*48000), clock.frames*1600-2160))
        cues.append(level(np.max(np.abs(samples[start:start+14400]))))
    return dict(channel_peak_dbfs=channels, cue_peak_dbfs=cues,
                cue_times_s=[round(t, 3) for t in clock.stops])


def frames(ff, movie, clock, qa):
    times = {"code": clock.video(.13*clock.real(min(clock.stops))[0]),
             "routing": clock.video(.65*clock.total),
             "final": clock.end+clock.outro*.66}
    if clock.intro:
        times["opening"] = clock.intro*.5
    if len(clock.stops) == 1:
        times["copper"] = clock.video(.95*clock.total)
        times["dissolve"] = sum(clock.dissolve())/2
    for i, end in enumerate(clock.stops):
        times[f"finish_{i}"] = end+min(.52, (clock.duration-end)*.55)
    result = {}
    for key, seconds in times.items():
        n = max(0, min(clock.frames-1, round(seconds*30)))
        filename = qa/f"{key}.png"
        cmd = [ff, "-nostdin", "-loglevel", "error", "-ss", f"{n/30:.8f}", "-i", str(movie),
               "-frames:v", "1", "-c:v", "png", "-f", "image2pipe", "-"]
        png = subprocess.check_output(cmd)
        if not png.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("Frame extraction failed")
        filename.write_bytes(png)
        result[key] = {"frame": n, "seconds": round(n/30, 4)}
    return result


def verify(args, qa, report):
    cfg, _, clock = project(args)
    report["columns"] = len(cfg["models"])
    report.update(privacy_scan(cfg, args.workdir))
    if report["sensitive_matches"]:
        report["failures"].append("privacy")
        return
    ff, probe = cfg["video"]["ffmpeg_bin"], cfg["video"]["ffprobe_bin"]
    tracks, fmt = streams(probe, args.video)
    report.update(streams=tracks, format=fmt, mp4_atoms=atoms(args.video))
    v = next(s for s in tracks if s["codec_type"] == "video")
    a = next(s for s in tracks if s["codec_type"] == "audio")
    order = report["mp4_atoms"]
    checks = {
        "stream_count": len(tracks) == 2,
        "video": (v["codec_name"], v["profile"], v["pix_fmt"], v["width"], v["height"])
                 == ("h264", "High", "yuv420p", 1920, 1080),
        "frames": int(v["nb_frames"]) == clock.frames and
                  v["r_frame_rate"] == v["avg_frame_rate"] == "30/1",
        "audio": (a["codec_name"], a["sample_rate"], a["channels"]) == ("aac", "48000", 2),
        "duration": all(abs(float(s["duration"])-clock.frames/30) < .034 for s in (v, a, fmt)),
        "faststart": "moov" in order and "mdat" in order and order.index("moov") < order.index("mdat"),
    }
    report["failures"].extend(key for key, ok in checks.items() if not ok)
    if not checks["audio"]:
        return
    report.update(peaks(ff, args.video, clock))
    if not all(-25 < db < 0 for db in report["channel_peak_dbfs"] + report["cue_peak_dbfs"]):
        report["failures"].append("audio_peak")
    report["frames"] = frames(ff, args.video, clock, qa)


def main():
    parser = arguments(__doc__)
    parser.add_argument("--video", type=Path, required=True, help="Complete encoded MP4")
    args = parser.parse_args()
    qa = args.workdir/"qa"
    qa.mkdir(parents=True, exist_ok=True)
    report = {"failures": []}
    try:
        verify(args, qa, report)
    except Exception as exc:
        report["failures"].append(type(exc).__name__)
        raise
    finally:
        report["ok"] = not report["failures"]
        save(qa/"verification.json", report)
    if not report["ok"]:
        raise SystemExit("Failed checks: " + ", ".join(report["failures"]))
    print("QA passed,", report["captions_checked"], "captions,",
          len(report["frames"]), "frames, 0 privacy matches")


if __name__ == "__main__":
    main()

"""Save one timestamped snapshot per distinct PCB revision. Stop with Ctrl-C."""
import argparse
import hashlib
import math
import time
from datetime import datetime, timezone
from pathlib import Path


def watch(pcb, out, interval):
    out.mkdir(parents=True, exist_ok=True)
    seen = {f.stem.split("_")[-1] for f in out.glob("*_*.kicad_pcb")}
    while True:
        try:
            before = pcb.stat()
            data = pcb.read_bytes()
            after = pcb.stat()
        except FileNotFoundError:  # The editor may be replacing the file.
            pass
        else:
            if (data and len(data) == before.st_size == after.st_size
                    and before.st_mtime_ns == after.st_mtime_ns):
                digest = hashlib.sha256(data).hexdigest()
                if digest not in seen:
                    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S.%fZ")
                    dest = out / f"{stamp}_{digest}.kicad_pcb"
                    tmp = dest.with_suffix(".part")
                    tmp.write_bytes(data)
                    tmp.replace(dest)
                    seen.add(digest)
                    print(stamp, digest[:12], flush=True)
        time.sleep(interval)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pcb", required=True, type=Path, help="Board to watch")
    parser.add_argument("--out", required=True, type=Path, help="Snapshot directory")
    parser.add_argument("--interval", type=float, default=10, help="Poll seconds (default 10)")
    args = parser.parse_args()
    if not math.isfinite(args.interval) or args.interval <= 0:
        parser.error("--interval must be positive")
    try:
        watch(args.pcb, args.out, args.interval)
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

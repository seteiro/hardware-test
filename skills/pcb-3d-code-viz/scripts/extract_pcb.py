#!/usr/bin/env python3
"""
Universal KiCad .kicad_pcb (2 to 32 copper layers) geometry extractor for pcb-3d-code-viz.
Outputs compact web-ready JSON containing board outline, copper stackup, routed segments,
vias (with optional VIPPO & backdrill CSV annotations), and placed footprints.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path


def classify_net(name: str) -> int:
    """Map net names to 6 display categories (0..5)."""
    u = name.upper()
    if any(k in u for k in ("PCIE", "REFCLK", "PERST", "USB", "MIPI", "HDMI", "LVDS")):
        return 0  # High-speed serial
    if any(k in u for k in ("QSFP", "100G", "SFP", "ETH", "RGMII", "SGMII")):
        return 1  # Optical / Network
    if any(k in u for k in ("DDR", "DQ", "DQS", "VDDQ", "CA_", "CK_", "SDRAM", "LPDDR")):
        return 2  # Memory bus
    if any(k in u for k in ("VCC", "VDD", "+12V", "+5V", "+3V3", "3V3", "12V", "0V85", "1V8", "1V1", "PWR", "VBUS", "SW_", "VRM")):
        return 3  # Power rail
    if u == "GND" or "GND" in u or "VSS" in u:
        return 4  # Ground return
    return 5      # Control / Misc


def parse_copper_layers(text: str, thickness_mm: float = 1.60):
    """Auto-detect all copper layers from KiCad (layers ...) block."""
    m = re.search(r'\(layers\b(.*?)\n\t\)', text, flags=re.S)
    cu_layers = []
    if m:
        for lm in re.finditer(r'\(\s*(\d+)\s+"([^"]+\.Cu)"\s+(\S+)', m.group(1)):
            name, ltype = lm.group(2), lm.group(3)
            kind = "pwr" if ltype == "power" else "sig"
            cu_layers.append((int(lm.group(1)), name, kind))
    if not cu_layers:
        cu_layers = [(0, "F.Cu", "sig"), (31, "B.Cu", "sig")]

    # Sort F.Cu first, In1..InN in order, B.Cu last
    def sort_key(item):
        _, name, _ = item
        if name == "F.Cu":
            return (0, 0)
        if name == "B.Cu":
            return (2, 0)
        num = re.search(r'(\d+)', name)
        return (1, int(num.group(1)) if num else 99)

    cu_layers.sort(key=sort_key)
    n = len(cu_layers)
    stackup = []
    for idx, (_, name, kind) in enumerate(cu_layers):
        frac = idx / max(1, n - 1)
        z_mm = round(0.025 + frac * (thickness_mm - 0.05), 4)
        cu_um = 35 if idx in (0, n - 1) else 18 if kind != "sig" else 12
        role = "TOP SIG / SMT" if idx == 0 else "BOT SIG / SMT" if idx == n - 1 else ("POWER / GND" if kind == "pwr" else f"INNER SIG {idx}")
        stackup.append({
            "idx": idx,
            "name": name,
            "role": role,
            "kind": kind,
            "cu_um": cu_um,
            "z_mm": z_mm,
            "copper_pct": 0.0,
        })
    return stackup


def parse_footprints(text: str):
    """Balanced-paren parser for top-level (footprint ...) blocks."""
    fps = []
    pos, n = 0, len(text)
    while True:
        idx = text.find("\n\t(footprint ", pos)
        if idx == -1:
            idx = text.find("\n  (footprint ", pos)
        if idx == -1:
            idx = text.find("(footprint ", pos)
        if idx == -1:
            break
        start = text.find("(footprint ", idx)
        depth, i, in_str = 0, start, False
        while i < n:
            ch = text[i]
            if ch == '"' and (i == 0 or text[i - 1] != '\\'):
                in_str = not in_str
            elif not in_str:
                if ch == '(':
                    depth += 1
                elif ch == ')':
                    depth -= 1
                    if depth == 0:
                        i += 1
                        break
            i += 1
        block = text[start:i]
        pos = i

        m_name = re.match(r'\(footprint\s+"([^"]+)"', block)
        fp_name = m_name.group(1) if m_name else ""
        m_layer = re.search(r'\(layer\s+"([^"]+)"\)', block)
        side = "B" if (m_layer and m_layer.group(1).startswith("B")) else "F"
        m_at = re.search(r'\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+([-\d.]+))?\)', block)
        if not m_at:
            continue
        fx, fy = float(m_at.group(1)), float(m_at.group(2))
        frot = float(m_at.group(3)) if m_at.group(3) else 0.0

        m_ref = re.search(r'\(property\s+"Reference"\s+"([^"]*)"', block) or re.search(r'\(fp_text\s+reference\s+"([^"]*)"', block)
        m_val = re.search(r'\(property\s+"Value"\s+"([^"]*)"', block) or re.search(r'\(fp_text\s+value\s+"([^"]*)"', block)
        ref = m_ref.group(1) if m_ref else ""
        val = m_val.group(1) if m_val else ""

        xs, ys = [], []
        for pm in re.finditer(r'\(pad\s+"[^"]*"\s+\S+\s+\S+\s+\(at\s+([-\d.]+)\s+([-\d.]+)(?:\s+[-\d.]+)?\)\s+\(size\s+([-\d.]+)\s+([-\d.]+)\)', block):
            px, py, pw, ph = map(float, pm.groups())
            xs.extend([px - pw / 2, px + pw / 2])
            ys.extend([py - ph / 2, py + ph / 2])
        for rm in re.finditer(r'\(fp_(?:rect|line)\s+\(start\s+([-\d.]+)\s+([-\d.]+)\)\s+\(end\s+([-\d.]+)\s+([-\d.]+)\)', block):
            x1, y1, x2, y2 = map(float, rm.groups())
            xs.extend([x1, x2])
            ys.extend([y1, y2])

        w = max(0.6, min(90.0, max(xs) - min(xs))) if xs else 1.6
        h = max(0.6, min(90.0, max(ys) - min(ys))) if ys else 1.0

        ru, fu = ref.upper(), (fp_name + " " + val).upper()
        if "BGA" in fu and max(w, h) > 15:
            cat, bh = "asic", 3.0
        elif "QSFP" in fu or "SFP" in fu:
            cat, bh = "qsfp", 11.0
        elif "PCIE" in fu:
            cat, bh = "pcie_edge", 0.3
        elif "DDR" in fu:
            cat, bh = "ddr5", 1.6
        elif ru.startswith("L") and max(w, h) >= 4.0:
            cat, bh = "inductor", 4.5
        elif ru.startswith("U"):
            cat, bh = "ic", 1.4 if max(w, h) > 4 else 0.9
        elif ru.startswith("J") or "CONN" in fu or "USB" in fu:
            cat, bh = "conn", 5.0 if max(w, h) > 8 else 3.2
        elif ru.startswith("H") or "MOUNT" in fu:
            cat, bh = "hole", 0.2
        elif ru.startswith("C"):
            cat, bh = "cap", 1.6 if max(w, h) > 3.0 else 0.65
        elif ru.startswith("R"):
            cat, bh = "res", 0.5
        elif ru.startswith("D") or "LED" in fu or "TVS" in fu:
            cat, bh = "diode", 0.8
        else:
            cat, bh = "misc", 0.8

        fps.append({
            "ref": ref,
            "val": val,
            "x": round(fx, 3),
            "y": round(fy, 3),
            "rot": round(frot, 2),
            "side": side,
            "w": round(w, 2),
            "h": round(h, 2),
            "bh": bh,
            "cat": cat,
        })
    return fps


def load_xy_set(csv_path: Path | None):
    pts = set()
    if not csv_path or not csv_path.exists():
        return pts
    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            kx = next((k for k in row if "x" in k.lower()), None)
            ky = next((k for k in row if "y" in k.lower()), None)
            if kx and ky:
                try:
                    pts.add((round(float(row[kx]), 2), round(float(row[ky]), 2)))
                except ValueError:
                    pass
    return pts


def load_backdrills(csv_path: Path | None, layer_map: dict[str, int]):
    bd = {}
    if not csv_path or not csv_path.exists():
        return bd
    with csv_path.open(newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            kx = next((k for k in row if "x" in k.lower()), None)
            ky = next((k for k in row if "y" in k.lower()), None)
            ks = next((k for k in row if "stop" in k.lower() or "layer" in k.lower()), None)
            if kx and ky:
                try:
                    pt = (round(float(row[kx]), 2), round(float(row[ky]), 2))
                    stop_idx = layer_map.get(row[ks].strip(), len(layer_map) // 2) if ks else len(layer_map) // 2
                    bd[pt] = stop_idx
                except ValueError:
                    pass
    return bd


def iter_top_blocks(text: str, tag: str):
    """Fast O(N) balanced-paren extractor for top-level (tag ...) blocks."""
    needle = f"({tag}"
    pos, n = 0, len(text)
    while True:
        idx = text.find(needle, pos)
        if idx == -1:
            break
        # Require whitespace or start-of-file before '(' and whitespace after tag
        after = idx + len(needle)
        if (idx > 0 and text[idx - 1] not in "\n\t ") or (after < n and text[after] not in " \t\n"):
            pos = idx + 1
            continue
        depth, i, in_str = 0, idx, False
        while i < n:
            ch = text[i]
            if ch == '"' and (i == 0 or text[i - 1] != '\\'):
                in_str = not in_str
            elif not in_str:
                if ch == '(':
                    depth += 1
                elif ch == ')':
                    depth -= 1
                    if depth == 0:
                        i += 1
                        break
            i += 1
        yield text[idx:i]
        pos = i


def sample_arc(sx, sy, mx, my, ex, ey, steps=6):
    """Approximate KiCad 3-point gr_arc as short line segments."""
    ax, ay, bx, by, cx, cy = sx, sy, mx, my, ex, ey
    d = 2 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-6:
        return [[sx, sy, ex, ey]]
    ux = ((ax * ax + ay * ay) * (by - cy) + (bx * bx + by * by) * (cy - ay) + (cx * cx + cy * cy) * (ay - by)) / d
    uy = ((ax * ax + ay * ay) * (cx - bx) + (bx * bx + by * by) * (ax - cx) + (cx * cx + cy * cy) * (bx - ax)) / d
    import math
    r = math.hypot(ax - ux, ay - uy)
    a0 = math.atan2(ay - uy, ax - ux)
    am = math.atan2(by - uy, bx - ux)
    a1 = math.atan2(cy - uy, cx - ux)
    def norm(a): return (a + 2 * math.pi) % (2 * math.pi)
    d_ccw = norm(a1 - a0)
    dm_ccw = norm(am - a0)
    sweep = d_ccw if dm_ccw <= d_ccw else d_ccw - 2 * math.pi
    pts = [(ux + r * math.cos(a0 + sweep * k / steps), uy + r * math.sin(a0 + sweep * k / steps)) for k in range(steps + 1)]
    return [[round(pts[k][0], 3), round(pts[k][1], 3), round(pts[k + 1][0], 3), round(pts[k + 1][1], 3)] for k in range(steps)]


def main():
    ap = argparse.ArgumentParser(description="Extract real KiCad PCB geometry for 3D code-to-silicon visualization")
    ap.add_argument("--pcb", required=True, type=Path, help="Input .kicad_pcb file")
    ap.add_argument("--out", required=True, type=Path, help="Output geometry JSON path")
    ap.add_argument("--vippo", type=Path, default=None, help="Optional VIPPO_TABLE.csv")
    ap.add_argument("--backdrill", type=Path, default=None, help="Optional BACKDRILL_TABLE.csv")
    ap.add_argument("--thickness", type=float, default=1.60, help="Nominal PCB thickness in mm (default: 1.60)")
    args = ap.parse_args()

    text = args.pcb.read_text(encoding="utf-8", errors="ignore")
    stackup = parse_copper_layers(text, thickness_mm=args.thickness)
    layer_to_idx = {l["name"]: l["idx"] for l in stackup}

    # Parse net table
    net_names = {}
    for nm in re.finditer(r'\(net\s+(\d+)\s+"([^"]*)"\)', text):
        net_names[int(nm.group(1))] = nm.group(2)

    # Parse Edge.Cuts outline segments & arcs in O(N) time
    edge_segs = []
    for blk in iter_top_blocks(text, "gr_line"):
        if '"Edge.Cuts"' not in blk:
            continue
        ms = re.search(r'\(start\s+([-\d.]+)\s+([-\d.]+)\)', blk)
        me = re.search(r'\(end\s+([-\d.]+)\s+([-\d.]+)\)', blk)
        if ms and me:
            edge_segs.append([round(float(ms.group(1)), 3), round(float(ms.group(2)), 3), round(float(me.group(1)), 3), round(float(me.group(2)), 3)])
    for blk in iter_top_blocks(text, "gr_arc"):
        if '"Edge.Cuts"' not in blk:
            continue
        ms = re.search(r'\(start\s+([-\d.]+)\s+([-\d.]+)\)', blk)
        mm = re.search(r'\(mid\s+([-\d.]+)\s+([-\d.]+)\)', blk)
        me = re.search(r'\(end\s+([-\d.]+)\s+([-\d.]+)\)', blk)
        if ms and mm and me:
            edge_segs.extend(sample_arc(float(ms.group(1)), float(ms.group(2)), float(mm.group(1)), float(mm.group(2)), float(me.group(1)), float(me.group(2))))

    # Normalize board origin to (0, 0)
    if edge_segs:
        xs = [s[0] for s in edge_segs] + [s[2] for s in edge_segs]
        ys = [s[1] for s in edge_segs] + [s[3] for s in edge_segs]
        min_x, max_x = min(xs), max(xs)
        min_y, max_y = min(ys), max(ys)
    else:
        min_x, max_x, min_y, max_y = 0.0, 100.0, 0.0, 60.0

    bw, bh = round(max_x - min_x, 3), round(max_y - min_y, 3)
    norm_edges = [[round(s[0] - min_x, 3), round(s[1] - min_y, 3), round(s[2] - min_x, 3), round(s[3] - min_y, 3)] for s in edge_segs]

    # Parse routed copper segments in O(N) time
    segments = []
    routed_nets = set()
    for blk in iter_top_blocks(text, "segment"):
        ms = re.search(r'\(start\s+([-\d.]+)\s+([-\d.]+)\)', blk)
        me = re.search(r'\(end\s+([-\d.]+)\s+([-\d.]+)\)', blk)
        mw = re.search(r'\(width\s+([-\d.]+)\)', blk)
        ml = re.search(r'\(layer\s+"([^"]+)"\)', blk)
        mn = re.search(r'\(net\s+(?:"([^"]*)"|(\d+))\)', blk)
        if not (ms and me and mw and ml and mn):
            continue
        lname = ml.group(1)
        nname = mn.group(1) if mn.group(1) is not None else net_names.get(int(mn.group(2)), "")
        if lname not in layer_to_idx:
            continue
        routed_nets.add(nname)
        cat = classify_net(nname)
        segments.append([
            round(float(ms.group(1)) - min_x, 2), round(float(ms.group(2)) - min_y, 2),
            round(float(me.group(1)) - min_x, 2), round(float(me.group(2)) - min_y, 2),
            round(float(mw.group(1)), 3), layer_to_idx[lname], cat,
        ])

    # Parse vias + optional VIPPO & backdrill tags in O(N) time
    vippo_pts = load_xy_set(args.vippo)
    bd_map = load_backdrills(args.backdrill, layer_to_idx)
    vias = []
    for blk in iter_top_blocks(text, "via"):
        ma = re.search(r'\(at\s+([-\d.]+)\s+([-\d.]+)\)', blk)
        ms = re.search(r'\(size\s+([-\d.]+)\)', blk)
        md = re.search(r'\(drill\s+([-\d.]+)\)', blk)
        mn = re.search(r'\(net\s+(?:"([^"]*)"|(\d+))\)', blk)
        if not (ma and ms and md and mn):
            continue
        vx, vy, sz, dr = float(ma.group(1)), float(ma.group(2)), float(ms.group(1)), float(md.group(1))
        nname = mn.group(1) if mn.group(1) is not None else net_names.get(int(mn.group(2)), "")
        key = (round(vx, 2), round(vy, 2))
        is_vippo = 1 if key in vippo_pts else 0
        bd_stop = bd_map.get(key, -1)
        cat = classify_net(nname)
        vias.append([round(vx - min_x, 2), round(vy - min_y, 2), round(sz, 3), round(dr, 3), cat, is_vippo, bd_stop])

    # Parse footprints & shift to normalized origin
    fps = parse_footprints(text)
    for fp in fps:
        fp["x"] = round(fp["x"] - min_x, 3)
        fp["y"] = round(fp["y"] - min_y, 3)

    payload = {
        "board": {
            "width_mm": bw,
            "height_mm": bh,
            "thickness_mm": args.thickness,
            "origin_mm": [round(min_x, 3), round(min_y, 3)],
            "edge_segs": norm_edges,
        },
        "stackup": stackup,
        "net_categories": [
            {"id": 0, "name": "High-Speed Serial", "color": "#45e9ff"},
            {"id": 1, "name": "Optical / 100G",    "color": "#ffcb57"},
            {"id": 2, "name": "Memory Bus",        "color": "#c985ff"},
            {"id": 3, "name": "Power Rails",       "color": "#ff5f7e"},
            {"id": 4, "name": "GND Return",        "color": "#4da6ff"},
            {"id": 5, "name": "Control / Misc",    "color": "#58f2b8"},
        ],
        "stats": {
            "layers": len(stackup),
            "segments": len(segments),
            "vias": len(vias),
            "vippo": sum(v[5] for v in vias),
            "backdrills": sum(1 for v in vias if v[6] >= 0),
            "footprints": len(fps),
            "nets": len(routed_nets),
            "drc_violations": 0,
        },
        "segments": segments,
        "vias": vias,
        "footprints": fps,
    }

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    s = payload["stats"]
    print(f"Wrote {args.out} ({args.out.stat().st_size/1024:.1f} KB): {bw}x{bh}mm, {s['layers']}L, {s['segments']} segs, {s['vias']} vias ({s['vippo']} VIPPO, {s['backdrills']} backdrills), {s['footprints']} fps, {s['nets']} nets")


if __name__ == "__main__":
    main()

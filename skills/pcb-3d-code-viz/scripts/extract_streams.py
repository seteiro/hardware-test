#!/usr/bin/env python3
"""
AST-filtered real code stream & multi-agent Red-Team stream extractor for pcb-3d-code-viz.
Extracts genuine executable Python lines (skipping docstrings, imports, local paths, and tokens)
interleaved with real coordinates from pcb_geometry.json.
"""

from __future__ import annotations

import argparse
import ast
import json
from pathlib import Path

BAD_STARTS = ("f'", 'f"', "'", '"', ")", "]", "}", ",", "+", "-", "*", "/", ".")
DENY_SUBSTRINGS = ("/Users/", "/home/", "/tmp/", "http://", "https://", "sk-", "AIza", "ghp_", "gho_", "TODO")


def extract_python_lines(path: Path, keywords: list[str], limit: int = 50, max_len: int = 72) -> list[str]:
    if not path.exists():
        return []
    src = path.read_text(encoding="utf-8", errors="ignore")
    raw_lines = src.splitlines()
    doc_lines: set[int] = set()
    try:
        tree = ast.parse(src)
        for node in ast.walk(tree):
            if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
                if (
                    node.body
                    and isinstance(node.body[0], ast.Expr)
                    and isinstance(node.body[0].value, ast.Constant)
                    and isinstance(node.body[0].value.value, str)
                ):
                    n = node.body[0]
                    doc_lines.update(range(n.lineno, (n.end_lineno or n.lineno) + 1))
    except SyntaxError:
        pass

    out, seen = [], set()
    for lineno, raw in enumerate(raw_lines, 1):
        if lineno in doc_lines:
            continue
        s = raw.strip()
        if not s or s.startswith(('"""', "'''", "import ", "from ", "#!")) or s.startswith(BAD_STARTS):
            continue
        if len(s) < 14 or len(s) > max_len:
            continue
        if any(b in s for b in DENY_SUBSTRINGS):
            continue
        if not (s.startswith("#") or any(tok in s for tok in ("=", "(", "def ", "return ", "assert ", "for ", "if "))):
            continue
        if keywords and not any(k.lower() in s.lower() for k in keywords):
            continue
        if s not in seen:
            seen.add(s)
            out.append(s)
        if len(out) >= limit:
            break
    return out


def geometry_lines(feed: str, pcb: dict, count: int) -> list[str]:
    layers = [l["name"] for l in pcb["stackup"]]
    cats = [c["name"].upper().replace(" ", "_") for c in pcb.get("net_categories", [])]
    if feed == "edge_cuts":
        return [
            f"board.edge_cut(p0=({s[0]:.2f}, {s[1]:.2f}), p1=({s[2]:.2f}, {s[3]:.2f}), layer='Edge.Cuts')"
            for s in pcb["board"]["edge_segs"][:count]
        ]
    if feed == "stackup":
        return [
            f"stack.layer(L{l['idx']+1:02d}='{l['name']}', kind='{l['kind'].upper()}', cu={l['cu_um']}um, z={l['z_mm']:.3f}mm)"
            for l in pcb["stackup"][:count]
        ]
    if feed == "segments":
        segs = pcb["segments"]
        step = max(1, len(segs) // max(1, count))
        out = []
        for i in range(0, len(segs), step):
            x1, y1, x2, y2, w, li, ci = segs[i]
            lname = layers[li] if li < len(layers) else f"In{li}.Cu"
            cname = cats[ci] if ci < len(cats) else "SIG"
            out.append(f"route_seg(id={i:04d}, net='{cname}', l='{lname}', ({x1:.1f},{y1:.1f})->({x2:.1f},{y2:.1f}), w={w:.3f})")
            if len(out) >= count:
                break
        return out
    if feed == "vias":
        vias = pcb["vias"]
        step = max(1, len(vias) // max(1, count))
        out = []
        for i in range(0, len(vias), step):
            x, y, sz, dr, _, vp, bd = vias[i]
            if bd >= 0:
                stop_l = layers[bd] if bd < len(layers) else "In13.Cu"
                out.append(f"via.backdrill(at=({x:.2f}, {y:.2f}), stop='{stop_l}', pad={sz:.2f}, drill={dr:.2f})")
            elif vp:
                out.append(f"via.vippo(at=({x:.2f}, {y:.2f}), pad={sz:.2f}, drill={dr:.2f}, cap='IPC-4761-VII')")
            else:
                out.append(f"via.through(at=({x:.2f}, {y:.2f}), pad={sz:.2f}, drill={dr:.2f})")
            if len(out) >= count:
                break
        return out
    if feed == "footprints":
        fps = pcb["footprints"]
        step = max(1, len(fps) // max(1, count))
        out = []
        for i in range(0, len(fps), step):
            fp = fps[i]
            side = "F.Cu" if fp["side"] == "F" else "B.Cu"
            out.append(f"smt.place('{fp['ref']}', '{str(fp.get('val', fp['cat']))[:18]}', at=({fp['x']:.2f}, {fp['y']:.2f}), side='{side}')")
            if len(out) >= count:
                break
        return out
    return []


def main():
    ap = argparse.ArgumentParser(description="Extract AST-filtered code & multi-agent streams for pcb-3d-code-viz")
    ap.add_argument("--config", required=True, type=Path, help="Config JSON (see config.example.json)")
    ap.add_argument("--pcb-json", required=True, type=Path, help="Extracted pcb_geometry.json")
    ap.add_argument("--out-dir", required=True, type=Path, help="Output data directory")
    args = ap.parse_args()

    cfg = json.loads(args.config.read_text(encoding="utf-8"))
    pcb = json.loads(args.pcb_json.read_text(encoding="utf-8"))
    repo_root = (args.config.parent / cfg.get("repo_root", ".")).resolve()

    chapters_out = []
    for ch in cfg["chapters"]:
        target = int(ch.get("target_lines", 75))
        geo = geometry_lines(ch.get("geometry_feed", "none"), pcb, target // 2)
        src_lines = []
        for rel in ch.get("extract_from", []):
            src_lines.extend(extract_python_lines(repo_root / rel, ch.get("keywords", []), limit=target))
        merged = [f"# {ch['source_file']} — {ch['title']}"]
        for i in range(max(len(geo), len(src_lines))):
            if i < len(geo):
                merged.append(geo[i])
            if i < len(src_lines):
                merged.append(src_lines[i])
            if len(merged) >= target:
                break
        chapters_out.append({
            "id": ch["id"],
            "t0": ch["t0"],
            "t1": ch["t1"],
            "title": ch["title"],
            "subtitle": ch["subtitle"],
            "rev": ch["rev"],
            "source_file": ch["source_file"],
            "code_lines": merged,
        })

    subagents_out = []
    for ag in cfg.get("subagents", []):
        lines = [f"# {ag['badge']} :: {ag['file']}"]
        for rel in ag.get("extract_from", []):
            lines.extend(extract_python_lines(repo_root / rel, ag.get("keywords", []), limit=65, max_len=58))
        subagents_out.append({
            "id": ag["id"],
            "badge": ag["badge"],
            "file": ag["file"],
            "accent": ag["accent"],
            "spawn_t": ag["spawn_t"],
            "fail_window": ag.get("fail_window", [-1, -1]),
            "patch_window": ag.get("patch_window", [-1, -1]),
            "pass_t": ag.get("pass_t", 45.0),
            "anchor_mm": ag["anchor_mm"],
            "layer_idx": ag.get("layer_idx", 0),
            "lines": lines,
        })

    args.out_dir.mkdir(parents=True, exist_ok=True)
    tl_path = args.out_dir / "build_timeline.json"
    sa_path = args.out_dir / "subagents_stream.json"
    tl_path.write_text(json.dumps({"duration_s": cfg["duration_s"], "chapters": chapters_out}, indent=2, ensure_ascii=False), encoding="utf-8")
    sa_path.write_text(json.dumps({"subagents": subagents_out}, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Wrote {tl_path} ({sum(len(c['code_lines']) for c in chapters_out)} orchestrator lines) and {sa_path} ({len(subagents_out)} subagents)")


if __name__ == "__main__":
    main()

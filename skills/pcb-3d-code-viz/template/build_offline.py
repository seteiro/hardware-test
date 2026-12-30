#!/usr/bin/env python3
"""
Generic single-file offline HTML packer for pcb-3d-code-viz.
Bundles index.html, styles.css, vendor/, src/, data/*.json, and optional
assets/*.mp3|*.wav|*.ogg|*.glb into one standalone file:// offline.html.
"""

from __future__ import annotations

import argparse
import base64
import json
from pathlib import Path

MIME_BY_EXT = {
    ".mp3": "audio/mpeg",
    ".wav": "audio/wav",
    ".ogg": "audio/ogg",
    ".m4a": "audio/mp4",
    ".glb": "model/gltf-binary",
}


def inline_data_uri(mime: str, content: bytes) -> str:
    return f"data:{mime};base64," + base64.b64encode(content).decode("ascii")


def pack(root: Path, out_path: Path) -> None:
    def read_text(rel: str) -> str:
        return (root / rel).read_text(encoding="utf-8")

    doc = read_text("index.html")
    doc = doc.replace(
        '<link rel="stylesheet" href="./styles.css">',
        "<style>\n" + read_text("styles.css") + "\n</style>",
    )

    # Collect all JSON files under data/
    data_payload: dict[str, object] = {}
    data_dir = root / "data"
    if data_dir.is_dir():
        for p in sorted(data_dir.glob("*.json")):
            data_payload["./data/" + p.name] = json.loads(p.read_text(encoding="utf-8"))

    # Collect optional binary assets (audio / mechanical GLB) under assets/
    assets_payload: dict[str, str] = {}
    assets_dir = root / "assets"
    if assets_dir.is_dir():
        for p in sorted(assets_dir.iterdir()):
            if not p.is_file():
                continue
            mime = MIME_BY_EXT.get(p.suffix.lower())
            if mime:
                assets_payload["./assets/" + p.name] = inline_data_uri(mime, p.read_bytes())

    src_modules = ["audio", "director", "glb_loader", "pcb_scene", "code_planes", "main"]
    resources = {
        "three": "vendor/three.module.min.js",
        "orbit": "vendor/OrbitControls.js",
    }
    for mod in src_modules:
        if (root / "src" / f"{mod}.js").exists():
            resources[mod] = f"src/{mod}.js"

    modules: dict[str, str] = {}
    for key, rel in resources.items():
        source = read_text(rel)
        if key == "director":
            source = source.replace("'../vendor/OrbitControls.js'", "'orbit'")
            source = source.replace('"../vendor/OrbitControls.js"', '"orbit"')
        elif key == "main":
            for dep in src_modules:
                if dep != "main":
                    source = source.replace(f"'./{dep}.js'", f"'{dep}'")
                    source = source.replace(f'"./{dep}.js"', f'"{dep}"')
        modules[key] = inline_data_uri("text/javascript", source.encode("utf-8"))

    # Inject bundled JSON + binary asset tables before module boot (safe for file://)
    bundle_script = (
        "<script>\n"
        f"window.__PCB3D_OFFLINE_DATA__={json.dumps(data_payload, separators=(',', ':'))};\n"
        f"window.__PCB3D_OFFLINE_ASSETS__={json.dumps(assets_payload, separators=(',', ':'))};\n"
        "</script>"
    )

    doc = doc.replace(
        '{"imports":{"three":"./vendor/three.module.min.js"}}',
        json.dumps({"imports": modules}, separators=(",", ":")),
    )
    doc = doc.replace(
        '<script type="module" src="./src/main.js"></script>',
        bundle_script + '\n  <script type="module">import "main";</script>',
    )

    out_path.write_text(doc, encoding="utf-8")
    print(
        f"Packed {out_path} ({out_path.stat().st_size / 1024:.1f} KB) — "
        f"{len(data_payload)} JSON, {len(assets_payload)} binary assets, {len(modules)} JS modules"
    )


def main() -> None:
    ap = argparse.ArgumentParser(description="Pack a pcb-3d-code-viz project folder into one standalone offline.html")
    ap.add_argument("--dir", type=Path, default=Path(__file__).resolve().parent, help="Project directory (default: script dir)")
    ap.add_argument("--out", type=Path, default=None, help="Output HTML path (default: <dir>/offline.html)")
    args = ap.parse_args()
    root = args.dir.resolve()
    out_path = (args.out or (root / "offline.html")).resolve()
    pack(root, out_path)


if __name__ == "__main__":
    main()

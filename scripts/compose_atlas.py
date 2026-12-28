#!/usr/bin/env python3
"""Compose decoded frames into the 8x9 atlas (1536x1872, RGBA PNG).

Cell (row, col) -> pixel box (col*192, row*208, +192, +208).
Cells beyond a row's frame count stay fully transparent (0,0,0,0).

Usage:
  python compose_atlas.py --run-dir DIR [--allow-partial]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petlib as P  # noqa: E402


def compose(run_dir: Path, allow_partial: bool = False) -> dict:
    atlas = Image.new("RGBA", (P.ATLAS_W, P.ATLAS_H), (0, 0, 0, 0))
    placed = {}
    missing = []
    for row in P.ROWS_SPEC:
        frame_dir = run_dir / "decoded" / "frames" / row["name"]
        files = sorted(frame_dir.glob("*.png")) if frame_dir.exists() else []
        if not files:
            missing.append(row["name"])
            if not allow_partial:
                continue
            continue
        placed[row["name"]] = 0
        for col, path in enumerate(files[:row["frames"]]):
            with Image.open(path) as im:
                cell = im.convert("RGBA")
            if cell.size != (P.CELL_W, P.CELL_H):
                cell = P.resize_rgba(cell, (P.CELL_W, P.CELL_H))
            x, y = col * P.CELL_W, row["index"] * P.CELL_H
            atlas.paste(cell, (x, y))
            placed[row["name"]] += 1
    if missing and not allow_partial:
        return {"ok": False, "error": "missing frames for rows", "missing_rows": missing}

    out_path = run_dir / "atlas.png"
    atlas.save(out_path, format="PNG")
    meta = {
        "atlas": str(out_path),
        "size": [P.ATLAS_W, P.ATLAS_H],
        "cell": [P.CELL_W, P.CELL_H],
        "cols": P.COLS,
        "rows": P.ROWS,
        "placed_frames": placed,
        "missing_rows": missing,
        "composed_at": P.now_iso(),
    }
    P.write_json(run_dir / "atlas_meta.json", meta)
    return {"ok": True, **meta}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Compose the sprite atlas")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--allow-partial", action="store_true",
                    help="compose with the rows that have frames (for previews only)")
    args = ap.parse_args(argv)
    run_dir = Path(args.run_dir).expanduser().resolve()
    result = compose(run_dir, allow_partial=args.allow_partial)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())

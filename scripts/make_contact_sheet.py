#!/usr/bin/env python3
"""Render a QA contact sheet: atlas rows on a checkerboard with labels.

Usage:
  python make_contact_sheet.py --run-dir DIR [--out contact_sheet.png] [--scale 1.0]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petlib as P  # noqa: E402

LABEL_W = 196
HEADER_H = 44
GAP = 8


def build(run_dir: Path, out_path: Path, scale: float = 1.0) -> dict:
    atlas_path = run_dir / "atlas.png"
    if not atlas_path.exists():
        return {"ok": False, "error": f"missing atlas: {atlas_path}"}
    with Image.open(atlas_path) as im:
        atlas = im.convert("RGBA")

    cw = int(round(P.CELL_W * scale))
    ch = int(round(P.CELL_H * scale))
    width = LABEL_W + cw * P.COLS + GAP * 2
    height = HEADER_H + (ch + GAP) * P.ROWS + GAP
    sheet = P.checkerboard((width, height), cell=12).convert("RGBA")
    draw = ImageDraw.Draw(sheet)
    f_title = P.get_font(20)
    f_label = P.get_font(15)
    f_small = P.get_font(12)

    req = P.read_json(run_dir / "pet_request.json", {}) or {}
    title = f"hatch-pet QA: {req.get('name', run_dir.name)}   atlas {P.ATLAS_W}x{P.ATLAS_H}   cell {P.CELL_W}x{P.CELL_H}"
    draw.rectangle([0, 0, width, HEADER_H - 1], fill=(24, 24, 28, 255))
    draw.text((12, 12), title, fill=(240, 240, 240, 255), font=f_title)

    row_meta = P.read_json(run_dir / "qa_report.json", {}) or {}
    status_by_row = {r["row"]: r["status"] for r in row_meta.get("rows", [])}

    for row in P.ROWS_SPEC:
        y = HEADER_H + row["index"] * (ch + GAP)
        x_cells = LABEL_W
        draw.text((10, y + 14), f"r{row['index']} {row['name']}", fill=(10, 10, 10, 255), font=f_label)
        draw.text((10, y + 38), f"{row['frames']} frames", fill=(70, 70, 70, 255), font=f_small)
        status = status_by_row.get(row["name"])
        if status:
            color = {"ok": (0, 120, 0), "warning": (170, 120, 0), "failed": (180, 0, 0)}.get(status, (90, 90, 90))
            draw.text((10, y + 58), status.upper(), fill=color + (255,), font=f_label)

        strip = atlas.crop((0, row["index"] * P.CELL_H, P.ATLAS_W, (row["index"] + 1) * P.CELL_H))
        if scale != 1.0:
            strip = P.resize_rgba(strip, (cw * P.COLS, ch))
        sheet.alpha_composite(strip, (x_cells, y))

        for col in range(P.COLS):
            cx = x_cells + col * cw
            used = col < row["frames"]
            outline = (40, 40, 40, 120) if used else (150, 150, 150, 140)
            draw.rectangle([cx, y, cx + cw - 1, y + ch - 1], outline=outline, width=1)
            if not used:
                draw.text((cx + 6, y + 6), "unused", fill=(120, 120, 120, 255), font=f_small)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    sheet.convert("RGB").save(out_path)
    return {"ok": True, "contact_sheet": str(out_path), "size": [width, height]}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build QA contact sheet")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--out", default=None)
    ap.add_argument("--scale", type=float, default=1.0)
    args = ap.parse_args(argv)
    run_dir = Path(args.run_dir).expanduser().resolve()
    out = Path(args.out).expanduser().resolve() if args.out else run_dir / "contact_sheet.png"
    result = build(run_dir, out, scale=args.scale)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())

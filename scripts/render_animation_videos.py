#!/usr/bin/env python3
"""Render one looping preview per animation row (animated WebP + GIF).

WebP keeps alpha; GIF is flattened onto a checkerboard for quick viewing.
Previews are for human QA only - they are not part of the shipped pet package.

Usage:
  python render_animation_videos.py --run-dir DIR [--fps 8] [--rows idle,waving]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petlib as P  # noqa: E402

ONE_SHOT_ROWS = {"waving", "jumping", "failed"}


def load_row(run_dir: Path, row: dict):
    frame_dir = run_dir / "decoded" / "frames" / row["name"]
    files = sorted(frame_dir.glob("*.png")) if frame_dir.exists() else []
    if len(files) < 2:
        return []
    out = []
    for path in files[:row["frames"]]:
        with Image.open(path) as im:
            out.append(im.convert("RGBA").copy())
    return out


def render_row(run_dir: Path, row: dict, fps: float, out_dir: Path) -> dict:
    frames = load_row(run_dir, row)
    if not frames:
        return {"row": row["name"], "status": "missing"}
    duration = max(20, int(round(1000 / fps)))

    webp_path = out_dir / f"{row['name']}.webp"
    frames[0].save(webp_path, format="WEBP", save_all=True, append_images=frames[1:],
                   duration=duration, loop=0, lossless=True, quality=90, method=4)

    gif_path = out_dir / f"{row['name']}.gif"
    flat = [P.flatten_on_checker(f) for f in frames]
    flat[0].save(gif_path, format="GIF", save_all=True, append_images=flat[1:],
                 duration=duration, loop=0, disposal=2, optimize=False)

    result = {
        "row": row["name"],
        "status": "ok",
        "frames": len(frames),
        "fps": fps,
        "frame_ms": duration,
        "one_shot": row["name"] in ONE_SHOT_ROWS,
        "webp": str(webp_path.relative_to(run_dir)),
        "gif": str(gif_path.relative_to(run_dir)),
    }
    if row["name"] in ONE_SHOT_ROWS:
        result["note"] = "one-shot action: preview loops for inspection only"
    return result


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Render per-row animation previews")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--fps", type=float, default=8.0)
    ap.add_argument("--rows", default="all", help="comma separated row names or 'all'")
    args = ap.parse_args(argv)

    run_dir = Path(args.run_dir).expanduser().resolve()
    out_dir = run_dir / "videos"
    out_dir.mkdir(parents=True, exist_ok=True)

    if args.rows.strip() == "all":
        rows = P.ROWS_SPEC
    else:
        names = [n.strip() for n in args.rows.split(",") if n.strip()]
        unknown = [n for n in names if n not in P.ROW_BY_NAME]
        if unknown:
            print(json.dumps({"ok": False, "error": f"unknown rows: {unknown}"}, ensure_ascii=False))
            return 1
        rows = [P.ROW_BY_NAME[n] for n in names]

    results = [render_row(run_dir, row, args.fps, out_dir) for row in rows]
    missing = [r["row"] for r in results if r["status"] == "missing"]
    manifest = {"run_dir": str(run_dir), "fps": args.fps, "results": results,
                "missing_rows": missing, "generated_at": P.now_iso()}
    P.write_json(out_dir / "manifest.json", manifest)
    print(json.dumps({"ok": not missing, "videos_dir": str(out_dir),
                      "rendered": [r["row"] for r in results if r["status"] == "ok"],
                      "missing_rows": missing}, ensure_ascii=False, indent=2))
    return 0 if not missing else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Fallback: import individually generated single-frame images as one row.

Use when the image tool cannot produce a wide strip. Generate one image per
frame in 192:208 proportion, save them in a folder named so that sorted order
equals animation order (00.png, 01.png, ...), then:

  python import_single_frames.py --run-dir DIR --row idle --frames-dir /path/to/frames

The row is normalised with the same shared scale + shared offset logic as
strip extraction, so relative motion between frames is preserved.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petlib as P  # noqa: E402


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Import single frames as a row")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--row", required=True, help="row name, e.g. idle")
    ap.add_argument("--frames-dir", required=True)
    ap.add_argument("--chroma-key", default=None)
    ap.add_argument("--pattern", default="*.png")
    args = ap.parse_args(argv)

    run_dir = Path(args.run_dir).expanduser().resolve()
    manifest_path = run_dir / "imagegen-jobs.json"
    manifest = P.read_json(manifest_path)
    if not manifest:
        print(json.dumps({"ok": False, "error": f"no manifest at {run_dir}"}, ensure_ascii=False))
        return 1
    row = P.ROW_BY_NAME.get(args.row)
    if row is None:
        print(json.dumps({"ok": False, "error": f"unknown row: {args.row}",
                          "rows": list(P.ROW_BY_NAME)}, ensure_ascii=False))
        return 1

    frames_dir = Path(args.frames_dir).expanduser().resolve()
    files = sorted(frames_dir.glob(args.pattern))
    if len(files) != row["frames"]:
        print(json.dumps({
            "ok": False,
            "error": f"expected {row['frames']} images for {row['name']}, found {len(files)} in {frames_dir}",
            "files": [f.name for f in files],
        }, ensure_ascii=False, indent=2))
        return 1

    chroma_hex = args.chroma_key or manifest.get("chroma_key", P.CHROMA_DEFAULT)
    keyed = []
    bg_stats = []
    for f in files:
        with Image.open(f) as im:
            im.load()
            keyed_im, stats = P.key_out_background(im.copy(), chroma_hex)
        keyed.append(keyed_im)
        bg_stats.append(stats)

    try:
        frames, meta = P.frames_to_row(keyed)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1

    out_dir = run_dir / "decoded" / "frames" / row["name"]
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for i, frame in enumerate(frames):
        frame.save(out_dir / f"{i:02d}.png")

    dir_hash = hashlib.sha256("".join(P.sha256_file(f) for f in files).encode()).hexdigest()
    meta_all = P.read_json(P.frames_meta_path(run_dir), {"rows": {}}) or {"rows": {}}
    meta_all.setdefault("rows", {})
    meta.update({
        "status": "ok",
        "job_id": P.job_id_for_row(row),
        "source": f"single_frames:{frames_dir}",
        "source_sha256": dir_hash,
        "background": {"mode": "per_frame", "frames": bg_stats},
        "extracted_at": P.now_iso(),
        "warnings": ["row imported from individually generated frames (no strip)"],
    })
    meta_all["rows"][row["name"]] = meta
    P.write_json(P.frames_meta_path(run_dir), meta_all)

    jid = P.job_id_for_row(row)
    for job in manifest["jobs"]:
        if job["id"] == jid:
            job["status"] = "done"
            job["extracted_sha256"] = dir_hash
            job["result"] = {
                "output_path": None,
                "source_path": str(frames_dir),
                "sha256": dir_hash,
                "size": None,
                "mode": "RGBA",
                "recorded_at": P.now_iso(),
                "note": "imported from single frames",
            }
    P.write_json(manifest_path, manifest)

    print(json.dumps({
        "ok": True,
        "row": row["name"],
        "frames": row["frames"],
        "frame_dir": str(out_dir),
        "next": f"inspect_frames.py --run-dir {run_dir}",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

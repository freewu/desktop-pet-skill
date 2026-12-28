#!/usr/bin/env python3
"""Extract per-frame RGBA sprites (192x208) from a recorded row strip.

Pipeline per row:
  1. load imagegen/<row-job>.png
  2. remove chroma background (soft alpha + colour decontamination)
  3. split into `frames` equal cells
  4. normalise the row: one shared scale + one shared placement offset so that
     vertical motion (jump height, run bounce) is preserved across frames

Usage:
  python extract_strip_frames.py --run-dir DIR [--row all|idle|running-right|...] [--force]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petlib as P  # noqa: E402


def set_manifest_job(manifest: dict, job_id: str, **fields) -> None:
    for job in manifest["jobs"]:
        if job["id"] == job_id:
            job.update(fields)
            return


def extract_row(run_dir: Path, row: dict, chroma_hex: str, force: bool = False) -> dict:
    run_dir = Path(run_dir)
    jid = P.job_id_for_row(row)
    manifest = P.read_json(run_dir / "imagegen-jobs.json", {"jobs": []})
    job = next((j for j in manifest["jobs"] if j["id"] == jid), None)
    strip_path = run_dir / (job["output_path"] if job else f"imagegen/{jid}.png")
    out_dir = run_dir / "decoded" / "frames" / row["name"]
    meta_all = P.read_json(P.frames_meta_path(run_dir), {"rows": {}})
    meta_all.setdefault("rows", {})
    prev = meta_all["rows"].get(row["name"])

    if not strip_path.exists():
        return {"row": row["name"], "status": "missing_strip", "strip": str(strip_path)}

    src_sha = P.sha256_file(strip_path)
    if (not force and prev and prev.get("source_sha256") == src_sha
            and (out_dir.exists() and len(list(out_dir.glob("*.png"))) == row["frames"])):
        return {"row": row["name"], "status": "cached", "frames": row["frames"]}

    with Image.open(strip_path) as im:
        im.load()
        strip_raw = im.copy()

    strip, bg_stats = P.key_out_background(strip_raw, chroma_hex)

    def fail(err: str, **extra):
        if out_dir.exists():
            shutil.rmtree(out_dir)
        entry = {
            "status": "failed",
            "job_id": jid,
            "error": err,
            "source": str(strip_path.relative_to(run_dir)),
            "source_sha256": src_sha,
            "background": bg_stats,
            "extracted_at": P.now_iso(),
        }
        entry.update(extra)
        meta_all["rows"][row["name"]] = entry
        P.write_json(P.frames_meta_path(run_dir), meta_all)
        return {"row": row["name"], "status": "failed", "error": err}

    if bg_stats.get("corner_opaque_fraction", 0.0) > 0.5:
        return fail(
            f"background not removed: chroma key {chroma_hex} does not match the image "
            "background (all four corners are still opaque); regenerate the strip on a flat "
            f"{chroma_hex} background, or pass the correct --chroma-key")

    layout = P.strip_layout_check(strip, row["frames"])
    if not layout["ok"]:
        return fail(
            f"strip layout check failed: {layout['reason']}; regenerate the strip with exactly "
            f"{row['frames']} sprites spread evenly across the full canvas width (each centred in its "
            "own equal slot) with flat background gaps between them, or split the row into single "
            "frames and use import_single_frames.py",
            layout=layout)
    try:
        frames, meta = P.strip_to_frames(strip, row["frames"])
    except ValueError as exc:
        return {"row": row["name"], "status": "failed", "error": str(exc)}

    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for i, frame in enumerate(frames):
        frame.save(out_dir / f"{i:02d}.png")

    warnings = []
    if bg_stats.get("transparent_fraction", 0.0) < 0.05:
        warnings.append("very little background removed: chroma key may be wrong or image is not flat")

    meta.update({
        "status": "ok",
        "job_id": jid,
        "source": str(strip_path.relative_to(run_dir)),
        "source_sha256": src_sha,
        "background": bg_stats,
        "extracted_at": P.now_iso(),
        "warnings": warnings,
    })
    meta_all["rows"][row["name"]] = meta
    P.write_json(P.frames_meta_path(run_dir), meta_all)
    if job is not None:
        set_manifest_job(manifest, jid, extracted_sha256=src_sha)
        P.write_json(run_dir / "imagegen-jobs.json", manifest)
    return {"row": row["name"], "status": "ok", "frames": row["frames"],
            "frame_dir": str(out_dir), "warnings": warnings}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Extract frames from row strips")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--row", default="all", help="row name, 'all', or job id")
    ap.add_argument("--chroma-key", default=None)
    ap.add_argument("--force", action="store_true")
    args = ap.parse_args(argv)

    run_dir = Path(args.run_dir).expanduser().resolve()
    manifest = P.read_json(run_dir / "imagegen-jobs.json")
    if not manifest:
        print(json.dumps({"ok": False, "error": f"no manifest at {run_dir}"}, ensure_ascii=False))
        return 1
    chroma_hex = args.chroma_key or manifest.get("chroma_key", P.CHROMA_DEFAULT)

    if args.row == "all":
        rows = P.ROWS_SPEC
    else:
        want = args.row.strip()
        row = P.ROW_BY_NAME.get(want)
        if row is None:
            row = next((P.ROW_BY_INDEX[j["row_index"]] for j in manifest["jobs"]
                        if j["id"] == want and j.get("row_index") is not None), None)
        if row is None:
            print(json.dumps({"ok": False, "error": f"unknown row: {want}",
                              "rows": list(P.ROW_BY_NAME)}, ensure_ascii=False))
            return 1
        rows = [row]

    results = [extract_row(run_dir, row, chroma_hex, force=args.force) for row in rows]
    failed = [r for r in results if r["status"] == "failed"]
    print(json.dumps({"ok": not failed, "run_dir": str(run_dir), "results": results},
                     ensure_ascii=False, indent=2))
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

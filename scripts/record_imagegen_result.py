#!/usr/bin/env python3
"""Record a generated image as the result of one job in the manifest.

The skill never calls an image API itself: the agent generates the image with
its image tool, saves it to a file, then registers it here (hash + metadata).

Usage:
  python record_imagegen_result.py --run-dir DIR --job base --image out/base.png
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


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Record an imagegen output for a job")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--job", required=True, help="job id, e.g. base or row-01-running-right")
    ap.add_argument("--image", required=True, help="path to the generated image")
    ap.add_argument("--note", default="", help="free-form note stored with the result")
    ap.add_argument("--allow-overwrite", action="store_true")
    args = ap.parse_args(argv)

    run_dir = Path(args.run_dir).expanduser().resolve()
    manifest_path = run_dir / "imagegen-jobs.json"
    manifest = P.read_json(manifest_path)
    if not manifest:
        print(json.dumps({"ok": False, "error": f"no manifest at {manifest_path}"}, ensure_ascii=False))
        return 1

    job = next((j for j in manifest["jobs"] if j["id"] == args.job), None)
    if job is None:
        print(json.dumps({"ok": False, "error": f"unknown job: {args.job}",
                          "jobs": [j["id"] for j in manifest["jobs"]]}, ensure_ascii=False))
        return 1
    if job.get("status") in ("done", "derived", "mirrored") and not args.allow_overwrite:
        print(json.dumps({"ok": False,
                          "error": f"job {args.job} already has status={job['status']} "
                                   "(pass --allow-overwrite or run queue_pet_repairs)"}, ensure_ascii=False))
        return 1

    src = Path(args.image).expanduser().resolve()
    if not src.exists():
        print(json.dumps({"ok": False, "error": f"image not found: {src}"}, ensure_ascii=False))
        return 1

    try:
        with Image.open(src) as im:
            im.load()
            src_mode, src_size = im.mode, list(im.size)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": f"not a readable image: {exc}"}, ensure_ascii=False))
        return 1
    if min(src_size) < 64:
        print(json.dumps({"ok": False, "error": f"image too small: {src_size}"}, ensure_ascii=False))
        return 1

    out_path = run_dir / job["output_path"]
    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists() and args.allow_overwrite:
        hist = run_dir / "imagegen" / "history"
        hist.mkdir(parents=True, exist_ok=True)
        prev = hist / f"{job['id']}.attempt{job.get('attempt', 1)}{out_path.suffix}"
        shutil.copyfile(out_path, prev)
    if src.suffix.lower() == ".png":
        shutil.copyfile(src, out_path)
    else:
        Image.open(src).save(out_path, format="PNG")

    warnings = []
    if job["kind"] == "row":
        # early layout check: warn before the extract step so a bad strip can be regenerated right away
        try:
            with Image.open(out_path) as im:
                keyed, _ = P.key_out_background(im.copy(), manifest.get("chroma_key", P.CHROMA_DEFAULT))
            layout = P.strip_layout_check(keyed, job["frames"])
            if not layout["ok"]:
                warnings.append(
                    f"early layout check failed: {layout['reason']} - regenerate this row before "
                    "running the pipeline (frames must be spread evenly across the full canvas width)")
        except Exception as exc:  # pragma: no cover - defensive
            warnings.append(f"early layout check skipped: {exc}")
    if job.get("mirror_derivable_from"):
        src_job = next((j for j in manifest["jobs"] if j["id"] == job["mirror_derivable_from"]), None)
        if src_job and src_job.get("status") in ("done", "derived") and job.get("status") != "mirrored":
            warnings.append(
                f"{job['mirror_derivable_from']} is ready: check symmetry safety, then prefer "
                "derive_running_left_from_running_right.py --confirm-symmetric")

    job["status"] = "done"
    job["result"] = {
        "output_path": job["output_path"],
        "source_path": str(src),
        "sha256": P.sha256_file(out_path),
        "size": src_size,
        "mode": src_mode,
        "recorded_at": P.now_iso(),
        "note": args.note,
        "aspect_deviation": round(P.strip_aspect_deviation(src_size[0], src_size[1], job["frames"]), 4)
        if job["kind"] == "row" else None,
    }
    P.write_json(manifest_path, manifest)

    print(json.dumps({
        "ok": True,
        "job": job["id"],
        "output_path": str(out_path),
        "size": src_size,
        "warnings": warnings,
        "next": "extract_strip_frames.py --run-dir ... --row <name>"
        if job["kind"] == "row" else "generate row strips referencing imagegen/base.png",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

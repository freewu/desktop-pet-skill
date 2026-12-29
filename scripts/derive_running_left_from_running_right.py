#!/usr/bin/env python3
"""Derive the `running-left` strip by horizontally mirroring `running-right`.

Only allowed when the character is mirror-safe (no text/numbers, no
asymmetric props, no directional lighting/shading, no one-sided accessories).
The caller must confirm this explicitly with --confirm-symmetric.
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
    ap = argparse.ArgumentParser(description="Mirror running-right into running-left")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--source", default="row-01-running-right")
    ap.add_argument("--target", default="row-02-running-left")
    ap.add_argument("--confirm-symmetric", action="store_true",
                    help="required: you verified the character is mirror-safe")
    args = ap.parse_args(argv)

    if not args.confirm_symmetric:
        print(json.dumps({
            "ok": False,
            "error": "missing --confirm-symmetric: verify no text, asymmetric props or "
                     "directional shading, or generate running-left normally instead",
        }, ensure_ascii=False, indent=2))
        return 2

    run_dir = Path(args.run_dir).expanduser().resolve()
    manifest_path = run_dir / "imagegen-jobs.json"
    manifest = P.read_json(manifest_path)
    if not manifest:
        print(json.dumps({"ok": False, "error": f"no manifest at {manifest_path}"}, ensure_ascii=False))
        return 1

    src_job = next((j for j in manifest["jobs"] if j["id"] == args.source), None)
    dst_job = next((j for j in manifest["jobs"] if j["id"] == args.target), None)
    if src_job is None or dst_job is None:
        print(json.dumps({"ok": False, "error": "source or target job not in manifest"}, ensure_ascii=False))
        return 1
    if src_job.get("status") not in ("done", "derived"):
        print(json.dumps({"ok": False,
                          "error": f"source job {args.source} is not done (status={src_job.get('status')})"},
                         ensure_ascii=False))
        return 1

    src_path = run_dir / src_job["output_path"]
    if not src_path.exists():
        print(json.dumps({"ok": False, "error": f"source image missing: {src_path}"}, ensure_ascii=False))
        return 1

    dst_path = run_dir / dst_job["output_path"]
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    if dst_path.exists():
        hist = run_dir / "imagegen" / "history"
        hist.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(dst_path, hist / f"{dst_job['id']}.attempt{dst_job.get('attempt', 1)}{dst_path.suffix}")

    frames = int(src_job.get("frames") or dst_job.get("frames") or P.ROW_BY_NAME["running-left"]["frames"])
    with Image.open(src_path) as im:
        src = im.convert("RGBA")
        w, h = src.size
        # Mirror each frame cell in place so temporal order is preserved. Flipping
        # the whole strip would also reverse frame order (moonwalking / interpolation
        # mismatch) while still storing the requested number of columns.
        bounds = [round(i * w / frames) for i in range(frames + 1)]
        mirrored = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        for i in range(frames):
            x0, x1 = bounds[i], bounds[i + 1]
            cell = src.crop((x0, 0, x1, h)).transpose(Image.FLIP_LEFT_RIGHT)
            mirrored.paste(cell, (x0, 0))
        mirrored.save(dst_path, format="PNG")
        size = list(mirrored.size)

    dst_job["status"] = "derived"
    dst_job["result"] = {
        "output_path": dst_job["output_path"],
        "derived_from": args.source,
        "source_sha256": src_job.get("result", {}).get("sha256"),
        "sha256": P.sha256_file(dst_path),
        "size": size,
        "mode": "RGBA",
        "recorded_at": P.now_iso(),
        "note": "horizontal mirror of running-right",
        "aspect_deviation": round(P.strip_aspect_deviation(size[0], size[1], dst_job["frames"]), 4),
    }
    P.write_json(manifest_path, manifest)
    P.write_json(run_dir / "decoded" / "mirror.json", {
        "target": args.target,
        "source": args.source,
        "source_sha256": dst_job["result"]["source_sha256"],
        "derived_sha256": dst_job["result"]["sha256"],
        "created_at": P.now_iso(),
    })

    print(json.dumps({
        "ok": True,
        "job": dst_job["id"],
        "output_path": str(dst_path),
        "derived_from": args.source,
        "next": f"extract_strip_frames.py --run-dir {run_dir} --row running-left",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

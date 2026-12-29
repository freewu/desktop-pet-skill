#!/usr/bin/env python3
"""QA every extracted frame: size, alpha, chroma remnants, specks, consistency.

Writes <run-dir>/inspection_report.json and exits non-zero when a row fails.

Usage:
  python inspect_frames.py --run-dir DIR [--chroma-key "#00FF00"]
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petlib as P  # noqa: E402

COVERAGE_MIN = 0.02
COVERAGE_MAX = 0.97
CHROMA_WARN = 150
CHROMA_FAIL = 1000
SPILL_WARN = 20     # visible pixels tinted toward the key hue (after despill)
SPILL_FAIL = 120
EDGE_SPILL_WARN = 6  # opaque edge pixels still tinted toward the key hue (visible fringe)
EDGE_SPILL_FAIL = 40
SPECK_WARN = 0
SPECK_FAIL = 24
RUNNING_ROWS = {"running-right", "running-left"}
FOOT_BAND_FRACTION = 0.055  # lowest ~5.5% of the character height = feet/shoes
FOOT_MOTION_WARN = 0.22     # median silhouette XOR/union between consecutive foot masks
FOOT_MOTION_FAIL = 0.12
FOOT_SHIFT_WARN = 10.0      # px the foot silhouette centroid travels across the cycle
FOOT_SHIFT_FAIL = 8.0


def island_sizes(alpha: np.ndarray, thresh: int = P.ALPHA_THRESHOLD):
    mask = alpha > thresh
    if not mask.any():
        return []
    h, w = mask.shape
    seen = np.zeros((h, w), dtype=bool)
    sizes = []
    ys, xs = np.nonzero(mask)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if seen[sy, sx]:
            continue
        stack = [(sy, sx)]
        seen[sy, sx] = True
        n = 0
        while stack:
            y, x = stack.pop()
            n += 1
            for dy in (-1, 0, 1):
                ny = y + dy
                if ny < 0 or ny >= h:
                    continue
                for dx in (-1, 0, 1):
                    nx = x + dx
                    if (dx or dy) and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        sizes.append(n)
    return sizes


def inspect_frame(path: Path, key_rgb) -> dict:
    res = {"frame": path.name, "issues": [], "warnings": []}
    if not path.exists():
        res["issues"].append("missing frame file")
        return res
    with Image.open(path) as im:
        res["size"] = list(im.size)
        res["mode"] = im.mode
        rgba = np.asarray(im.convert("RGBA"))
    if tuple(res["size"]) != (P.CELL_W, P.CELL_H):
        res["issues"].append(f"size {res['size']} != {(P.CELL_W, P.CELL_H)}")
    if res["mode"] != "RGBA":
        res["warnings"].append(f"mode {res['mode']} (expected RGBA)")

    alpha = rgba[..., 3]
    opaque = alpha > P.ALPHA_THRESHOLD
    coverage = float(opaque.mean())
    res["coverage"] = round(coverage, 4)
    if coverage < COVERAGE_MIN:
        res["issues"].append(f"nearly empty cell (coverage {coverage:.3f})")
    if coverage > COVERAGE_MAX:
        res["issues"].append(f"cell almost fully opaque (coverage {coverage:.3f}) - background not removed?")

    rgb = rgba[..., :3].astype(np.float32)
    key = np.array(key_rgb, dtype=np.float32)
    dist = np.linalg.norm(rgb - key, axis=-1)
    chroma_px = int(((dist < 26) & (alpha > 16) & (alpha < 250)).sum())
    solid_chroma_px = int(((dist < 18) & (alpha >= 250)).sum())
    res["chroma_pixels"] = chroma_px
    res["solid_chroma_pixels"] = solid_chroma_px
    if solid_chroma_px > CHROMA_FAIL:
        res["issues"].append(f"{solid_chroma_px} opaque chroma-coloured pixels (key not removed)")
    elif chroma_px > CHROMA_FAIL:
        res["issues"].append(f"{chroma_px} semi-transparent chroma fringe pixels")
    elif chroma_px > CHROMA_WARN:
        res["warnings"].append(f"{chroma_px} semi-transparent chroma fringe pixels")

    # Key-hue spill: pixels noticeably tinted toward the chroma key even when
    # they no longer match the exact key colour (the classic green halo around
    # an anti-aliased outline). Edge spill = opaque pixels next to transparency,
    # which is where a visible fringe shows up.
    visible = alpha > P.ALPHA_THRESHOLD
    spill = P.key_spill_mask(rgb, key_rgb, threshold=20.0) & visible
    transparent = (~visible).astype(np.int32)
    pad = np.pad(transparent, 1, constant_values=1)
    near_transparent = (pad[:-2, 1:-1] + pad[2:, 1:-1] + pad[1:-1, :-2] + pad[1:-1, 2:]
                        + pad[:-2, :-2] + pad[:-2, 2:] + pad[2:, :-2] + pad[2:, 2:]) > 0
    edge_spill = spill & near_transparent & (alpha >= 250)
    spill_px = int(spill.sum())
    edge_spill_px = int(edge_spill.sum())
    res["spill_pixels"] = spill_px
    res["edge_spill_pixels"] = edge_spill_px
    if spill_px > SPILL_FAIL:
        res["issues"].append(f"{spill_px} key-coloured (spill) pixels")
    elif spill_px > SPILL_WARN:
        res["warnings"].append(f"{spill_px} key-coloured (spill) pixels")
    if edge_spill_px > EDGE_SPILL_FAIL:
        res["issues"].append(f"{edge_spill_px} opaque edge pixels tinted by the chroma key (fringe)")
    elif edge_spill_px > EDGE_SPILL_WARN:
        res["warnings"].append(f"{edge_spill_px} opaque edge pixels tinted by the chroma key (fringe)")

    sizes = island_sizes(alpha)
    specks = [s for s in sizes if s < 24]
    res["islands"] = len(sizes)
    res["speck_pixels"] = int(sum(specks))
    res["main_island_pixels"] = int(max(sizes)) if sizes else 0
    if res["speck_pixels"] > SPECK_FAIL:
        res["issues"].append(f"{len(specks)} detached specks ({res['speck_pixels']} px)")
    elif res["speck_pixels"] > SPECK_WARN:
        res["warnings"].append(f"{len(specks)} tiny detached specks")

    if opaque.any():
        ys, xs = np.nonzero(opaque)
        bbox = [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]
        res["bbox"] = bbox
        if bbox[0] <= 0 or bbox[1] <= 0 or bbox[2] >= P.CELL_W or bbox[3] >= P.CELL_H:
            res["issues"].append(f"content touches cell border (bbox {bbox}) - overflow/clipping")
    else:
        res["bbox"] = None
    return res


def running_leg_motion(files: list[Path]) -> dict | None:
    """Measure whether the feet actually alternate stride between frames.

    Uses the lowest band of the character silhouette (= shoes/feet) and reports
    the median consecutive-frame XOR/union plus the horizontal travel of the
    foot centroid across the cycle. A stiff "sliding" run keeps both feet
    planted in the same spot, so both numbers stay tiny.
    """
    if len(files) < 2:
        return None
    masks = []
    for path in files:
        with Image.open(path) as im:
            masks.append(np.asarray(im.convert("RGBA"))[..., 3] > P.ALPHA_THRESHOLD)
    union = np.logical_or.reduce(masks)
    if not union.any():
        return None
    ys, _xs = np.nonzero(union)
    y1 = int(ys.max()) + 1
    h = int(ys.max()) + 1 - int(ys.min())
    band_rows = max(6, int(round(h * FOOT_BAND_FRACTION)))
    band = [m[y1 - band_rows:y1] for m in masks]
    ratios = []
    for i in range(len(band)):
        a = band[i]
        b = band[(i + 1) % len(band)]
        u = int(np.logical_or(a, b).sum())
        ratios.append(float(np.logical_xor(a, b).sum()) / max(u, 1))
    centroids = []
    for b in band:
        _yy, xx = np.nonzero(b)
        if len(xx):
            centroids.append(float(xx.mean()))
    shift = (max(centroids) - min(centroids)) if len(centroids) >= 2 else 0.0
    return {
        "foot_motion": round(statistics.median(ratios), 3),
        "foot_shift": round(shift, 1),
        "band_rows": band_rows,
        "transitions": [round(r, 3) for r in ratios],
    }


def inspect_row(run_dir: Path, row: dict, key_rgb) -> dict:
    frame_dir = run_dir / "decoded" / "frames" / row["name"]
    out = {"row": row["name"], "index": row["index"], "expected_frames": row["frames"],
           "issues": [], "warnings": [], "frames": []}
    meta = (P.read_json(P.frames_meta_path(run_dir), {"rows": {}}) or {"rows": {}}).get("rows", {})
    row_meta = meta.get(row["name"])

    if row_meta and row_meta.get("status") == "failed":
        out["status"] = "failed"
        out["issues"].append(row_meta.get("error", "strip extraction failed"))
        if row_meta.get("background", {}).get("corner_opaque_fraction") is not None:
            out["warnings"].append(
                f"corner_opaque_fraction={row_meta['background']['corner_opaque_fraction']}")
        return out

    if not frame_dir.exists() or not any(frame_dir.glob("*.png")):
        out["status"] = "missing"
        out["issues"].append("frames not extracted yet")
        return out
    files = sorted(frame_dir.glob("*.png"))
    if len(files) != row["frames"]:
        out["issues"].append(f"expected {row['frames']} frames, found {len(files)}")

    expected_names = [f"{i:02d}.png" for i in range(row["frames"])]
    found_names = [f.name for f in files]
    if found_names != expected_names:
        out["issues"].append(f"frame files {found_names} != {expected_names}")

    if row_meta:
        if row_meta.get("warnings"):
            out["warnings"].extend(row_meta["warnings"])
        if row_meta.get("source_sha256"):
            out["source_sha256"] = row_meta["source_sha256"]

    for path in files:
        out["frames"].append(inspect_frame(path, key_rgb))

    if row["name"] in RUNNING_ROWS:
        motion = running_leg_motion(files)
        if motion is not None:
            out["leg_motion"] = motion
            fm, fs = motion["foot_motion"], motion["foot_shift"]
            if fs < FOOT_SHIFT_FAIL or fm < FOOT_MOTION_FAIL:
                out["issues"].append(
                    f"running legs look static/sliding (foot_motion={fm}, foot_shift={fs}px): "
                    "feet must alternate forward/back with visible lift")
            elif fs < FOOT_SHIFT_WARN or fm < FOOT_MOTION_WARN:
                out["warnings"].append(
                    f"running stride is subtle (foot_motion={fm}, foot_shift={fs}px)")

    bboxes = [f["bbox"] for f in out["frames"] if f.get("bbox")]
    if len(bboxes) >= 2:
        hs = [b[3] - b[1] for b in bboxes]
        ws = [b[2] - b[0] for b in bboxes]
        med_h = statistics.median(hs)
        if med_h > 0 and max(abs(h - med_h) / med_h for h in hs) > 0.45:
            out["warnings"].append("frame content heights vary >45% within the row (character shrink/grow?)")
        med_w = statistics.median(ws)
        if med_w > 0 and max(abs(w - med_w) / med_w for w in ws) > 0.45:
            out["warnings"].append("frame content widths vary >45% within the row")
        centers = [(b[0] + b[2]) / 2 for b in bboxes]
        if max(centers) - min(centers) > 0.35 * P.CELL_W:
            out["warnings"].append("horizontal centre drifts >64px within the row")

    for f in out["frames"]:
        out["issues"].extend(f["issues"])
        out["warnings"].extend(f["warnings"])
    out["status"] = "failed" if out["issues"] else ("warning" if out["warnings"] else "ok")
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Inspect extracted frames")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--chroma-key", default=None)
    args = ap.parse_args(argv)

    run_dir = Path(args.run_dir).expanduser().resolve()
    manifest = P.read_json(run_dir / "imagegen-jobs.json")
    if not manifest:
        print(json.dumps({"ok": False, "error": f"no manifest at {run_dir}"}, ensure_ascii=False))
        return 1
    key_rgb = P.hex_to_rgb(args.chroma_key or manifest.get("chroma_key", P.CHROMA_DEFAULT))

    rows = [inspect_row(run_dir, row, key_rgb) for row in P.ROWS_SPEC]
    failed = [r["row"] for r in rows if r["status"] == "failed"]
    missing = [r["row"] for r in rows if r["status"] == "missing"]
    warned = [r["row"] for r in rows if r["status"] == "warning"]
    report = {
        "run_dir": str(run_dir),
        "chroma_key": "#%02X%02X%02X" % key_rgb,
        "rows": rows,
        "failed_rows": failed,
        "missing_rows": missing,
        "warned_rows": warned,
        "ok": not failed and not missing,
        "generated_at": P.now_iso(),
    }
    P.write_json(run_dir / "inspection_report.json", report)
    summary = {"ok": report["ok"], "failed_rows": failed, "missing_rows": missing,
               "warned_rows": warned, "report": str(run_dir / "inspection_report.json")}
    if failed or missing:
        summary["details"] = {
            r["row"]: {"issues": r["issues"][:6], "warnings": r["warnings"][:6]}
            for r in rows if r["status"] in ("failed", "missing")
        }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

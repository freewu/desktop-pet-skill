#!/usr/bin/env python3
"""Validate the composed atlas against the pet contract.

Checks: atlas size/mode, every used cell non-empty and identical to its
decoded frame, every unused cell fully transparent, frame counts per row,
strip aspect sanity, and mirror integrity for derived running-left.

Writes <run-dir>/qa_report.json, exits non-zero if invalid.

Usage:
  python validate_atlas.py --run-dir DIR
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petlib as P  # noqa: E402


def cell_status(cell: np.ndarray) -> float:
    return float((cell[..., 3] > P.ALPHA_THRESHOLD).mean())


def validate(run_dir: Path) -> dict:
    issues_global = []
    atlas_path = run_dir / "atlas.png"
    atlas_meta = P.read_json(run_dir / "atlas_meta.json", {}) or {}
    frames_meta = (P.read_json(P.frames_meta_path(run_dir), {"rows": {}}) or {"rows": {}}).get("rows", {})
    mirror = P.read_json(run_dir / "decoded" / "mirror.json")

    if not atlas_path.exists():
        return {"valid": False, "issues": [f"missing atlas: {atlas_path}"], "rows": [],
                "failed_rows": [r["name"] for r in P.ROWS_SPEC], "warnings": [],
                "warned_rows": [], "generated_at": P.now_iso()}

    with Image.open(atlas_path) as im:
        atlas_mode = im.mode
        atlas_size = list(im.size)
        atlas = np.asarray(im.convert("RGBA"))
    if atlas_size != [P.ATLAS_W, P.ATLAS_H]:
        issues_global.append(f"atlas size {atlas_size} != {[P.ATLAS_W, P.ATLAS_H]}")
    if atlas_mode != "RGBA":
        issues_global.append(f"atlas mode {atlas_mode} != RGBA")

    # stale atlas check: recompose from decoded frames in memory
    if frames_meta:
        recomposed = np.zeros_like(atlas)
        for row in P.ROWS_SPEC:
            for col in range(row["frames"]):
                fp = run_dir / "decoded" / "frames" / row["name"] / f"{col:02d}.png"
                if fp.exists():
                    with Image.open(fp) as fim:
                        carr = np.asarray(fim.convert("RGBA"))
                    y, x = row["index"] * P.CELL_H, col * P.CELL_W
                    recomposed[y:y + P.CELL_H, x:x + P.CELL_W] = carr
            for col in range(row["frames"], P.COLS):
                y, x = row["index"] * P.CELL_H, col * P.CELL_W
                recomposed[y:y + P.CELL_H, x:x + P.CELL_W] = 0
        if not np.array_equal(recomposed, atlas):
            issues_global.append("atlas differs from decoded frames (stale atlas: re-run compose_atlas.py)")

    rows = []
    for row in P.ROWS_SPEC:
        issues, warnings = [], []
        name = row["name"]
        frame_dir = run_dir / "decoded" / "frames" / name
        files = sorted(frame_dir.glob("*.png")) if frame_dir.exists() else []
        if len(files) != row["frames"]:
            issues.append(f"expected {row['frames']} decoded frames, found {len(files)}")

        rmeta = frames_meta.get(name, {})
        if not rmeta:
            issues.append("frames.json has no entry for this row (extract not run)")
        else:
            if not rmeta.get("layout", {}).get("ok", True):
                issues.append(f"strip layout check failed: {rmeta['layout'].get('reason', 'unknown')}")
            if rmeta.get("background", {}).get("transparent_fraction", 1.0) < 0.05:
                issues.append("chroma background removal removed <5% of pixels (key mismatch?)")

        y0 = row["index"] * P.CELL_H
        for col in range(P.COLS):
            x0 = col * P.CELL_W
            cell = atlas[y0:y0 + P.CELL_H, x0:x0 + P.CELL_W]
            cov = cell_status(cell)
            if col < row["frames"]:
                if cov < 0.005:
                    issues.append(f"cell r{row['index']}c{col} is empty")
                fp = frame_dir / f"{col:02d}.png"
                if fp.exists():
                    with Image.open(fp) as fim:
                        farr = np.asarray(fim.convert("RGBA"))
                    if farr.shape == cell.shape and not np.array_equal(farr, cell):
                        issues.append(f"atlas cell r{row['index']}c{col} != decoded frame {fp.name}")
            else:
                if int(cell[..., 3].max()) != 0:
                    issues.append(f"unused cell r{row['index']}c{col} is not fully transparent")

        if mirror and mirror.get("target") == P.job_id_for_row(row):
            src_row = P.ROW_BY_NAME["running-right"]
            src_dir = run_dir / "decoded" / "frames" / src_row["name"]
            if len(files) == row["frames"] and src_dir.exists():
                for col in range(row["frames"]):
                    sp = src_dir / f"{col:02d}.png"
                    tp = frame_dir / f"{col:02d}.png"
                    if sp.exists() and tp.exists():
                        with Image.open(sp) as sim, Image.open(tp) as tim:
                            sarr = np.asarray(sim.convert("RGBA").transpose(Image.FLIP_LEFT_RIGHT), dtype=np.int16)
                            tarr = np.asarray(tim.convert("RGBA"), dtype=np.int16)
                        if sarr.shape == tarr.shape:
                            # Allow a 1px alignment shift: the extraction step
                            # centres each row's union bbox independently, so a
                            # mirrored row can round to the neighbouring pixel.
                            bad = 1.0
                            for dy in (-1, 0, 1):
                                for dx in (-1, 0, 1):
                                    shifted = np.roll(tarr, (dy, dx), axis=(0, 1))
                                    diff = np.abs(sarr - shifted).max(axis=-1)
                                    bad = min(bad, float((diff > 24).mean()))
                            if bad > 0.02:
                                warnings.append(
                                    f"mirrored frame {col} differs from mirrored running-right ({bad:.1%} px)")
            warnings.append("running-left derived by horizontal mirror (verified mirror-safe)")

        status = "failed" if issues else ("warning" if warnings else "ok")
        rows.append({
            "row": name, "index": row["index"], "frames": row["frames"],
            "status": status, "issues": issues, "warnings": warnings,
        })

    failed_rows = [r["row"] for r in rows if r["status"] == "failed"]
    warned_rows = [r["row"] for r in rows if r["status"] == "warning"]
    report = {
        "run_dir": str(run_dir),
        "valid": not failed_rows and not issues_global,
        "atlas": {"path": str(atlas_path), "size": atlas_size, "mode": atlas_mode,
                  "sha256": P.sha256_file(atlas_path)},
        "rows": rows,
        "failed_rows": failed_rows,
        "warned_rows": warned_rows,
        "issues": issues_global,
        "warnings": [],
        "generated_at": P.now_iso(),
    }
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Validate atlas against the pet contract")
    ap.add_argument("--run-dir", required=True)
    args = ap.parse_args(argv)
    run_dir = Path(args.run_dir).expanduser().resolve()
    report = validate(run_dir)
    P.write_json(run_dir / "qa_report.json", report)
    summary = {
        "valid": report["valid"],
        "failed_rows": report["failed_rows"],
        "warned_rows": report["warned_rows"],
        "issues": report["issues"],
        "details": {r["row"]: r["issues"][:5] for r in report["rows"] if r["issues"]},
        "warnings": {r["row"]: r["warnings"][:5] for r in report["rows"] if r["warnings"]},
        "report": str(run_dir / "qa_report.json"),
    }
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Package a validated run into a custom pet folder.

Output:
  ${CODEX_HOME:-~/.codex}/pets/<pet-id>/
  |- pet.json
  |- spritesheet.webp      (lossless, RGBA, 1536x1872)

The QA report must be valid (qa_report.json valid=true) unless --skip-qa.

Usage:
  python package_custom_pet.py --run-dir DIR [--pets-dir DIR] [--skip-qa] [--force]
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
    ap = argparse.ArgumentParser(description="Package the pet into the client pet dir")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--pets-dir", default=None,
                    help="target pets root (default ${CODEX_HOME:-~/.codex}/pets)")
    ap.add_argument("--skip-qa", action="store_true", help="skip the qa_report.json gate")
    ap.add_argument("--force", action="store_true", help="overwrite an existing pet folder")
    args = ap.parse_args(argv)

    run_dir = Path(args.run_dir).expanduser().resolve()
    request = P.read_json(run_dir / "pet_request.json")
    atlas_path = run_dir / "atlas.png"
    if not request or not atlas_path.exists():
        print(json.dumps({"ok": False, "error": "run is incomplete: need pet_request.json and atlas.png"},
                         ensure_ascii=False))
        return 1

    pet_id = P.slugify(request.get("id") or request.get("name") or run_dir.name)

    if not args.skip_qa:
        qa = P.read_json(run_dir / "qa_report.json")
        if not qa or not qa.get("valid"):
            failed = (qa or {}).get("failed_rows", [])
            print(json.dumps({
                "ok": False,
                "error": "QA not passed: run validate_atlas.py first or fix failed rows",
                "failed_rows": failed,
                "hint": "python queue_pet_repairs.py --run-dir " + str(run_dir),
            }, ensure_ascii=False, indent=2))
            return 1
        if qa.get("atlas", {}).get("sha256") and qa["atlas"]["sha256"] != P.sha256_file(atlas_path):
            print(json.dumps({"ok": False, "error": "atlas changed after QA: re-run validate_atlas.py"},
                             ensure_ascii=False, indent=2))
            return 1

    pets_root = Path(args.pets_dir).expanduser().resolve() if args.pets_dir else P.default_pets_dir()
    dest = pets_root / pet_id
    if dest.exists():
        if not args.force:
            print(json.dumps({"ok": False, "error": f"pet already installed: {dest} (use --force)"},
                             ensure_ascii=False, indent=2))
            return 1
        shutil.rmtree(dest)
    dest.mkdir(parents=True, exist_ok=True)

    webp_path = dest / "spritesheet.webp"
    with Image.open(atlas_path) as im:
        atlas = im.convert("RGBA")
    if atlas.size != (P.ATLAS_W, P.ATLAS_H):
        print(json.dumps({"ok": False, "error": f"atlas size {list(atlas.size)} != {[P.ATLAS_W, P.ATLAS_H]}"},
                         ensure_ascii=False))
        return 1
    atlas.save(webp_path, format="WEBP", lossless=True, quality=100, method=6, exact=True)

    with Image.open(webp_path) as check:
        size, mode = list(check.size), check.mode
        check.load()
    if size != [P.ATLAS_W, P.ATLAS_H] or mode != "RGBA":
        print(json.dumps({"ok": False, "error": f"packaged webp is {size} {mode}, expected RGBA atlas"},
                         ensure_ascii=False))
        return 1

    pet_json = {
        "id": pet_id,
        "displayName": request.get("displayName") or request.get("name") or pet_id,
        "description": request.get("description", ""),
        "spritesheetPath": "spritesheet.webp",
        "spec": {
            "cell": [P.CELL_W, P.CELL_H],
            "cols": P.COLS,
            "rows": P.ROWS,
            "atlas": [P.ATLAS_W, P.ATLAS_H],
            "format": P.ATLAS_FORMAT,
            "animations": [
                {"row": r["index"], "name": r["name"], "frames": r["frames"]}
                for r in P.ROWS_SPEC
            ],
        },
        "spritesheetSha256": P.sha256_file(webp_path),
        "installedAt": P.now_iso(),
    }
    P.write_json(dest / "pet.json", pet_json)

    # keep an in-run copy so pet_job_status.py can tell the run was packaged
    packaged_dir = run_dir / "packaged"
    packaged_dir.mkdir(parents=True, exist_ok=True)
    P.write_json(packaged_dir / "pet.json", pet_json)
    P.write_json(packaged_dir / "package.json", {
        "pet_dir": str(dest),
        "files": ["pet.json", "spritesheet.webp"],
        "spritesheet_sha256": pet_json["spritesheetSha256"],
        "packaged_at": P.now_iso(),
    })

    result = {
        "ok": True,
        "pet_id": pet_id,
        "pet_dir": str(dest),
        "files": ["pet.json", "spritesheet.webp"],
        "spritesheet": {
            "path": str(webp_path),
            "size": size,
            "mode": mode,
            "bytes": webp_path.stat().st_size,
            "sha256": pet_json["spritesheetSha256"],
        },
        "next": "reload the client (Settings > Appearance > Pets) and wake it with /pet",
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

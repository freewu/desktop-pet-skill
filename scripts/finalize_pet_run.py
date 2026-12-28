#!/usr/bin/env python3
"""Run the deterministic tail of the pipeline in one command.

extract strips -> inspect frames -> compose atlas -> validate atlas
-> contact sheet -> animation previews -> (optional) package pet

Stops at the first gate that fails and prints the exact next command.

Usage:
  python finalize_pet_run.py --run-dir DIR [--install] [--pets-dir DIR]
                             [--skip-videos] [--skip-preview] [--force-package]
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent


def run_step(label: str, script: str, args: list[str]) -> dict:
    cmd = [sys.executable, str(HERE / script)] + args
    proc = subprocess.run(cmd, capture_output=True, text=True)
    parsed = None
    try:
        parsed = json.loads(proc.stdout)
    except Exception:
        parsed = None
    return {
        "step": label,
        "cmd": " ".join(cmd),
        "returncode": proc.returncode,
        "ok": proc.returncode == 0,
        "result": parsed,
        "stdout_tail": None if parsed is not None else proc.stdout[-1500:],
        "stderr_tail": proc.stderr[-1500:] if proc.stderr else None,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Finalize a hatch-pet run")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--install", action="store_true", help="package into the client pet dir")
    ap.add_argument("--pets-dir", default=None)
    ap.add_argument("--skip-videos", action="store_true")
    ap.add_argument("--skip-preview", action="store_true", help="skip contact sheet + videos")
    ap.add_argument("--force-package", action="store_true", help="overwrite an installed pet")
    args = ap.parse_args(argv)

    run_dir = Path(args.run_dir).expanduser().resolve()
    run = str(run_dir)
    steps = []

    plan = [
        ("extract", "extract_strip_frames.py", ["--run-dir", run]),
        ("inspect", "inspect_frames.py", ["--run-dir", run]),
        ("compose", "compose_atlas.py", ["--run-dir", run]),
        ("validate", "validate_atlas.py", ["--run-dir", run]),
    ]
    if not args.skip_preview:
        plan.append(("contact_sheet", "make_contact_sheet.py", ["--run-dir", run]))
        if not args.skip_videos:
            plan.append(("videos", "render_animation_videos.py", ["--run-dir", run]))
    if args.install:
        pkg_args = ["--run-dir", run]
        if args.pets_dir:
            pkg_args += ["--pets-dir", args.pets_dir]
        if args.force_package:
            pkg_args.append("--force")
        plan.append(("package", "package_custom_pet.py", pkg_args))

    failed_step = None
    for label, script, step_args in plan:
        res = run_step(label, script, step_args)
        steps.append(res)
        if not res["ok"]:
            failed_step = label
            break

    summary = {
        "ok": failed_step is None,
        "run_dir": run,
        "steps": [{"step": s["step"], "ok": s["ok"]} for s in steps],
        "failed_step": failed_step,
    }
    if failed_step == "inspect":
        summary["next"] = f"queue_pet_repairs.py --run-dir {run}"
    elif failed_step == "validate":
        summary["next"] = f"queue_pet_repairs.py --run-dir {run}"
    elif failed_step == "extract":
        summary["next"] = "generate missing strips, record them, then re-run finalize_pet_run.py"
    elif failed_step:
        summary["last_output"] = steps[-1].get("stdout_tail") or steps[-1].get("stderr_tail")

    if failed_step:
        last = steps[-1]
        if last.get("result"):
            summary["details"] = last["result"]
    else:
        if args.install:
            summary["installed"] = steps[-1]["result"].get("pet_dir")
        summary["artifacts"] = {
            "atlas": str(run_dir / "atlas.png"),
            "qa_report": str(run_dir / "qa_report.json"),
            "contact_sheet": None if args.skip_preview else str(run_dir / "contact_sheet.png"),
            "videos": None if (args.skip_preview or args.skip_videos) else str(run_dir / "videos"),
        }
        if not args.install:
            summary["next"] = f"package_custom_pet.py --run-dir {run}"

    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())

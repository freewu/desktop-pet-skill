#!/usr/bin/env python3
"""Show the state of a hatch-pet run: job statuses, stage, next actions.

Usage:
  python pet_job_status.py --run-dir DIR [--json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petlib as P  # noqa: E402


def build_status(run_dir: Path) -> dict:
    manifest = P.read_json(run_dir / "imagegen-jobs.json")
    if not manifest:
        return {"ok": False, "error": f"no manifest at {run_dir}"}
    jobs = manifest["jobs"]
    frame_meta = (P.read_json(P.frames_meta_path(run_dir), {"rows": {}}) or {"rows": {}}).get("rows", {})
    inspection = P.read_json(run_dir / "inspection_report.json")
    qa = P.read_json(run_dir / "qa_report.json")
    pet_json = P.read_json(run_dir / "packaged" / "pet.json")

    jobs_out = []
    for job in jobs:
        out_path = run_dir / job["output_path"]
        entry = {
            "job": job["id"],
            "kind": job["kind"],
            "status": job.get("status", "pending"),
            "attempt": job.get("attempt", 1),
            "frames": job["frames"],
            "output": job["output_path"],
            "output_exists": out_path.exists(),
            "extracted": (job.get("row_name") in frame_meta) if job["kind"] == "row" else None,
            "prompt": job["prompt_path"],
        }
        if job.get("repair_prompt_path"):
            entry["repair_prompt"] = job["repair_prompt_path"]
        if job["kind"] == "row":
            entry["qa"] = None
            for report in (inspection, qa):
                if report:
                    r = next((r for r in report.get("rows", []) if r["row"] == job["row_name"]), None)
                    if r:
                        entry["qa"] = r.get("status")
        jobs_out.append(entry)

    base_done = any(j["job"] == "base" and j.get("status") == "done" and j.get("output_exists")
                    for j in jobs_out)
    pending = [j["job"] for j in jobs_out if j["status"] == "pending"]
    recorded = [j["job"] for j in jobs_out if j["status"] in ("done", "derived") and j["output_exists"]]
    not_extracted = [j["job"] for j in jobs_out
                     if j["kind"] == "row" and j["status"] in ("done", "derived") and not j["extracted"]]

    if qa and qa.get("valid"):
        stage = "validated" if not pet_json else "packaged"
    elif qa and not qa.get("valid"):
        stage = "qa_failed"
    elif (run_dir / "atlas.png").exists():
        stage = "composed"
    elif frame_meta:
        stage = "extracting"
    elif recorded:
        stage = "generating"
    else:
        stage = "prepared"

    stages = [
        ("1. base image recorded", base_done),
        ("2. all strips recorded", all(j["status"] in ("done", "derived") for j in jobs_out if j["kind"] == "row")),
        ("3. frames extracted", all(j["row_name"] in frame_meta for j in jobs if j["kind"] == "row")),
        ("4. atlas composed", (run_dir / "atlas.png").exists()),
        ("5. atlas validated", bool(qa and qa.get("valid"))),
        ("6. packaged", bool(pet_json) or (run_dir / "packaged" / "pet.json").exists()),
    ]

    next_actions = []
    if not base_done:
        next_actions.append("generate base image, then: record_imagegen_result.py --job base --image <file>")
    elif pending:
        next_actions.append("generate pending jobs (parallel ok): " + ", ".join(pending))
    elif not_extracted:
        next_actions.append(f"extract_strip_frames.py --run-dir {run_dir} --force")
    elif not (run_dir / "atlas.png").exists() or inspection is None:
        next_actions.append("inspect_frames.py, then compose_atlas.py, then validate_atlas.py")
    elif qa and not qa.get("valid"):
        next_actions.append(f"queue_pet_repairs.py --run-dir {run_dir}")
    elif not pet_json:
        next_actions.append("finalize_pet_run.py --run-dir " + str(run_dir))

    return {
        "ok": True,
        "run_dir": str(run_dir),
        "name": manifest.get("name"),
        "chroma_key": manifest.get("chroma_key"),
        "stage": stage,
        "progress": [{"step": label, "done": bool(done)} for label, done in stages],
        "jobs": jobs_out,
        "failed_rows": (qa or {}).get("failed_rows", []),
        "warned_rows": (qa or {}).get("warned_rows", []),
        "repair_attempts": len(manifest.get("repair_history", [])),
        "next_actions": next_actions,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Show hatch-pet run status")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--json", action="store_true", help="raw JSON only (default: human summary + JSON)")
    args = ap.parse_args(argv)
    run_dir = Path(args.run_dir).expanduser().resolve()
    status = build_status(run_dir)
    if not status.get("ok"):
        print(json.dumps(status, ensure_ascii=False, indent=2))
        return 1
    if args.json:
        print(json.dumps(status, ensure_ascii=False, indent=2))
        return 0
    print(f"run: {status['run_dir']}  ({status['name']}, chroma {status['chroma_key']})")
    print(f"stage: {status['stage']}  repair_attempts: {status['repair_attempts']}")
    print("progress:")
    for step in status["progress"]:
        print(f"  [{'x' if step['done'] else ' '}] {step['step']}")
    print("jobs:")
    for j in status["jobs"]:
        flags = f"out={'y' if j['output_exists'] else 'n'}"
        if j.get("extracted") is not None:
            flags += f" extracted={'y' if j['extracted'] else 'n'}"
        if j.get("qa"):
            flags += f" qa={j['qa']}"
        print(f"  {j['job']:<28} {j['status']:<9} attempt={j['attempt']} {flags}")
    if status["failed_rows"]:
        print("failed rows: " + ", ".join(status["failed_rows"]))
    if status["warned_rows"]:
        print("warned rows: " + ", ".join(status["warned_rows"]))
    if status["next_actions"]:
        print("next:")
        for action in status["next_actions"]:
            print("  - " + action)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

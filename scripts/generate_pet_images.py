#!/usr/bin/env python3
"""Print the generation plan for a run: which jobs still need an image, with
prompt paths and grounded reference images.

This script NEVER calls an image API. The agent generates the images with its
own image tool, then registers each file with record_imagegen_result.py.

Usage:
  python generate_pet_images.py --run-dir DIR [--job <job-id>] [--json]
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petlib as P  # noqa: E402


def build_plan(run_dir: Path) -> dict:
    manifest = P.read_json(run_dir / "imagegen-jobs.json")
    if not manifest:
        return {"ok": False, "error": f"no manifest at {run_dir}"}
    jobs = manifest["jobs"]
    done = {j["id"] for j in jobs if j.get("status") in ("done", "derived")}

    plan = []
    for job in jobs:
        if job.get("status") not in ("pending",):
            continue
        refs = []
        missing_refs = []
        for ref in job.get("references", []):
            rel = Path(ref)
            (refs if (run_dir / rel).exists() else missing_refs).append(str(rel))
        blocked_by = [d for d in job.get("depends_on", []) if d not in done]
        prompt_path = job.get("repair_prompt_path") or job["prompt_path"]
        entry = {
            "job": job["id"],
            "kind": job["kind"],
            "row": job.get("row_name"),
            "frames": job["frames"],
            "attempt": job.get("attempt", 1),
            "prompt": prompt_path,
            "prompt_exists": (run_dir / prompt_path).exists(),
            "references": refs,
            "missing_references": missing_refs,
            "output_path": job["output_path"],
            "record_cmd": (f"python3 record_imagegen_result.py --run-dir {run_dir} "
                           f"--job {job['id']} --image <generated-file>"),
            "blocked_by": blocked_by,
            "ready": not blocked_by and not missing_refs,
        }
        if job.get("repair_issues"):
            entry["repair_issues"] = job["repair_issues"]
        if job.get("mirror_derivable_from") and job["mirror_derivable_from"] in done:
            entry["mirror_option"] = (
                "if the character is mirror-safe, skip generation and run: "
                f"python3 derive_running_left_from_running_right.py --run-dir {run_dir} --confirm-symmetric")
        plan.append(entry)

    ready = [p for p in plan if p["ready"]]
    blocked = [p for p in plan if not p["ready"]]
    return {
        "ok": True,
        "run_dir": str(run_dir),
        "chroma_key": manifest.get("chroma_key"),
        "generator_contract": {
            "image_api": "not called by scripts - use the agent image tool",
            "output": "save generated image to a local file, then run record_cmd",
            "grounding": "always pass references (base + row guide) to the image tool",
            "never_render": ["grid lines", "frame numbers", "text", "borders", "shadows", "effects"],
        },
        "done_jobs": sorted(done),
        "ready_jobs": [p["job"] for p in ready],
        "blocked_jobs": [p["job"] for p in blocked],
        "plan": plan,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Show pending image generation jobs")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--job", default=None, help="show only one job")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    run_dir = Path(args.run_dir).expanduser().resolve()
    plan = build_plan(run_dir)
    if not plan.get("ok"):
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 1
    if args.job:
        selected = [p for p in plan["plan"] if p["job"] == args.job]
        if not selected:
            print(json.dumps({"ok": False, "error": f"job {args.job} is not pending",
                              "pending": plan["ready_jobs"] + plan["blocked_jobs"]},
                             ensure_ascii=False, indent=2))
            return 1
        plan["plan"] = selected
        plan["ready_jobs"] = [p["job"] for p in selected if p["ready"]]
        plan["blocked_jobs"] = [p["job"] for p in selected if not p["ready"]]

    if args.json:
        print(json.dumps(plan, ensure_ascii=False, indent=2))
        return 0

    print(f"run: {plan['run_dir']}  chroma_key: {plan['chroma_key']}")
    print(f"done: {', '.join(plan['done_jobs']) or '-'}")
    print(f"ready to generate ({len(plan['ready_jobs'])}): {', '.join(plan['ready_jobs']) or '-'}")
    if plan["blocked_jobs"]:
        print(f"blocked ({len(plan['blocked_jobs'])}): {', '.join(plan['blocked_jobs'])}")
    for entry in plan["plan"]:
        status = "READY" if entry["ready"] else f"BLOCKED by {entry['blocked_by'] or entry['missing_references']}"
        print(f"\n[{status}] {entry['job']}  (attempt {entry['attempt']}, {entry['frames']} frame(s))")
        print(f"  prompt    : {entry['prompt']}" + ("" if entry["prompt_exists"] else "  (MISSING)"))
        print(f"  references: {', '.join(entry['references']) or '-'}")
        print(f"  record    : {entry['record_cmd']}")
        if entry.get("repair_issues"):
            print("  repair    : " + "; ".join(entry["repair_issues"][:4]))
        if entry.get("mirror_option"):
            print("  mirror    : " + entry["mirror_option"])
    if plan["blocked_jobs"]:
        print("\nnote: row jobs need `base` recorded first (dependency).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

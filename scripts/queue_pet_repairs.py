#!/usr/bin/env python3
"""Turn QA failures into re-generation jobs with an appended repair prompt.

For every row that failed inspection (inspect_frames.py) or atlas validation
(validate_atlas.py) this script:
  - archives the old strip to imagegen/history/
  - drops the decoded frames of that row (atlas becomes stale on purpose)
  - bumps job.attempt, resets job.status to "pending"
  - writes prompts/<job>.repair<attempt>.md with the concrete defects

Usage:
  python queue_pet_repairs.py --run-dir DIR [--note "extra guidance"]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petlib as P  # noqa: E402


def collect_failures(run_dir: Path) -> dict:
    failures: dict[str, list[str]] = {}
    for name in ("inspection_report.json", "qa_report.json"):
        report = P.read_json(run_dir / name)
        if not report:
            continue
        for row in report.get("rows", []):
            issues = list(row.get("issues") or [])
            if row.get("status") == "failed" or row.get("row") in report.get("failed_rows", []):
                key = row["row"]
                failures.setdefault(key, [])
                for issue in issues:
                    if issue not in failures[key]:
                        failures[key].append(issue)
                if not failures[key]:
                    failures[key].append(f"failed in {name}")
    return failures


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Queue repair jobs for failed rows")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--note", default="", help="extra guidance appended to every repair prompt")
    args = ap.parse_args(argv)

    run_dir = Path(args.run_dir).expanduser().resolve()
    manifest_path = run_dir / "imagegen-jobs.json"
    manifest = P.read_json(manifest_path)
    if not manifest:
        print(json.dumps({"ok": False, "error": f"no manifest at {run_dir}"}, ensure_ascii=False))
        return 1

    failures = collect_failures(run_dir)
    if not failures:
        print(json.dumps({"ok": True, "queued": [],
                          "message": "no failed rows - nothing to repair"}, ensure_ascii=False, indent=2))
        return 0

    queued = []
    history = manifest.setdefault("repair_history", [])
    frames_meta_path = P.frames_meta_path(run_dir)
    meta_all = P.read_json(frames_meta_path, {"rows": {}}) or {"rows": {}}

    for row_name, issues in failures.items():
        row = P.ROW_BY_NAME.get(row_name)
        if row is None:
            continue
        jid = P.job_id_for_row(row)
        job = next((j for j in manifest["jobs"] if j["id"] == jid), None)
        if job is None:
            continue

        out_path = run_dir / job["output_path"]
        if out_path.exists():
            hist = run_dir / "imagegen" / "history"
            hist.mkdir(parents=True, exist_ok=True)
            archived = hist / f"{jid}.attempt{job.get('attempt', 1)}{out_path.suffix}"
            shutil.move(str(out_path), str(archived))
        else:
            archived = None

        decoded_row = run_dir / "decoded" / "frames" / row_name
        if decoded_row.exists():
            shutil.rmtree(decoded_row)
        meta_all.get("rows", {}).pop(row_name, None)

        job["attempt"] = int(job.get("attempt", 1)) + 1
        job["status"] = "pending"
        job["result"] = None
        job.pop("extracted_sha256", None)

        original_prompt = ""
        base_prompt_path = run_dir / job["prompt_path"]
        if base_prompt_path.exists():
            original_prompt = base_prompt_path.read_text(encoding="utf-8")
        repair_path = run_dir / "prompts" / f"{jid}.repair{job['attempt']}.md"
        repair_lines = [
            f"<!-- repair attempt {job['attempt']} for {jid} -->",
            "",
            "【本次是修复重生成：上一版未通过 QA】",
            "必须修正以下问题：",
        ]
        repair_lines += [f"- {issue}" for issue in issues]
        if any("aspect" in i for i in issues):
            repair_lines.append(
                "- 画幅太窄/太方导致帧被压扁：请使用横向长条画幅（宽高比约 "
                f"{row['frames']}*192:208 ≈ {row['frames'] * P.CELL_W / P.CELL_H:.2f}:1），"
                "每帧仍保持 192:208 的单帧比例")
        if any(k in issue for issue in issues for k in ("layout", "spread evenly", "boundary", "boundaries")):
            repair_lines.append(
                f"- 帧排布不合格：把 {row['frames']} 帧从左到右等距排满整幅画幅的宽度"
                f"（每帧占 1/{row['frames']} 宽度并水平居中），帧与帧之间留出纯色空隙，"
                "不要挤在画面中间，不要重叠、不要跨格")
        if any("chroma" in i or "key" in i or "opaque" in i for i in issues):
            repair_lines.append(
                f"- 背景必须是纯色 {manifest.get('chroma_key', P.CHROMA_DEFAULT)}，"
                "角色本体不要使用该颜色，边缘不要带杂色描边")
        if any("specks" in i or "isolated" in i for i in issues):
            repair_lines.append("- 去掉所有与角色不相连的碎点、碎屑、漂浮粒子")
        if any("border" in i or "empty" in i or "frame" in i for i in issues):
            repair_lines.append("- 每一帧都必须在自己的格子里完整显示，不能被裁切，也不能缺帧")
        if args.note:
            repair_lines += ["", f"【额外说明】{args.note}"]
        repair_lines += ["", "---", "", original_prompt]
        repair_path.write_text("\n".join(repair_lines), encoding="utf-8")

        job["repair_prompt_path"] = str(repair_path.relative_to(run_dir))
        job["repair_issues"] = issues
        history.append({
            "job": jid,
            "attempt": job["attempt"],
            "issues": issues,
            "archived_output": str(archived.relative_to(run_dir)) if archived else None,
            "queued_at": P.now_iso(),
        })
        queued.append({
            "job": jid,
            "row": row_name,
            "attempt": job["attempt"],
            "prompt": job["repair_prompt_path"],
            "issues": issues,
        })

    P.write_json(frames_meta_path, meta_all)
    P.write_json(manifest_path, manifest)

    print(json.dumps({
        "ok": True,
        "queued": queued,
        "next": [
            "regenerate each queued job with the repair prompt",
            "record with record_imagegen_result.py --job <id> --image <file>",
            "extract_strip_frames.py --run-dir ... --row <name> --force",
            "finalize_pet_run.py --run-dir ...",
        ],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

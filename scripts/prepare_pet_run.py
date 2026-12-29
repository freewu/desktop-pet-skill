#!/usr/bin/env python3
"""Initialise a hatch-pet run: request, config, job manifest, guides, prompts.

Usage:
  python prepare_pet_run.py --name sprout --description "..." [--reference ref.png]
                            [--out <runs-dir>] [--chroma-key "#00FF00"] [--force]
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petlib as P  # noqa: E402

LOOPING_ROWS = {"idle", "running-right", "running-left", "waiting", "running", "review"}


def build_common_block(name, description, chroma_hex, reference, base_ref_note):
    lines = [
        f"角色名: {name}",
        f"角色描述: {description}",
        "",
        "【风格硬约束】",
    ]
    lines += [f"- {rule}" for rule in P.STYLE_RULES]
    lines += [
        "",
        f"【背景】纯色 chroma key 背景: {chroma_hex}（除角色本体外所有像素都必须是该颜色，"
        "不要渐变、不要噪点、不要地面、不要投影）",
    ]
    if reference:
        lines += ["", f"【用户参考图】{reference}（仅作造型/配色参考，不要照抄构图与背景）"]
    if base_ref_note:
        lines += ["", base_ref_note]
    return "\n".join(lines)


def prompt_base(name, description, chroma_hex, reference):
    lines = [
        f"# Job: base - canonical character sheet for `{name}`",
        "",
        "生成【一张】基准角色图：单角色、全身、正面 3/4 微侧、自然站立（待机姿态）。",
        "这张图会作为后续所有动画行的 canonical 设计参考，造型/配色/比例/道具必须一次定死。",
        "建议构图：角色居中，占画面高度约 75%，四周留出纯色背景余量；画幅接近 1:1（例如 1024x1024）。",
        "不要任何文字、标注、边框、多视角拼接、道具摆放。",
        "",
        build_common_block(name, description, chroma_hex, reference, ""),
    ]
    return "\n".join(lines)


def prompt_row(row, name, description, chroma_hex, reference, guide_rel, base_rel):
    frames = row["frames"]
    row_name = row["name"]
    looping = row_name in LOOPING_ROWS
    running = row_name in ("running-right", "running-left")
    poses = row.get("poses") or []
    base_note = (
        f"【基准角色锚点】必须严格复刻 {base_rel} 里的角色设计（轮廓、配色、比例、道具），"
        "不要重新设计角色。"
    )
    lines = [
        f"# Job: {P.job_id_for_row(row)} - `{row['name']}` strip ({frames} frames)",
        "",
        f"生成【一条横向 sprite strip】：从左到右正好 {frames} 帧，等宽分格，线性时间顺序，"
        f"对应动作 `{row['name']}`。",
        f"动作含义: {row['description']}",
        "",
        f"【分格参考】{guide_rel} 只告诉你每一帧的位置、数量和地面基线；"
        "最终图像里【绝对不要画出分格线、边框、数字、地面线或任何文字】。",
        f"【输出画幅】横向宽幅图（宽高比约 3:1，例如 3072x1024；若工具支持更宽，则按每帧 192:208 的比例排布）。"
        f"把 {frames} 帧从左到右等距排满整幅画幅的宽度（每帧占 1/{frames} 宽度并水平居中），垂直居中，"
        "每帧角色高度约占画幅高度的 55%-65%，帧与帧之间留出纯色空隙；"
        "不得重叠、不得跨格、不得缩小后挤在画面中间或只占一部分宽度。",
        "",
        "【动画要求】",
        f"- 每帧角色大小、机位、配色完全一致；只允许肢体/表情/位置按动作变化",
        f"- 第 1 帧与最后一帧{'必须能无缝衔接（循环）' if looping else '为动作的起止（一次性动作，回到近似待机姿态）'}",
        "- 帧与帧之间是连续动作的分解，不要每帧都是完全不同的姿势",
    ]
    if running:
        lines += [
            f"- 奔跑是完整 8 帧步态循环：双腿必须明显交替前后迈出，膝盖弯曲，抬起的脚真实离地；"
            "第 1-4 帧与第 5-8 帧左右腿/手臂互换；相邻帧的腿脚位置必须明显不同",
            "- 支撑脚落在同一地面基线，另一只脚抬离地面；允许身体随步伐轻微上下起伏，但角色大小/机位不变",
            "- 严禁双脚并拢钉死原地、双腿不分开、只平移不迈腿、或只摆手臂不迈步的滑行跑",
        ]
    else:
        lines.append("- 角色脚底/支撑点保持在同一地面基线上（跳跃行允许整帧上下位移）")
    lines += [
        "- 所有帧都只能有一个角色，不能缺帧、不能多帧、不能合并格子",
    ]
    if poses:
        lines += ["", f"【逐帧姿势（{frames} 帧必须按此顺序变化，不可省略或重复）】"]
        for i, pose in enumerate(poses, 1):
            lines.append(f"第 {i} 帧：{pose}")
        lines += [
            "",
            "【动作优先】角色描述里的站姿/朝向/手部姿态（如“正面站立”“双手自然垂放”）只用于基准图与待机行；"
            "本行必须以上面的动作和逐帧姿势为准，改变身体朝向与四肢，不要照搬站姿。",
        ]
    lines += [
        "",
        build_common_block(name, description, chroma_hex, reference, base_note),
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Prepare a hatch-pet generation run")
    ap.add_argument("--name", required=True, help="pet name (slug or display name)")
    ap.add_argument("--description", default="", help="character description")
    ap.add_argument("--reference", default=None, help="optional reference image path")
    ap.add_argument("--display-name", default=None, help="display name shown in the client")
    ap.add_argument("--out", default=None, help="runs root dir (default ~/.hatch-pet/runs)")
    ap.add_argument("--chroma-key", default=None, help="override chroma key hex, e.g. #FF00FF")
    ap.add_argument("--force", action="store_true", help="reuse/recreate an existing run dir")
    args = ap.parse_args(argv)

    name = args.name.strip()
    slug = P.slugify(name)
    display_name = args.display_name or name
    description = args.description.strip() or f"A cute stylized coding companion named {display_name}."
    run_root = Path(args.out).expanduser() if args.out else P.default_run_root()
    run_dir = run_root / slug

    if run_dir.exists():
        if not args.force:
            print(json.dumps({
                "ok": False,
                "error": f"run dir already exists: {run_dir} (use --force to recreate)",
            }, ensure_ascii=False, indent=2))
            return 1
        shutil.rmtree(run_dir)

    P.ensure_run_dirs(run_dir)

    reference = None
    if args.reference:
        ref_src = Path(args.reference).expanduser().resolve()
        if not ref_src.exists():
            print(json.dumps({"ok": False, "error": f"reference not found: {ref_src}"}, ensure_ascii=False))
            return 1
        ref_dst = run_dir / ("reference" + ref_src.suffix.lower())
        shutil.copyfile(ref_src, ref_dst)
        reference = ref_dst.name

    chroma_hex = P.choose_chroma_key(description, args.chroma_key)

    request = {
        "name": name,
        "displayName": display_name,
        "id": slug,
        "description": description,
        "reference": reference,
        "chroma_key": chroma_hex,
        "created_at": P.now_iso(),
    }
    P.write_json(run_dir / "pet_request.json", request)

    P.build_layout_guide(run_dir / "layout_guide.png", chroma_hex)

    jobs = []
    base_job = {
        "id": "base",
        "kind": "base",
        "row_index": None,
        "row_name": None,
        "frames": 1,
        "depends_on": [],
        "references": ["layout_guide.png"] + ([reference] if reference else []),
        "prompt_path": "prompts/base.md",
        "output_path": "imagegen/base.png",
        "status": "pending",
        "attempt": 1,
        "result": None,
    }
    jobs.append(base_job)
    (run_dir / "prompts" / "base.md").write_text(
        prompt_base(name, description, chroma_hex, reference), encoding="utf-8")

    for row in P.ROWS_SPEC:
        jid = P.job_id_for_row(row)
        guide_rel = f"guides/{jid}.png"
        P.build_row_guide(run_dir / guide_rel, row, chroma_hex)
        jobs.append({
            "id": jid,
            "kind": "row",
            "row_index": row["index"],
            "row_name": row["name"],
            "frames": row["frames"],
            "depends_on": ["base"],
            "references": [guide_rel, "layout_guide.png", "imagegen/base.png"]
            + ([reference] if reference else []),
            "prompt_path": f"prompts/{jid}.md",
            "output_path": f"imagegen/{jid}.png",
            "status": "pending",
            "attempt": 1,
            "result": None,
            "mirror_derivable_from": "row-01-running-right" if row["name"] == "running-left" else None,
        })
        (run_dir / "prompts" / f"{jid}.md").write_text(
            prompt_row(row, name, description, chroma_hex, reference, guide_rel, "imagegen/base.png"),
            encoding="utf-8")

    manifest = {
        "run_id": slug,
        "name": name,
        "display_name": display_name,
        "chroma_key": chroma_hex,
        "created_at": P.now_iso(),
        "jobs": jobs,
    }
    P.write_json(run_dir / "imagegen-jobs.json", manifest)

    config = {
        "run_dir": str(run_dir),
        "contract": {
            "cell": [P.CELL_W, P.CELL_H],
            "cols": P.COLS,
            "rows": P.ROWS,
            "atlas": [P.ATLAS_W, P.ATLAS_H],
            "format": P.ATLAS_FORMAT,
        },
        "rows": P.ROWS_SPEC,
        "chroma_key": chroma_hex,
    }
    P.write_json(run_dir / "run_config.json", config)

    print(json.dumps({
        "ok": True,
        "run_dir": str(run_dir),
        "chroma_key": chroma_hex,
        "jobs": [j["id"] for j in jobs],
        "next": "generate base first, record it, then generate the row strips (parallel ok)",
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

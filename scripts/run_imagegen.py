#!/usr/bin/env python3
"""Generate pending pet jobs through an existing image generator and record them.

This helper drives one of three backends and then registers each output with
`record_imagegen_result.py`:

  * openai (default) - the `relay-imagegen` CLI, which reads credentials from a
    project config file, the Codex config/auth, or cc-switch (no env vars).
  * volcengine - Volcengine Ark Seedream/SeedEdit via `volc_imagegen.py`,
    configured with `image_config.py set --provider volcengine`.
  * aliyun - Alibaba Cloud Model Studio / DashScope via `aliyun_imagegen.py`
    (千问 Qwen-Image and 万象 Wan models), configured with
    `image_config.py set --provider aliyun`.

The backend is chosen by the config written by `image_config.py set`
(`"provider": "openai" | "volcengine" | "aliyun"`; inferred from the base_url otherwise).

If you already have another image tool in the harness, skip this script: save
the image and call `record_imagegen_result.py` yourself.

Usage:
  python run_imagegen.py --run-dir DIR [--job base|row-00-idle|--jobs a,b,c]
      [--include-mirror] [--config path/to/config.json | --from-codex | --from-ccswitch]
      [--relay-script PATH] [--model NAME] [--size WxH] [--base-size WxH]
      [--quality high] [--timeout 600] [--no-guides] [--dry-run]

Provider notes:
  * openai: row strips default to height 1024, base 1024x1024.
  * volcengine: row strips default to up to 3600x1280 (Seedream min edge
    1280, max edge 4096, ratio <= 3:1 and area <= 4624220 px), base
    1280x1280.
  * aliyun: sizes follow each model's documented limits (see aliyun_sizes):
      - qwen-image-* / wan2.7-*: base 1024x1024, row 3072x1024
      - wan2.5/2.6: base 1280x1280, row 2400x800 (area in 1280^2..1440^2)
      - wan2.2/2.1/wanx-*: base 1024x1024, row 1440x512 (side 512..1440)
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import petlib as P  # noqa: E402
import image_config as IC  # noqa: E402

HERE = Path(__file__).resolve().parent


def find_relay_script(explicit: str | None) -> Path | None:
    if explicit:
        p = Path(explicit).expanduser().resolve()
        return p if p.exists() else None
    cands = []
    env = os.environ.get("HATCH_PET_RELAY_IMAGEGEN")
    if env:
        cands.append(Path(env).expanduser())
    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    cands.append(codex_home / "skills" / "relay-imagegen" / "scripts" / "relay_imagegen.py")
    cands.append(Path.home() / ".codex" / "skills" / "relay-imagegen" / "scripts" / "relay_imagegen.py")
    for c in cands:
        if c.exists():
            return c.resolve()
    return None


def default_hatch_config() -> Path | None:
    """Config written by `image_config.py set` (or pointed to by env)."""
    env = os.environ.get("HATCH_PET_IMAGEGEN_CONFIG")
    if env:
        p = Path(env).expanduser()
        return p if p.exists() else None
    root = Path(os.environ.get("HATCH_PET_HOME", Path.home() / ".hatch-pet"))
    p = root / "image-config.json"
    return p if p.exists() else None


def row_canvas_size(frames: int, height: int = 1024, min_w: int = 1024, max_w: int = 3840,
                    max_area: int | None = None) -> str:
    """Aspect-correct canvas for `frames` frames, clamped to the 3:1 tool limit."""
    if max_area:
        max_w = min(max_w, (max_area // height // 16) * 16)
    raw_w = frames * P.CELL_W / P.CELL_H * height
    w = int(raw_w // 16) * 16
    w = max(min_w, min(w, 3 * height, max_w))
    return f"{w}x{height}"


VOLC_ROW_HEIGHT = 1280
VOLC_ROW_MIN_W = 1280
VOLC_ROW_MAX_W = 3840
VOLC_MAX_AREA = 4624220  # Ark Seedream rejects requests with area above this (e.g. 3840x1280)
VOLC_BASE_SIZE = "1280x1280"
OPENAI_BASE_SIZE = "1024x1024"
ALIYUN_BASE_SIZE = "1024x1024"


def aliyun_sizes(model: str | None) -> tuple[str, str]:
    """(base, row) default canvas sizes honoring DashScope per-model limits."""
    m = (model or "").lower()
    if m.startswith(("wan2.6", "wan2.5")):
        # total pixels 1280*1280..1440*1440, aspect <= 4:1 -> 2400x800 is 3:1
        return "1280x1280", "2400x800"
    if m.startswith(("wan2.2", "wan2.1", "wanx")):
        # edge length 512..1440 -> widest 3:1-ish canvas is 1440x512
        return "1024x1024", "1440x512"
    # qwen-image-* (512^2..2048^2, ratio <= 8:1) and wan2.7 (768^2..4096^2)
    return ALIYUN_BASE_SIZE, "3072x1024"


def detect_provider(args) -> tuple[str, dict | None, str | None]:
    """Return (provider, normalized cfg, cfg path) for the resolved config file."""
    if not args.config or args.from_codex or args.from_ccswitch:
        return "openai", None, None
    try:
        cfg, _src, cfg_path, _warn = IC.discover(args.config)
    except Exception:
        return "openai", None, None
    if not cfg:
        return "openai", None, None
    provider = cfg.get("provider") or "openai"
    if provider not in ("openai", "volcengine", "aliyun"):
        provider = "openai"
    return provider, cfg, cfg_path


def build_relay_args(args, cfg_flags) -> list[str]:
    out = []
    if args.config:
        out += ["--config", args.config]
    if args.from_codex:
        out.append("--from-codex")
    if args.from_ccswitch:
        out.append("--from-ccswitch")
    if args.no_codex:
        out.append("--no-codex")
    if args.no_ccswitch:
        out.append("--no-ccswitch")
    if args.ccswitch_db:
        out += ["--ccswitch-db", args.ccswitch_db]
    if args.codex_config:
        out += ["--codex-config", args.codex_config]
    if args.codex_auth:
        out += ["--codex-auth", args.codex_auth]
    if args.model:
        out += ["--model", args.model]
    return out + cfg_flags


def choose_images(run_dir: Path, job: dict, args) -> list[Path]:
    if job["kind"] == "base":
        refs = [run_dir / r for r in job.get("references", [])
                if r not in ("layout_guide.png",) and not r.startswith("guides/")]
        return [r for r in refs if r.exists() and r.is_file()]
    imgs = []
    base = run_dir / "imagegen" / "base.png"
    if base.exists():
        imgs.append(base)
    if not args.no_guides:
        for r in job.get("references", []):
            if r.startswith("guides/"):
                p = run_dir / r
                if p.exists():
                    imgs.append(p)
    if args.with_user_ref:
        refs = [run_dir / r for r in job.get("references", [])
                if not r.startswith("guides/") and r not in ("layout_guide.png", "imagegen/base.png")]
        imgs += [r for r in refs if r.exists() and r.is_file()]
    return imgs


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Drive relay-imagegen for hatch-pet jobs")
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--job", action="append", default=[], help="job id to generate (repeatable)")
    ap.add_argument("--jobs", default=None, help="comma-separated job ids")
    ap.add_argument("--include-mirror", action="store_true",
                    help="also generate rows that are normally mirrored (running-left)")
    ap.add_argument("--relay-script", default=None)
    ap.add_argument("--config", default=None, help="relay-imagegen config json (project config file)")
    ap.add_argument("--from-codex", action="store_true")
    ap.add_argument("--from-ccswitch", action="store_true")
    ap.add_argument("--no-codex", action="store_true")
    ap.add_argument("--no-ccswitch", action="store_true")
    ap.add_argument("--codex-config", default=None)
    ap.add_argument("--codex-auth", default=None)
    ap.add_argument("--ccswitch-db", default=None)
    ap.add_argument("--model", default=None)
    ap.add_argument("--size", default=None, help="override output size for row strips, e.g. 3072x1024")
    ap.add_argument("--base-size", default=None, help="base image size (default 1024x1024 openai/aliyun / 1280x1280 volcengine)")
    ap.add_argument("--quality", default="high")
    ap.add_argument("--timeout", type=int, default=600)
    ap.add_argument("--no-guides", action="store_true", help="do not pass guides/<job>.png as a reference image")
    ap.add_argument("--with-user-ref", action="store_true", help="also pass the user reference image to row jobs")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)

    # default to the config written by `image_config.py set` unless an explicit source was chosen
    if not (args.config or args.from_codex or args.from_ccswitch):
        implicit = default_hatch_config()
        if implicit is not None:
            args.config = str(implicit)

    run_dir = Path(args.run_dir).expanduser().resolve()
    manifest = P.read_json(run_dir / "imagegen-jobs.json")
    if not manifest:
        print(json.dumps({"ok": False, "error": f"no manifest at {run_dir}"}, ensure_ascii=False))
        return 1

    provider, pcfg, pcfg_path = detect_provider(args)
    relay = None
    volc_script = HERE / "volc_imagegen.py"
    aliyun_script = HERE / "aliyun_imagegen.py"
    if provider == "volcengine":
        if not volc_script.exists():
            print(json.dumps({"ok": False, "error": f"volc_imagegen.py missing: {volc_script}"},
                             ensure_ascii=False, indent=2))
            return 1
    elif provider == "aliyun":
        if not aliyun_script.exists():
            print(json.dumps({"ok": False, "error": f"aliyun_imagegen.py missing: {aliyun_script}"},
                             ensure_ascii=False, indent=2))
            return 1
    else:
        relay = find_relay_script(args.relay_script)
        if relay is None and not args.dry_run:
            print(json.dumps({
                "ok": False,
                "error": "relay-imagegen CLI not found (pass --relay-script PATH or set "
                         "HATCH_PET_RELAY_IMAGEGEN). Alternatively generate the images with your own "
                         "image tool and call record_imagegen_result.py for each job.",
            }, ensure_ascii=False, indent=2))
            return 1

    wanted = set(args.job)
    if args.jobs:
        wanted |= {s.strip() for s in args.jobs.split(",") if s.strip()}
    jobs = manifest["jobs"]
    if wanted:
        unknown = sorted(w for w in wanted if w not in {j["id"] for j in jobs})
        if unknown:
            print(json.dumps({"ok": False, "error": f"unknown jobs: {unknown}"}, ensure_ascii=False))
            return 1
        selected = [j for j in jobs if j["id"] in wanted]
    else:
        selected = [j for j in jobs if j.get("status") == "pending"]
    if not args.include_mirror:
        selected = [j for j in selected
                    if not (j.get("mirror_derivable_from") and not wanted)]

    # base always first, rows in manifest order
    selected.sort(key=lambda j: (0 if j["kind"] == "base" else 1, j["row_index"] or 0))

    raw_dir = run_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    results = []
    ok_all = True

    for job in selected:
        jid = job["id"]
        prompt_path = run_dir / (job.get("repair_prompt_path") or job["prompt_path"])
        if not prompt_path.exists():
            results.append({"job": jid, "ok": False, "error": f"prompt missing: {prompt_path}"})
            ok_all = False
            continue

        aliyun_model = args.model or (pcfg or {}).get("model") or (pcfg or {}).get("edit_model")
        aliyun_base_default, aliyun_row_default = aliyun_sizes(aliyun_model)
        if job["kind"] == "base":
            if provider == "volcengine":
                default_base = VOLC_BASE_SIZE
            elif provider == "aliyun":
                default_base = aliyun_base_default
            else:
                default_base = OPENAI_BASE_SIZE
            size = args.size or args.base_size or default_base
        else:
            if not (run_dir / "imagegen" / "base.png").exists() and not args.dry_run:
                results.append({"job": jid, "ok": False,
                                "error": "imagegen/base.png missing - generate and record the base job first"})
                ok_all = False
                continue
            if provider == "volcengine":
                size = args.size or row_canvas_size(job["frames"], height=VOLC_ROW_HEIGHT,
                                                    min_w=VOLC_ROW_MIN_W, max_w=VOLC_ROW_MAX_W,
                                                    max_area=VOLC_MAX_AREA)
            elif provider == "aliyun":
                size = args.size or aliyun_row_default
            else:
                size = args.size or row_canvas_size(job["frames"])

        images = choose_images(run_dir, job, args)
        mode = "edit" if images else "generate"
        out_path = raw_dir / f"{jid}.png"
        if provider == "volcengine":
            note = "volc-imagegen"
        elif provider == "aliyun":
            note = "aliyun-imagegen"
        else:
            note = "relay-imagegen"
        if provider == "volcengine":
            cfg_path_for_volc = str(pcfg_path or args.config)
            gen_cmd = [
                sys.executable, str(volc_script), "generate",
                "--config", cfg_path_for_volc,
                "--prompt-file", str(prompt_path),
                "--size", size,
                "--out", str(out_path),
                "--timeout", str(args.timeout),
            ]
            if args.model:
                gen_cmd += ["--model", args.model, "--edit-model", args.model]
            for img in images:
                gen_cmd += ["--image", str(img)]
        elif provider == "aliyun":
            gen_cmd = [
                sys.executable, str(aliyun_script), "generate",
                "--config", str(pcfg_path or args.config),
                "--prompt-file", str(prompt_path),
                "--size", size,
                "--out", str(out_path),
                "--timeout", str(args.timeout),
            ]
            if args.model:
                gen_cmd += ["--model", args.model]
            for img in images:
                gen_cmd += ["--image", str(img)]
        else:
            gen_cmd = [
                sys.executable, str(relay), mode,
                "--prompt-file", str(prompt_path),
                "--size", size,
                "--quality", args.quality,
                "--out", str(out_path),
                "--name", jid,
                "--timeout", str(args.timeout),
                "--force",
                *build_relay_args(args, []),
            ]
            for img in images:
                gen_cmd += ["--image", str(img)]
        record_cmd = [
            sys.executable, str(HERE / "record_imagegen_result.py"),
            "--run-dir", str(run_dir), "--job", jid,
            "--image", str(out_path), "--note", note,
        ]

        entry = {"job": jid, "provider": provider, "mode": mode, "size": size,
                 "references": [str(p.relative_to(run_dir)) for p in images],
                 "out": str(out_path)}
        if job["kind"] == "row" and not (run_dir / "imagegen" / "base.png").exists():
            entry["base_pending"] = True
        if args.dry_run:
            if provider == "volcengine":
                entry["volc_cmd"] = gen_cmd
            elif provider == "aliyun":
                entry["aliyun_cmd"] = gen_cmd
            else:
                entry["relay_cmd"] = gen_cmd
            entry["cmd"] = gen_cmd
            entry["record_cmd"] = record_cmd
            results.append({**entry, "ok": True, "dry_run": True})
            continue

        proc = subprocess.run(gen_cmd, capture_output=True, text=True)
        if proc.returncode != 0:
            tail = ((proc.stderr or "") + "\n" + (proc.stdout or "")).strip().splitlines()[-12:]
            entry.update({"ok": False, "error": f"{note} failed",
                          "returncode": proc.returncode, "output_tail": tail})
            results.append(entry)
            ok_all = False
            continue

        rec = subprocess.run(record_cmd, capture_output=True, text=True)
        try:
            rec_json = json.loads(rec.stdout)
        except Exception:
            rec_json = {"raw_stdout": rec.stdout, "raw_stderr": rec.stderr}
        entry["record"] = rec_json
        if rec.returncode != 0 or not rec_json.get("ok"):
            entry.update({"ok": False, "error": "record_imagegen_result failed"})
            ok_all = False
        else:
            entry["ok"] = True
            entry["warnings"] = rec_json.get("warnings", [])
        results.append(entry)

    print(json.dumps({"ok": ok_all, "run_dir": str(run_dir), "dry_run": bool(args.dry_run),
                      "generated": len([r for r in results if r.get("ok")]),
                      "results": results}, ensure_ascii=False, indent=2))
    return 0 if ok_all else 1


if __name__ == "__main__":
    raise SystemExit(main())

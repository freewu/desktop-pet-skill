#!/usr/bin/env python3
"""Install / update `hatch-pet` as a skill for the current machine's agents.

Supported targets (skills directory layout):

  pi         ~/.pi/agent/skills/hatch-pet      (+ copies prompts/hatch-config.md
                                                 into ~/.pi/agent/prompts/)
  workbuddy  ~/.workbuddy/skills/hatch-pet     (Tencent WorkBuddy user skills dir)
  codebuddy  ~/.codebuddy/skills/hatch-pet
  agents     ~/.agents/skills/hatch-pet        (generic Agent Skills clients)

Usage:
  python3 scripts/install_skill.py                     # auto-detect targets
  python3 scripts/install_skill.py --target workbuddy
  python3 scripts/install_skill.py --target all
  python3 scripts/install_skill.py --target pi --mode link
  python3 scripts/install_skill.py --target workbuddy --mode clone
  python3 scripts/install_skill.py --dest /custom/dir  # explicit destination
  python3 scripts/install_skill.py --dry-run
  python3 scripts/install_skill.py --check             # verify existing installs

Modes:
  copy   (default) copy this repo's skill files into the target (offline, idempotent)
  link   symlink / NTFS junction to this repo (edits take effect immediately)
  clone  git clone / git pull from the repo remote (needs network)

Notes:
  - WorkBuddy skills are loaded from ~/.workbuddy/skills/<name>/SKILL.md.
  - `--target auto` (default) installs to every client home found on the
    machine (~/.pi/agent, ~/.workbuddy, ~/.codebuddy, ~/.agents); if none is
    found it falls back to `pi`.
  - Never touches your run outputs or ~/.hatch-pet config.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REPO_ROOT = HERE.parent
SKILL_ID = "hatch-pet"
DEFAULT_REPO_URL = "https://github.com/freewu/desktop-pet-skill.git"
REQUIRED_SCRIPTS = (
    "prepare_pet_run.py",
    "record_imagegen_result.py",
    "run_imagegen.py",
    "extract_strip_frames.py",
    "inspect_frames.py",
    "compose_atlas.py",
    "validate_atlas.py",
    "package_custom_pet.py",
)
IGNORE_NAMES = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", ".mypy_cache"}
IGNORE_SUFFIXES = (".pyc", ".pyo")

# Target key -> (skills root template, extra actions)
TARGETS = {
    "pi": {
        "skills_dir": lambda home: home / ".pi" / "agent" / "skills",
        "detect": lambda home: (home / ".pi" / "agent").exists(),
        "prompt": lambda home: (
            REPO_ROOT / "prompts" / "hatch-config.md",
            home / ".pi" / "agent" / "prompts" / "hatch-config.md",
        ),
        "invoke": "Pi: /skill:hatch-pet (or just ask to generate a pet); /hatch-config to configure the image backend",
    },
    "workbuddy": {
        "skills_dir": lambda home: home / ".workbuddy" / "skills",
        "detect": lambda home: (home / ".workbuddy").exists(),
        "prompt": None,
        "invoke": "WorkBuddy: ask in chat (triggers on hatch a pet / generate pet / pet sprite sheet) or reference the hatch-pet skill; image generation uses built-in ImageGen/ImageEdit or the backend configured via `python3 scripts/hatch_config.py ...`",
    },
    "codebuddy": {
        "skills_dir": lambda home: home / ".codebuddy" / "skills",
        "detect": lambda home: (home / ".codebuddy").exists(),
        "prompt": None,
        "invoke": "CodeBuddy: ask the agent in chat to use the hatch-pet skill",
    },
    "agents": {
        "skills_dir": lambda home: home / ".agents" / "skills",
        "detect": lambda home: (home / ".agents").exists(),
        "prompt": None,
        "invoke": "Agent Skills client: have the agent load the hatch-pet skill",
    },
}
TARGET_ORDER = ("pi", "workbuddy", "codebuddy", "agents")


def _home() -> Path:
    return Path.home()


def detect_targets(home: Path) -> list[str]:
    found = [t for t in TARGET_ORDER if TARGETS[t]["detect"](home)]
    return found or ["pi"]


def resolve_targets(raw: list[str] | None, home: Path) -> list[str]:
    if not raw:
        raw = ["auto"]
    names: list[str] = []
    for item in raw:
        for part in str(item).split(","):
            part = part.strip().lower()
            if not part:
                continue
            if part == "auto":
                names.extend(detect_targets(home))
            elif part == "all":
                names.extend(TARGET_ORDER)
            elif part in TARGETS:
                names.append(part)
            else:
                raise SystemExit(f"unknown target '{part}' (choose: auto, all, {', '.join(TARGET_ORDER)})")
    seen: list[str] = []
    for n in names:
        if n not in seen:
            seen.append(n)
    return seen


def verify_source() -> list[str]:
    problems: list[str] = []
    if not (REPO_ROOT / "SKILL.md").is_file():
        problems.append(f"missing SKILL.md under {REPO_ROOT}")
    for name in REQUIRED_SCRIPTS:
        if not (HERE / name).is_file():
            problems.append(f"missing scripts/{name}")
    if not (REPO_ROOT / "prompts" / "hatch-config.md").is_file():
        problems.append("missing prompts/hatch-config.md")
    return problems


def verify_skill_dir(dest: Path) -> list[str]:
    problems: list[str] = []
    if not (dest / "SKILL.md").is_file():
        problems.append(f"{dest / 'SKILL.md'} not found")
    for name in REQUIRED_SCRIPTS:
        if not (dest / "scripts" / name).is_file():
            problems.append(f"{dest / 'scripts' / name} not found")
    return problems


def _is_link(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        if os.name == "nt":
            import stat

            st = os.lstat(path)
            # FILE_ATTRIBUTE_REPARSE_POINT -> junction / symlink
            return bool(getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400))
    except OSError:
        pass
    return False


def _link_points_to(path: Path, source: Path) -> bool:
    try:
        return path.resolve() == source.resolve()
    except OSError:
        return False


def _make_link(source: Path, dest: Path) -> None:
    dest.parent.mkdir(parents=True, exist_ok=True)
    if _is_link(dest) or dest.exists():
        if dest.is_dir() and not _is_link(dest):
            shutil.rmtree(dest)
        elif dest.is_file() or _is_link(dest):
            dest.unlink()
    try:
        os.symlink(source, dest, target_is_directory=True)
        return
    except (OSError, NotImplementedError):
        pass
    if os.name == "nt":
        proc = subprocess.run(
            ["cmd", "/c", "mklink", "/J", str(dest), str(source)],
            capture_output=True,
            text=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"mklink /J failed: {proc.stderr.strip() or proc.stdout.strip()}")
        return
    raise RuntimeError("symlink not supported; use --mode copy")


def _copy_ignore(_dir: str, names: list[str]) -> set[str]:
    return {n for n in names if n in IGNORE_NAMES or n.endswith(IGNORE_SUFFIXES)}


def install_copy(dest: Path, force: bool) -> str:
    if dest.exists() and _is_link(dest):
        if not _link_points_to(dest, REPO_ROOT):
            raise RuntimeError(f"{dest} is a link to another location; re-run with --force to replace")
        if not force:
            dest.unlink()
        else:
            dest.unlink()
    if dest.exists() and not dest.is_dir():
        raise RuntimeError(f"{dest} exists and is not a directory")
    if dest.exists() and (dest / ".git").is_dir() and not force:
        raise RuntimeError(
            f"{dest} is a git clone; use --mode clone (git pull) or --force to replace it"
        )
    if dest.exists():
        shutil.rmtree(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(REPO_ROOT, dest, ignore=_copy_ignore)
    return "copied"


def install_link(dest: Path) -> str:
    if dest.exists() or _is_link(dest):
        if _is_link(dest) and _link_points_to(dest, REPO_ROOT):
            return "linked (unchanged)"
        if dest.is_dir() and not _is_link(dest):
            raise RuntimeError(f"{dest} already exists as a real directory; remove it or use --mode copy/--force")
        if dest.exists() or _is_link(dest):
            dest.unlink()
    _make_link(REPO_ROOT, dest)
    return "linked"


def _git_remote() -> str:
    proc = subprocess.run(["git", "-C", str(REPO_ROOT), "remote", "get-url", "origin"], capture_output=True, text=True)
    url = (proc.stdout or "").strip()
    return url if proc.returncode == 0 and url else DEFAULT_REPO_URL


def install_clone(dest: Path, repo_url: str) -> str:
    if dest.exists():
        if (dest / ".git").exists():
            proc = subprocess.run(["git", "-C", str(dest), "pull", "--ff-only"], capture_output=True, text=True)
            if proc.returncode != 0:
                raise RuntimeError(f"git pull failed: {(proc.stderr or proc.stdout).strip()}")
            return "pulled"
        raise RuntimeError(f"{dest} exists and is not a git clone; remove it or use another --mode")
    dest.parent.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(["git", "clone", "--depth", "1", repo_url, str(dest)], capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"git clone failed: {(proc.stderr or proc.stdout).strip()}")
    return "cloned"


def install_pi_prompt(home: Path, dry_run: bool) -> str | None:
    src_dst = TARGETS["pi"]["prompt"](home)
    if not src_dst:
        return None
    src, dst = src_dst
    if not src.is_file():
        return None
    if dst.is_file() and dst.read_bytes() == src.read_bytes():
        return f"prompt already up to date: {dst}"
    if not dry_run:
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    return f"installed slash-command prompt: {dst}"


def check_python_deps() -> tuple[bool, str]:
    ok = sys.version_info >= (3, 11)
    ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    missing: list[str] = []
    for mod in ("PIL", "numpy"):
        try:
            __import__(mod)
        except Exception:
            missing.append("Pillow" if mod == "PIL" else "numpy")
    notes: list[str] = []
    if not ok:
        notes.append(f"Python {ver} (< 3.11) — recommended 3.11+")
    if missing:
        notes.append("missing Python packages: " + ", ".join(missing))
    if notes:
        return False, f"Python {ver}; " + "; ".join(notes)
    return True, f"Python {ver}; Pillow + numpy OK"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Install / update the hatch-pet skill for Pi Agent, WorkBuddy, CodeBuddy or generic Agent Skills clients.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    ap.add_argument("--target", action="append", default=None,
                    help="auto | all | pi | workbuddy | codebuddy | agents (repeatable / comma-separated)")
    ap.add_argument("--mode", choices=("copy", "link", "clone"), default="copy",
                    help="copy files (default), symlink/junction to this repo, or git clone/pull")
    ap.add_argument("--dest", default=None, help="explicit destination directory (overrides --target)")
    ap.add_argument("--repo-url", default=None, help="git remote for --mode clone")
    ap.add_argument("--force", action="store_true", help="replace an existing destination even if it is not ours")
    ap.add_argument("--no-pi-prompt", action="store_true", help="skip installing /hatch-config prompt into ~/.pi/agent/prompts")
    ap.add_argument("--dry-run", action="store_true", help="print actions without touching the filesystem")
    ap.add_argument("--check", action="store_true", help="only verify the installation(s)")
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args(argv)

    home = _home()
    problems = verify_source()
    results: list[dict] = []

    if args.dest:
        plan = [{"target": "custom", "dest": Path(args.dest).expanduser()}]
    else:
        targets = resolve_targets(args.target, home)
        plan = [
            {"target": t, "dest": TARGETS[t]["skills_dir"](home) / SKILL_ID}
            for t in targets
        ]

    repo_url = args.repo_url or _git_remote()
    failed = False

    for item in plan:
        target = item["target"]
        dest = item["dest"]
        entry: dict = {"target": target, "dest": str(dest), "mode": args.mode, "status": "ok"}
        try:
            if args.check:
                errs = verify_skill_dir(dest)
                if errs:
                    entry["status"] = "missing"
                    entry["problems"] = errs
                    failed = True
                else:
                    entry["action"] = "verified"
            elif args.dry_run:
                entry["action"] = f"would {args.mode}"
            else:
                if args.mode == "copy":
                    entry["action"] = install_copy(dest, args.force)
                elif args.mode == "link":
                    entry["action"] = install_link(dest)
                else:
                    entry["action"] = install_clone(dest, repo_url)
                errs = verify_skill_dir(dest)
                if errs:
                    entry["status"] = "error"
                    entry["problems"] = errs
                    failed = True
        except Exception as exc:  # noqa: BLE001
            entry["status"] = "error"
            entry["error"] = str(exc)
            failed = True
        entry["invoke"] = TARGETS[target]["invoke"] if target in TARGETS else ""
        results.append(entry)

    prompt_msg = None
    if not args.check and not args.dry_run and not args.dest and not args.no_pi_prompt:
        targets = [r["target"] for r in results]
        if "pi" in targets:
            try:
                prompt_msg = install_pi_prompt(home, args.dry_run)
            except Exception as exc:  # noqa: BLE001
                prompt_msg = f"warning: failed to install pi prompt: {exc}"

    deps_ok, deps_msg = check_python_deps()
    if problems:
        failed = True

    summary = {
        "ok": not failed,
        "source": str(REPO_ROOT),
        "results": results,
        "pi_prompt": prompt_msg,
        "python": {"ok": deps_ok, "detail": deps_msg},
        "source_problems": problems,
    }

    if args.json:
        print(json.dumps(summary, ensure_ascii=False, indent=2))
    else:
        if problems:
            print("[error] source repo is incomplete:")
            for p in problems:
                print(f"  - {p}")
        for r in results:
            label = r["target"]
            if r.get("error"):
                print(f"[error] {label}: {r['error']} ({r['dest']})")
            elif r.get("problems"):
                print(f"[{'missing' if r['status'] == 'missing' else 'error'}] {label}: {r['dest']}")
                for p in r["problems"]:
                    print(f"  - {p}")
            else:
                print(f"[ok] {label}: {r.get('action')} -> {r['dest']}")
                if r.get("invoke"):
                    print(f"     invoke: {r['invoke']}")
        if prompt_msg:
            print(f"[ok] {prompt_msg}")
        print(f"[{'ok' if deps_ok else 'warn'}] {deps_msg}")
        if not deps_ok:
            print("     fix: python3 -m pip install pillow numpy")
        if failed:
            print("Install did not fully succeed; see errors above.")
        else:
            print("Done. To update, re-run this script (copy re-copies, clone runs git pull, link is always live).")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

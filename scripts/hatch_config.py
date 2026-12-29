#!/usr/bin/env python3
"""`hatch-config` command: Pi slash-command friendly front-end for image_config.py.

Usage (key=value form or standard --flags):
  python hatch_config.py [show [--json]] [--config PATH]
  python hatch_config.py provider=volcengine model=doubao-seedream-4-0-250828 \\
      access_key=<ARK_KEY> [edit_model=NAME] [base_url=URL] [quality=high] [timeout=600]
  python hatch_config.py provider=openai model=gpt-image-2 access_key=<KEY> \\
      base_url=https://host/v1
  python hatch_config.py provider=aliyun model=qwen-image-3.0 \\
      access_key=<DASHSCOPE_API_KEY> [base_url=https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/api/v1]
  python hatch_config.py provider=aliyun model=wan2.5-t2i-preview access_key=<DASHSCOPE_API_KEY>
  python hatch_config.py test [--live] [--size WxH] [--out PATH] [--timeout 120] [--insecure]
  python hatch_config.py clear [--config PATH]

Notes:
  - Key aliases: access_key / api_key / key -> api_key (stored as "api_key").
  - Provider aliases: ark / volc / 火山 / 火山方舟 -> volcengine; relay / 中转 -> openai;
    aliyun / dashscope / bailian / 百炼 / 阿里云 / 通义 / qwen / 千问 / wan / 万象 / 万相 -> aliyun.
  - Model shorthands for aliyun: qwen -> qwen-image-3.0, wan -> wan2.7-image, wanx -> wan2.6-t2i.
  - `base_url` / `endpoint` -> base_url; `edit_model` -> edit_model.
  - `model` is only changed when explicitly provided; `access_key` is never printed raw.
  - With no arguments -> show. With key=value / set flags -> set.
  - `provider=... access_key=... test` -> set, then run the auth probe (non-live).
  - `--config PATH` or HATCH_PET_HOME selects a non-default config file.
"""
from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import image_config as IC  # noqa: E402

KEY_ALIASES = {
    "provider": "provider",
    "model": "model",
    "edit_model": "edit_model", "editmodel": "edit_model",
    "access_key": "api_key", "accesskey": "api_key",
    "api_key": "api_key", "apikey": "api_key", "key": "api_key",
    "base_url": "base_url", "baseurl": "base_url", "endpoint": "base_url", "url": "base_url",
    "quality": "quality",
    "timeout": "timeout",
}
SET_ORDER = ("provider", "api_key", "base_url", "model", "edit_model", "quality", "timeout")
SET_FLAGS = {
    "provider": "--provider",
    "api_key": "--api-key",
    "base_url": "--base-url",
    "model": "--model",
    "edit_model": "--edit-model",
    "quality": "--quality",
    "timeout": "--timeout",
}
PROVIDER_ALIASES = {
    "openai": "openai", "relay": "openai", "openai-compatible": "openai", "中转": "openai", "兼容中转": "openai",
    "volcengine": "volcengine", "volc": "volcengine", "ark": "volcengine",
    "seedream": "volcengine", "火山": "volcengine", "火山方舟": "volcengine",
    "aliyun": "aliyun", "ali": "aliyun", "dashscope": "aliyun", "bailian": "aliyun",
    "百炼": "aliyun", "阿里云": "aliyun", "阿里云百炼": "aliyun",
    "qwen": "aliyun", "千问": "aliyun", "通义": "aliyun", "通义千问": "aliyun",
    "wan": "aliyun", "万象": "aliyun", "万相": "aliyun",
}
COMMANDS = ("show", "set", "test", "clear")


def _provider_value(raw: str) -> str:
    return PROVIDER_ALIASES.get(raw.strip().lower(), raw.strip())


class UsageError(Exception):
    pass


def usage() -> str:
    return (__doc__ or "").strip()


def _norm(name: str) -> str:
    return name.strip().lower().replace("-", "_")


def _next_value(argv: list[str], i: int, flag: str) -> tuple[str, int]:
    if i + 1 >= len(argv):
        raise UsageError(f"{flag} 需要一个值")
    return argv[i + 1], i + 1


def parse(argv: list[str]) -> dict:
    cmd_hint = next((a for a in argv if a in COMMANDS and "=" not in a), None)
    cmd = None
    kv: dict[str, str] = {}
    test_argv: list[str] = []
    show_json = False
    config = None
    from_file = None

    i = 0
    while i < len(argv):
        t = argv[i]
        if t in COMMANDS and "=" not in t:
            if cmd is not None and cmd != t:
                raise UsageError(f"一次只能执行一个子命令（已有 {cmd}，又遇到 {t}）")
            cmd = t
            i += 1
            continue
        if "=" in t and not t.startswith("-"):
            k, v = t.split("=", 1)
            kk = KEY_ALIASES.get(_norm(k))
            if not kk:
                raise UsageError(f"未知配置项: {k}（支持 provider / model / access_key / base_url / edit_model / quality / timeout）")
            kv[kk] = _provider_value(v) if kk == "provider" else v
            i += 1
            continue
        if t.startswith("--"):
            raw = t[2:]
            if "=" in raw:
                name, val = raw.split("=", 1)
                has_eq = True
            else:
                name, val, has_eq = raw, None, False
            n = _norm(name)
            if n == "config":
                if val is None:
                    val, i = _next_value(argv, i, "--config")
                config = val
            elif n == "from":
                if val is None:
                    val, i = _next_value(argv, i, "--from")
                from_file = val
            elif n == "json":
                show_json = True
            elif n in ("live", "insecure"):
                test_argv.append("--" + name)
            elif n in ("size", "out", "prompt"):
                if val is None:
                    val, i = _next_value(argv, i, "--" + name)
                test_argv += ["--" + name, val]
            elif n == "timeout":
                if val is None:
                    val, i = _next_value(argv, i, "--timeout")
                if cmd_hint == "test":
                    test_argv += ["--timeout", val]
                else:
                    kv["timeout"] = val
            elif n in KEY_ALIASES:
                if val is None:
                    val, i = _next_value(argv, i, "--" + name)
                kk = KEY_ALIASES[n]
                kv[kk] = _provider_value(val) if kk == "provider" else val
            else:
                raise UsageError(f"未知选项: --{name}")
            i += 1
            continue
        raise UsageError(f"无法识别的参数: {t}")

    if cmd is None:
        cmd = "set" if (kv or from_file) else "show"
    if cmd in ("show", "clear") and (kv or from_file):
        raise UsageError(f"{cmd} 不接受配置项；要修改配置请直接用 provider=... model=... access_key=...")
    return {"cmd": cmd, "kv": kv, "test_argv": test_argv, "show_json": show_json,
            "config": config, "from_file": from_file}


def build_set_argv(kv: dict, config: str | None, from_file: str | None) -> list[str]:
    argv = ["set"]
    for key in SET_ORDER:
        if key in kv and str(kv[key]).strip() != "":
            argv += [SET_FLAGS[key], str(kv[key])]
    if from_file:
        argv += ["--from", from_file]
    if config:
        argv += ["--config", config]
    return argv


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass
    args = list(sys.argv[1:] if argv is None else argv)
    if any(a in ("-h", "--help", "help") for a in args):
        print(usage())
        return 0
    try:
        p = parse(args)
    except UsageError as exc:
        print(f"用法错误: {exc}\n", file=sys.stderr)
        print(usage(), file=sys.stderr)
        return 2

    cmd, kv, test_argv = p["cmd"], p["kv"], p["test_argv"]
    config, from_file = p["config"], p["from_file"]

    if cmd == "set":
        return IC.main(build_set_argv(kv, config, from_file))
    if cmd == "show":
        argv2 = ["show"] + (["--json"] if p["show_json"] else [])
        if config:
            argv2 += ["--config", config]
        return IC.main(argv2)
    if cmd == "clear":
        argv2 = ["clear"] + (["--config", config] if config else [])
        return IC.main(argv2)
    # cmd == "test": optionally apply a config first, then probe.
    if kv or from_file:
        rc = IC.main(build_set_argv(kv, config, from_file))
        if rc != 0:
            return rc
    argv2 = ["test"] + test_argv
    if config:
        argv2 += ["--config", config]
    return IC.main(argv2)


if __name__ == "__main__":
    raise SystemExit(main())

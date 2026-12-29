#!/usr/bin/env python3
"""`image-config` / `hatch-config` command: inspect / write / test the image-generation config.

The skill stores its image backend credentials in a JSON file (no env vars):

  ~/.hatch-pet/image-config.json
  {"provider": "openai" | "volcengine" | "aliyun",
   "api_key": "...", "base_url": "https://host/v1", "model": "gpt-image-2",
   "edit_model": null, "quality": "high", "timeout": 600}

For volcengine (火山方舟 Ark): base_url defaults to
https://ark.cn-beijing.volces.com/api/v3, model to doubao-seedream-4-0-250828
(edit_model optional; defaults to model when doing image-to-image).

For aliyun (阿里云百炼 / Model Studio, 千问 Qwen-Image + 万象 Wan): base_url defaults
to https://dashscope.aliyuncs.com/api/v1, model to qwen-image-3.0. Workspace / region
endpoints (e.g. https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/api/v1) can be
passed via --base-url; model accepts any qwen-image-* / wan* / wanx-* id.

`run_imagegen.py` picks this file up automatically when no explicit
--config / --from-codex / --from-ccswitch flag is passed.

Usage:
  python image_config.py show      [--config PATH] [--json]
  python image_config.py set       [--provider openai|volcengine|aliyun]
                                   [--api-key K | --access-key K] [--base-url URL] [--model NAME]
                                   [--edit-model NAME] [--quality high] [--timeout 600]
                                   [--from FILE] [--config PATH]
  python image_config.py test      [--config PATH] [--live] [--size WxH]
                                   [--out PATH] [--timeout 120] [--insecure]
  python image_config.py clear     [--config PATH]

For the Pi slash command `/hatch-config provider=... model=... access_key=...`,
see `hatch_config.py` (a small key=value front-end that delegates here).
"""
from __future__ import annotations

import argparse
import json
import os
import re
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit

HERE = Path(__file__).resolve().parent

DEFAULT_MODEL = "gpt-image-2"
DEFAULT_MODEL_VOLC = "doubao-seedream-4-0-250828"
DEFAULT_BASE_VOLC = "https://ark.cn-beijing.volces.com/api/v3"
DEFAULT_MODEL_ALIYUN = "qwen-image-3.0"
DEFAULT_BASE_ALIYUN = "https://dashscope.aliyuncs.com/api/v1"
PROVIDERS = ("openai", "volcengine", "aliyun")
# Friendly shorthands accepted as --model for the aliyun provider
ALIYUN_MODEL_ALIASES = {
    "qwen": "qwen-image-3.0",
    "qianwen": "qwen-image-3.0",
    "千问": "qwen-image-3.0",
    "wan": "wan2.7-image",
    "wanxiang": "wan2.7-image",
    "万象": "wan2.7-image",
    "万相": "wan2.7-image",
    "wanx": "wan2.6-t2i",
}
DEFAULT_QUALITY = "high"
DEFAULT_TIMEOUT = 600

API_KEY_FIELDS = ("api_key", "apiKey", "access_key", "accessKey", "ACCESS_KEY",
                  "key", "token", "openai_api_key", "OPENAI_API_KEY",
                  "ark_api_key", "ARK_API_KEY",
                  "dashscope_api_key", "DASHSCOPE_API_KEY", "aliyun_api_key", "ALIYUN_API_KEY")
BASE_URL_FIELDS = ("base_url", "baseUrl", "baseURL", "api_base", "endpoint",
                   "openai_base_url", "OPENAI_BASE_URL", "ark_base_url", "ARK_BASE_URL",
                   "dashscope_base_url", "DASHSCOPE_BASE_URL", "aliyun_base_url", "ALIYUN_BASE_URL")


def provider_defaults(provider: str) -> dict:
    if provider == "volcengine":
        return {"model": DEFAULT_MODEL_VOLC, "base_url": DEFAULT_BASE_VOLC}
    if provider == "aliyun":
        return {"model": DEFAULT_MODEL_ALIYUN, "base_url": DEFAULT_BASE_ALIYUN}
    return {"model": DEFAULT_MODEL, "base_url": None}


def normalize_model_name(provider: str, model: str | None) -> str | None:
    if not model:
        return model
    model = model.strip()
    if provider == "aliyun":
        alias = ALIYUN_MODEL_ALIASES.get(model.lower())
        if alias:
            return alias
    return model


def infer_provider(provider: str | None, base_url: str | None, model: str | None = None) -> str:
    if provider in PROVIDERS:
        return provider
    probe = (base_url or "").lower()
    if any(k in probe for k in ("dashscope", "aliyuncs.com", "maas.aliyun", "bailian")):
        return "aliyun"
    if any(k in probe for k in ("volces.com", "volcengine", "ark.cn-")):
        return "volcengine"
    m = (model or "").lower()
    if m in ALIYUN_MODEL_ALIASES or m.startswith(("qwen-image", "qwen-image-", "wanx", "z-image")):
        return "aliyun"
    if m.startswith("wan") and (m.startswith("wan2") or m.startswith("wanx")):
        return "aliyun"
    return "openai"


def hatch_config_path() -> Path:
    root = Path(os.environ.get("HATCH_PET_HOME", Path.home() / ".hatch-pet"))
    return root / "image-config.json"


def mask_key(key: str | None) -> str:
    if not key:
        return ""
    if len(key) <= 10:
        return key[:2] + "..." + key[-2:]
    return f"{key[:6]}...{key[-4:]}"


def normalize_base_url(url: str, provider: str = "openai") -> str:
    url = url.strip()
    if not re.match(r"^https?://", url):
        raise ValueError("base_url 必须以 http:// 或 https:// 开头")
    parts = urlsplit(url)
    if not parts.netloc:
        raise ValueError("base_url 缺少主机名")
    path = parts.path
    if provider == "volcengine":
        if path in ("", "/"):
            path = "/api/v3"
        elif "/api/v3" in path:
            idx = path.index("/api/v3") + len("/api/v3")
            path = path[:idx]
        return urlunsplit((parts.scheme, parts.netloc, path, parts.query, parts.fragment))
    if provider == "aliyun":
        # Accept an OpenAI-compatible DashScope URL (…/compatible-mode/v1) or a bare
        # host and normalize to the native DashScope base (…/api/v1).
        if "/compatible-mode" in path:
            path = path[:path.index("/compatible-mode")]
        if "/api/v1" in path:
            idx = path.index("/api/v1") + len("/api/v1")
            path = path[:idx]
        elif path in ("", "/"):
            path = "/api/v1"
        else:
            path = path.rstrip("/") + "/api/v1"
        return urlunsplit((parts.scheme, parts.netloc, path, parts.query, parts.fragment))
    if path in ("", "/"):
        return urlunsplit((parts.scheme, parts.netloc, "/v1", parts.query, parts.fragment))
    return url


def first_present(data: dict, names) -> str | None:
    for name in names:
        v = data.get(name)
        if isinstance(v, str) and v.strip():
            return v.strip()
    return None


def read_config_file(path: Path) -> tuple[dict, list[str]]:
    """Parse a config JSON (tolerant of key aliases). Returns (normalized, warnings)."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        raise ValueError(f"配置不是合法 JSON: {path}: {exc}")
    if not isinstance(raw, dict):
        raise ValueError(f"配置文件根必须是 JSON 对象: {path}")
    api_key = first_present(raw, API_KEY_FIELDS)
    base_url = first_present(raw, BASE_URL_FIELDS)
    raw_model = raw.get("model") if isinstance(raw.get("model"), str) and raw.get("model").strip() else None
    provider = infer_provider(raw.get("provider") if isinstance(raw.get("provider"), str) else None,
                              base_url, raw_model)
    defaults = provider_defaults(provider)
    if provider == "volcengine" and not base_url:
        base_url = DEFAULT_BASE_VOLC
    if provider == "aliyun" and not base_url:
        base_url = DEFAULT_BASE_ALIYUN
    raw_edit = raw.get("edit_model") if isinstance(raw.get("edit_model"), str) and raw.get("edit_model").strip() else None
    cfg = {
        "provider": provider,
        "api_key": api_key,
        "base_url": normalize_base_url(base_url, provider) if base_url else None,
        "model": normalize_model_name(provider, raw_model or defaults["model"]).strip(),
        "edit_model": normalize_model_name(provider, raw_edit.strip()) if raw_edit else None,
        "quality": raw.get("quality") if isinstance(raw.get("quality"), str) else DEFAULT_QUALITY,
        "timeout": int(raw["timeout"]) if isinstance(raw.get("timeout"), (int, float)) else DEFAULT_TIMEOUT,
    }
    warnings = []
    if not api_key:
        warnings.append(f"{path} 缺少 api_key（支持字段: {', '.join(API_KEY_FIELDS[:4])}）")
    if not base_url:
        warnings.append(f"{path} 缺少 base_url（支持字段: {', '.join(BASE_URL_FIELDS[:4])}）")
    return cfg, warnings


def parse_codex_source() -> tuple[dict, str, str | None] | None:
    """Best-effort read of Codex config.toml + auth.json (chat gateway, not necessarily image)."""
    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    toml_path = codex_home / "config.toml"
    auth_path = codex_home / "auth.json"
    if not toml_path.exists():
        return None
    try:
        import tomllib
    except ModuleNotFoundError:
        return None
    try:
        cfg = tomllib.loads(toml_path.read_text(encoding="utf-8"))
    except Exception:
        return None
    provider_name = cfg.get("model_provider")
    providers = cfg.get("model_providers") or {}
    prov = providers.get(provider_name) if isinstance(providers, dict) else None
    base_url = None
    if isinstance(prov, dict):
        base_url = prov.get("base_url") or prov.get("baseURL")
    api_key = None
    if auth_path.exists():
        try:
            auth = json.loads(auth_path.read_text(encoding="utf-8"))
            api_key = first_present(auth, ("OPENAI_API_KEY", "api_key", "apiKey", "key"))
        except Exception:
            pass
    if not base_url or not api_key:
        return None
    model = cfg.get("model") if isinstance(cfg.get("model"), str) else None
    return {
        "provider": "openai",
        "api_key": api_key,
        "base_url": normalize_base_url(base_url, "openai"),
        "model": DEFAULT_MODEL,
        "edit_model": None,
        "quality": DEFAULT_QUALITY,
        "timeout": DEFAULT_TIMEOUT,
        "codex_provider": provider_name,
        "codex_chat_model": model,
    }, f"codex:{toml_path}", None


def discover(explicit: str | None, cwd: Path | None = None) -> tuple[dict | None, str | None, str | None, list[str]]:
    """Locate the effective image config. Returns (cfg, source, path, warnings)."""
    warnings: list[str] = []
    candidates: list[tuple[Path, str]] = []
    if explicit:
        p = Path(explicit).expanduser()
        if not p.exists():
            return None, None, None, [f"配置文件不存在: {p}"]
        candidates.append((p, "flag"))
    else:
        for env_name in ("HATCH_PET_IMAGEGEN_CONFIG", "RELAY_IMAGEGEN_CONFIG"):
            v = os.environ.get(env_name)
            if v:
                candidates.append((Path(v).expanduser(), f"env:{env_name}"))
        candidates.append((hatch_config_path(), "hatch-pet"))
        base = cwd or Path.cwd()
        candidates += [
            (base / "photo" / "api_key.json", "cwd"),
            (base / ".secrets" / "image_api.json", "cwd"),
            (base / ".secrets" / "relay_imagegen.json", "cwd"),
            (base / ".secrets" / "image_config.json", "cwd"),
            (base / ".secrets" / "config.json", "cwd"),
        ]
        codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
        candidates.append((codex_home / "skills" / "relay-imagegen" / ".secrets" / "config.json", "relay-skill"))
        appdata = os.environ.get("APPDATA")
        if appdata:
            candidates.append((Path(appdata) / "relay-imagegen" / "config.json", "relay"))
        candidates += [
            (Path.home() / ".config" / "relay-imagegen" / "config.json", "relay"),
            (Path.home() / ".relay-imagegen.json", "relay"),
        ]
    for path, source in candidates:
        if not path.exists():
            continue
        try:
            cfg, warns = read_config_file(path)
        except ValueError as exc:
            warnings.append(str(exc))
            continue
        if cfg.get("api_key") and cfg.get("base_url"):
            return cfg, source, str(path), warnings + warns
        warnings.append(f"跳过 {path}: 缺少 api_key 或 base_url")
    if explicit:
        return None, None, None, warnings or ["指定的配置文件无有效 api_key/base_url"]
    codex = parse_codex_source()
    if codex is not None:
        cfg, source, _ = codex
        warnings.append(
            "当前只找到 Codex 的对话网关配置（base_url 来自 config.toml）；它通常不提供图像模型。"
            "请用 `image_config.py set --api-key ... --base-url ...` 配置专用出图端点。")
        return cfg, source, None, warnings
    warnings.append("没有找到任何图像配置；用 `image_config.py set --api-key ... --base-url ...` 创建一个。")
    return None, None, None, warnings


def probe_models(base_url: str, api_key: str, timeout: float, insecure: bool) -> dict:
    url = base_url.rstrip("/") + "/models"
    req = urllib.request.Request(url, headers={
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    })
    ctx = None
    if insecure:
        ctx = ssl._create_unverified_context()
    try:
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as resp:
            body = resp.read().decode("utf-8", "replace")
            status = resp.status
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        out = {"ok": False, "url": url, "status": exc.code}
        try:
            data = json.loads(body)
            err = data.get("error") if isinstance(data, dict) else None
            out["error"] = err if isinstance(err, dict) else data
        except Exception:
            out["error"] = body[:400]
        return out
    except Exception as exc:
        return {"ok": False, "url": url, "error": f"{type(exc).__name__}: {exc}"}
    out = {"ok": True, "url": url, "status": status}
    try:
        data = json.loads(body)
        models = data.get("data") if isinstance(data, dict) else None
        if isinstance(models, list):
            out["model_count"] = len(models)
            out["image_models"] = [m.get("id") for m in models
                                   if isinstance(m, dict) and "image" in str(m.get("id", "")).lower()]
    except Exception:
        pass
    return out


def probe_volcengine(cfg: dict, timeout: float) -> dict:
    """Auth/reachability probe for Ark: POST a bogus model name (never generates an image)."""
    url = str(cfg.get("base_url") or DEFAULT_BASE_VOLC).rstrip("/") + "/images/generations"
    payload = {"model": "invalid-probe-model-hatch-pet", "prompt": "probe", "size": "1280x1280"}
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST", headers={
        "Authorization": f"Bearer {cfg.get('api_key')}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    })
    status = None
    body = ""
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            body = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        status = exc.code
        body = exc.read().decode("utf-8", "replace")
    except Exception as exc:
        return {"ok": False, "url": url, "error": f"{type(exc).__name__}: {exc}"}
    if status == 200:
        return {"ok": True, "url": url, "status": status,
                "note": "auth accepted (probe used a bogus model name; a real image may or may not have been generated)"}
    try:
        data = json.loads(body)
        err = data.get("error") if isinstance(data, dict) else None
        if not isinstance(err, dict):
            err = {"message": str(data)[:300]}
    except Exception:
        err = {"message": body[:300]}
    out = {"url": url, "status": status, "error": err}
    msg = str(err.get("message") or err.get("code") or "").lower()
    if status in (401, 403):
        return {**out, "ok": False}
    if status == 400 or (status == 404 and any(k in msg for k in ("model", "endpoint", "not found", "not exist", "invalid"))):
        return {**out, "ok": True,
                "note": "auth accepted (bogus model probe rejected as expected; no image generated)"}
    return {**out, "ok": False,
            "hint": "check base_url (Ark 应为 https://ark.cn-beijing.volces.com/api/v3)"}


def probe_aliyun(cfg: dict, timeout: float) -> dict:
    """Auth/reachability probe for Aliyun Model Studio: POST a bogus model name to the
    sync multimodal endpoint (never generates an image)."""
    url = str(cfg.get("base_url") or DEFAULT_BASE_ALIYUN).rstrip("/") + \
        "/services/aigc/multimodal-generation/generation"
    payload = {
        "model": "invalid-probe-model-hatch-pet",
        "input": {"messages": [{"role": "user", "content": [{"text": "probe"}]}]},
        "parameters": {"size": "1024*1024", "n": 1},
    }
    req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST", headers={
        "Authorization": f"Bearer {cfg.get('api_key')}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    })
    status = None
    body = ""
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status = resp.status
            body = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        status = exc.code
        body = exc.read().decode("utf-8", "replace")
    except Exception as exc:
        return {"ok": False, "url": url, "error": f"{type(exc).__name__}: {exc}"}
    if status == 200:
        return {"ok": True, "url": url, "status": status,
                "note": "auth accepted (probe used a bogus model name; a real image may or may not have been generated)"}
    try:
        data = json.loads(body)
        err = data.get("error") if isinstance(data, dict) else None
        if not isinstance(err, dict):
            err = {"code": data.get("code"), "message": data.get("message")} if isinstance(data, dict) else {"message": str(data)[:300]}
    except Exception:
        err = {"message": body[:300]}
    out = {"url": url, "status": status, "error": err}
    msg = " ".join(str(err.get(k) or "") for k in ("code", "message")).lower()
    if status in (401, 403):
        return {**out, "ok": False}
    if status in (400, 404) and any(k in msg for k in (
            "model", "parameter", "not exist", "not found", "invalid", "unsupported")):
        return {**out, "ok": True,
                "note": "auth accepted (bogus model probe rejected as expected; no image generated)"}
    return {**out, "ok": False,
            "hint": "check base_url (默认 https://dashscope.aliyuncs.com/api/v1 或 https://{WorkspaceId}.{region}.maas.aliyuncs.com/api/v1) 与地域 API Key"}


def cmd_show(args) -> int:
    cfg, source, path, warnings = discover(args.config)
    if cfg is None:
        print(json.dumps({"ok": False, "error": "no image config found", "warnings": warnings},
                         ensure_ascii=False, indent=2))
        return 1
    shown = {"provider": cfg.get("provider", "openai"), "api_key": mask_key(cfg.get("api_key")),
             "base_url": cfg.get("base_url"), "model": cfg.get("model"),
             "edit_model": cfg.get("edit_model"),
             "quality": cfg.get("quality"), "timeout": cfg.get("timeout")}
    if not args.json:
        print(f"source  : {source}")
        if path:
            print(f"path    : {path}")
        print(f"provider: {shown['provider']}")
        print(f"base_url: {shown['base_url']}")
        print(f"api_key : {shown['api_key']}")
        print(f"model   : {shown['model']}  quality={shown['quality']} timeout={shown['timeout']}")
        if shown["edit_model"]:
            print(f"edit    : {shown['edit_model']}")
        for w in warnings:
            print(f"warning : {w}")
        return 0
    print(json.dumps({"ok": True, "source": source, "path": path, "config": shown,
                      "warnings": warnings}, ensure_ascii=False, indent=2))
    return 0


def cmd_set(args) -> int:
    target = Path(args.config).expanduser() if args.config else hatch_config_path()
    existing: dict = {}
    if target.exists():
        try:
            existing, _ = read_config_file(target)
        except ValueError:
            existing = {}

    fcfg: dict = {}
    if args.from_file:
        src = Path(args.from_file).expanduser()
        if not src.exists():
            print(json.dumps({"ok": False, "error": f"--from 文件不存在: {src}"}, ensure_ascii=False))
            return 1
        try:
            fcfg, warns = read_config_file(src)
        except ValueError as exc:
            print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
            return 1
        if not fcfg.get("api_key") or not fcfg.get("base_url"):
            print(json.dumps({"ok": False, "error": f"{src} 缺少 api_key 或 base_url",
                              "warnings": warns}, ensure_ascii=False))
            return 1

    old_provider = existing.get("provider") or "openai"
    provider = args.provider or fcfg.get("provider") or existing.get("provider")
    if not provider:
        provider = infer_provider(None,
                                  args.base_url or fcfg.get("base_url") or existing.get("base_url"),
                                  args.model or fcfg.get("model"))
    if provider not in PROVIDERS:
        print(json.dumps({"ok": False, "error": f"provider 只能是 {PROVIDERS}"}, ensure_ascii=False))
        return 1
    defaults = provider_defaults(provider)
    switched = bool(args.provider) and provider != old_provider
    use_fcfg = bool(fcfg) and fcfg.get("provider") == provider

    api_key = args.api_key or fcfg.get("api_key") or existing.get("api_key")
    if switched:
        base_url = args.base_url or (fcfg.get("base_url") if use_fcfg else None) or defaults["base_url"]
        model = args.model or (fcfg.get("model") if use_fcfg else None) or defaults["model"]
        edit_model = args.edit_model or (fcfg.get("edit_model") if use_fcfg else None)
    else:
        base_url = args.base_url or fcfg.get("base_url") or existing.get("base_url") or defaults["base_url"]
        model = args.model or fcfg.get("model") or existing.get("model") or defaults["model"]
        edit_model = args.edit_model or fcfg.get("edit_model") or existing.get("edit_model")
    model = normalize_model_name(provider, model)
    edit_model = normalize_model_name(provider, edit_model)
    quality = args.quality or fcfg.get("quality") or existing.get("quality") or DEFAULT_QUALITY
    timeout = int(args.timeout or fcfg.get("timeout") or existing.get("timeout") or DEFAULT_TIMEOUT)

    if not api_key:
        print(json.dumps({"ok": False, "error": "缺少 --api-key / --access-key（或 --from <已有配置.json>）"},
                         ensure_ascii=False))
        return 1
    if not base_url:
        print(json.dumps({"ok": False, "error": "缺少 --base-url（或 --from <已有配置.json>）"},
                         ensure_ascii=False))
        return 1
    for label, value in (("model", model), ("edit_model", edit_model)):
        if value and not re.match(r"^[A-Za-z0-9_.\-\[\]]+$", value):
            print(json.dumps({"ok": False, "error": f"{label} 名不合法: {value}"}, ensure_ascii=False))
            return 1
    try:
        base_url = normalize_base_url(base_url, provider)
    except ValueError as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False))
        return 1

    data = {
        "provider": provider,
        "api_key": api_key,
        "base_url": base_url,
        "model": model,
        "edit_model": edit_model,
        "quality": quality,
        "timeout": timeout,
        "updated_at": __import__("datetime").datetime.now().isoformat(timespec="seconds"),
    }
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    try:
        os.chmod(target, 0o600)
    except OSError:
        pass
    shown = {"provider": provider, "api_key": mask_key(api_key), "base_url": base_url, "model": model,
             "edit_model": edit_model, "quality": quality, "timeout": timeout}
    print(json.dumps({
        "ok": True,
        "path": str(target),
        "config": shown,
        "next": "python image_config.py test --live   # 或直接 run_imagegen.py --run-dir <RUN>",
    }, ensure_ascii=False, indent=2))
    return 0


def find_relay_script() -> Path | None:
    env = os.environ.get("HATCH_PET_RELAY_IMAGEGEN")
    cands = [Path(env).expanduser()] if env else []
    codex_home = Path(os.environ.get("CODEX_HOME", Path.home() / ".codex"))
    cands.append(codex_home / "skills" / "relay-imagegen" / "scripts" / "relay_imagegen.py")
    cands.append(Path.home() / ".codex" / "skills" / "relay-imagegen" / "scripts" / "relay_imagegen.py")
    for c in cands:
        if c.exists():
            return c.resolve()
    return None


def cmd_test(args) -> int:
    cfg, source, path, warnings = discover(args.config)
    result: dict = {"ok": False, "warnings": warnings}
    if cfg is None:
        result["error"] = "no image config found"
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1
    provider = cfg.get("provider", "openai")
    result["provider"] = provider
    result["source"] = source
    result["path"] = path
    result["config"] = {"provider": provider, "api_key": mask_key(cfg.get("api_key")),
                        "base_url": cfg.get("base_url"), "model": cfg.get("model"),
                        "edit_model": cfg.get("edit_model")}
    if provider == "volcengine":
        probe = probe_volcengine(cfg, timeout=min(args.timeout, 30))
    elif provider == "aliyun":
        probe = probe_aliyun(cfg, timeout=min(args.timeout, 30))
    else:
        probe = probe_models(cfg["base_url"], cfg["api_key"], timeout=min(args.timeout, 20),
                             insecure=args.insecure)
    result["models_probe"] = probe
    ok = bool(probe.get("ok"))
    if not probe.get("ok"):
        result["error"] = "endpoint probe failed"
        if not args.live:
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 1

    if args.live:
        if provider == "aliyun":
            model = str(cfg.get("model") or "").lower()
            default_live = "1280x1280" if model.startswith(("wan2.6", "wan2.5")) else "1024x1024"
        else:
            default_live = "1280x1280" if provider == "volcengine" else "1024x1024"
        live_size = args.size or default_live
        out = Path(args.out).expanduser() if args.out else hatch_config_path().parent / "image-config-test.png"
        out.parent.mkdir(parents=True, exist_ok=True)
        if provider in ("volcengine", "aliyun"):
            script = HERE / ("volc_imagegen.py" if provider == "volcengine" else "aliyun_imagegen.py")
            cmd = [sys.executable, str(script), "generate",
                   "--prompt", args.prompt, "--size", live_size,
                   "--out", str(out), "--timeout", str(args.timeout)]
            if path:
                cmd += ["--config", path]
        else:
            relay = find_relay_script()
            if relay is None:
                result["live"] = {"ok": False,
                                  "error": "relay-imagegen CLI not found (set HATCH_PET_RELAY_IMAGEGEN)"}
                result["ok"] = False
                print(json.dumps(result, ensure_ascii=False, indent=2))
                return 1
            cmd = [sys.executable, str(relay), "generate",
                   "--prompt", args.prompt,
                   "--size", live_size, "--quality", "low",
                   "--out", str(out), "--name", "image-config-test",
                   "--timeout", str(args.timeout), "--force"]
            # relay resolution: file config first, otherwise let relay follow its own chain
            if path:
                cmd += ["--config", path]
            elif source and source.startswith("codex"):
                cmd += ["--from-codex"]
        proc = subprocess.run(cmd, capture_output=True, text=True)
        live = {"ok": proc.returncode == 0, "out": str(out), "returncode": proc.returncode,
                "size": live_size}
        if proc.returncode != 0:
            tail = ((proc.stderr or "") + "\n" + (proc.stdout or "")).strip().splitlines()[-8:]
            live["error_tail"] = tail
        else:
            live["bytes"] = out.stat().st_size if out.exists() else None
        result["live"] = live
        ok = ok and live["ok"]
    result["ok"] = ok
    if not ok and "error" not in result:
        result["error"] = "live generation failed"
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if ok else 1


def cmd_clear(args) -> int:
    target = Path(args.config).expanduser() if args.config else hatch_config_path()
    if target.exists():
        target.unlink()
        print(json.dumps({"ok": True, "removed": str(target)}, ensure_ascii=False, indent=2))
    else:
        print(json.dumps({"ok": True, "removed": None, "note": f"not present: {target}"},
                         ensure_ascii=False, indent=2))
    return 0


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(prog="image-config", description="Configure the image backend for hatch-pet")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_show = sub.add_parser("show", help="show the effective image config (masked)")
    p_show.add_argument("--config", default=None)
    p_show.add_argument("--json", action="store_true")

    p_set = sub.add_parser("set", help="write the image config file")
    p_set.add_argument("--provider", choices=PROVIDERS, default=None,
                       help="openai (OpenAI-compatible relay), volcengine (火山方舟 Ark Seedream/SeedEdit) or aliyun (阿里云百炼 Qwen-Image / Wan)")
    p_set.add_argument("--api-key", "--access-key", dest="api_key", default=None)
    p_set.add_argument("--base-url", default=None)
    p_set.add_argument("--model", default=None,
                       help="text-to-image model / endpoint id (aliyun aliases: qwen, wan, wanx)")
    p_set.add_argument("--edit-model", default=None, help="image-to-image model / endpoint id (defaults to --model)")
    p_set.add_argument("--quality", default=None)
    p_set.add_argument("--timeout", type=int, default=None)
    p_set.add_argument("--from", dest="from_file", default=None, help="copy api_key/base_url/model from an existing json")
    p_set.add_argument("--config", default=None, help="target file (default ~/.hatch-pet/image-config.json)")

    p_test = sub.add_parser("test", help="probe the endpoint (and optionally generate a test image)")
    p_test.add_argument("--config", default=None)
    p_test.add_argument("--live", action="store_true", help="also run one real generation (1024x1024 openai/aliyun, 1280x1280 volcengine & wan2.5/2.6)")
    p_test.add_argument("--size", default=None, help="live test size WxH (default 1024x1024 openai/aliyun / 1280x1280 volcengine)")
    p_test.add_argument("--out", default=None)
    p_test.add_argument("--prompt", default="A small round orange fox sticker, flat green background, centered.")
    p_test.add_argument("--timeout", type=int, default=120)
    p_test.add_argument("--insecure", action="store_true", help="skip TLS verification for the endpoint probe")

    p_clear = sub.add_parser("clear", help="remove the image config file")
    p_clear.add_argument("--config", default=None)

    args = ap.parse_args(argv)
    handlers = {"show": cmd_show, "set": cmd_set, "test": cmd_test, "clear": cmd_clear}
    return handlers[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())

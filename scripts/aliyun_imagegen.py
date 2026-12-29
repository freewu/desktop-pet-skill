#!/usr/bin/env python3
"""Alibaba Cloud Model Studio (阿里云百炼 / DashScope) image generation client for hatch-pet.

Supports two families of text-to-image models, selected purely by model name:

  * 千问 Qwen-Image: `qwen-image-3.0-pro`, `qwen-image-3.0`, `qwen-image-2.1-pro`,
    `qwen-image-2.1-turbo`, `qwen-image-2.0`, `qwen-image-2.0-pro`, `qwen-image-plus`
    (synchronous DashScope multimodal-generation endpoint; accepts reference images
    on 2.x / 3.x / `*-edit` models).
  * 万象 Wan: `wan2.7-image-pro`, `wan2.7-image`, `wan2.6-t2i` (synchronous
    multimodal-generation endpoint) and `wan2.5-t2i-preview`, `wan2.2-t2i-*`,
    `wan2.1-t2i-*`, `wanx-v1` (legacy asynchronous text2image endpoint + task poll;
    text prompt only, references are ignored with a warning).

Credentials come from the config written by `image_config.py set --provider aliyun`
(never from env vars).

Usage:
  python aliyun_imagegen.py generate --config ~/.hatch-pet/image-config.json \
      --prompt-file prompts/base.md --size 1024x1024 --out raw/base.png \
      [--image ref1.png --image ref2.png] [--model M] [--edit-model M] \
      [--timeout 300] [--dry-run]
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import re
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import image_config as IC  # noqa: E402

DEFAULT_ALIYUN_BASE = "https://dashscope.aliyuncs.com/api/v1"
DEFAULT_ALIYUN_MODEL = "qwen-image-3.0"
MULTIMODAL_PATH = "/services/aigc/multimodal-generation/generation"
LEGACY_T2I_PATH = "/services/aigc/text2image/image-synthesis"
MAX_INLINE_IMAGE_BYTES = 10 * 1024 * 1024
POLL_INITIAL_SECONDS = 2.0
POLL_MAX_SECONDS = 8.0


def model_family(model: str) -> str:
    m = (model or "").lower()
    if m.startswith("wan"):
        return "wan"
    if m.startswith("qwen"):
        return "qwen"
    if m.startswith("z-image"):
        return "z-image"
    return "unknown"


def is_legacy_wan(model: str) -> bool:
    """wan2.5 and older (and wanx-*) only speak the async text2image protocol."""
    m = (model or "").lower()
    if not (m.startswith("wan") or m.startswith("wanx")):
        return False
    if m.startswith("wan2.7") or m.startswith("wan2.6"):
        return False
    return True


def supports_references(model: str) -> bool:
    """Whether the model accepts reference images in input.messages content."""
    m = (model or "").lower()
    if "edit" in m or "i2i" in m:
        return True
    if m.startswith("qwen-image-2") or m.startswith("qwen-image-3"):
        return True
    if m.startswith("wan2.7"):
        return True
    return False


def max_references(model: str) -> int:
    m = (model or "").lower()
    if m.startswith("qwen-image-3"):
        return 3
    if m.startswith("qwen-image-2"):
        return 10
    if m.startswith("wan2.7"):
        return 9
    return 3


def to_dashscope_size(size: str | None) -> str | None:
    """DashScope uses `width*height` (asterisk), our CLI accepts `WxH`."""
    if not size:
        return None
    m = re.match(r"^\s*(\d+)\s*[x×*]\s*(\d+)\s*$", str(size), re.I)
    if m:
        return f"{int(m.group(1))}*{int(m.group(2))}"
    return str(size).strip()


def parse_wxh(size: str | None) -> tuple[int, int] | None:
    if not size:
        return None
    m = re.match(r"^\s*(\d+)\s*[x×*]\s*(\d+)\s*$", str(size), re.I)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2))


def data_uri_for(path: Path) -> str:
    raw = path.read_bytes()
    if len(raw) > MAX_INLINE_IMAGE_BYTES:
        raise ValueError(f"reference image too large to inline (>10MB): {path}")
    mime = mimetypes.guess_type(path.name)[0]
    if not mime or not mime.startswith("image/"):
        mime = "image/png"
    return f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")


def resolve_model_and_refs(cfg: dict, images: list[Path]) -> tuple[str, list[Path], list[str]]:
    warnings: list[str] = []
    model = ((cfg.get("edit_model") if images and cfg.get("edit_model") else None)
             or cfg.get("model") or DEFAULT_ALIYUN_MODEL)
    if not images:
        return model, [], warnings
    if not supports_references(model):
        warnings.append(
            f"model {model} 是纯文生图模型，不接受参考图；已忽略 {len(images)} 张参考图"
            "（需要参考图请换 qwen-image-2.1+/3.x 或 wan2.7-image，或配置 edit_model）")
        return model, [], warnings
    cap = max_references(model)
    if len(images) > cap:
        warnings.append(f"model {model} 最多接受 {cap} 张参考图；已截取前 {cap} 张")
        images = images[:cap]
    return model, images, warnings


def build_new_payload(model: str, prompt: str, size: str | None,
                      images: list[Path]) -> dict:
    """Synchronous DashScope multimodal-generation payload (Qwen-Image / Wan 2.6 / 2.7)."""
    content: list[dict] = []
    for img in images:
        content.append({"image": data_uri_for(img)})
    content.append({"text": prompt})
    m = (model or "").lower()
    params: dict = {"n": 1, "watermark": False}
    if to_dashscope_size(size):
        params["size"] = to_dashscope_size(size)
    if m.startswith("qwen"):
        params["prompt_extend"] = False
    elif m.startswith("wan2.6"):
        params["prompt_extend"] = False
        params["negative_prompt"] = ""
    elif m.startswith("wan2.7"):
        params["thinking_mode"] = False
        params["enable_sequential"] = False
    return {
        "model": model,
        "input": {"messages": [{"role": "user", "content": content}]},
        "parameters": params,
    }


def build_legacy_payload(model: str, prompt: str, size: str | None) -> dict:
    """Async DashScope text2image payload (wan2.5 and older / wanx-*)."""
    m = (model or "").lower()
    params: dict = {"n": 1}
    if to_dashscope_size(size):
        params["size"] = to_dashscope_size(size)
    if not m.startswith("wanx"):
        params["prompt_extend"] = False
        params["watermark"] = False
    return {"model": model, "input": {"prompt": prompt}, "parameters": params}


def request_json(url: str, api_key: str, timeout: float, payload: dict | None = None,
                 extra_headers: dict | None = None) -> tuple[int, dict | str]:
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    }
    if extra_headers:
        headers.update(extra_headers)
    data = json.dumps(payload, ensure_ascii=False).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method="POST" if payload is not None else "GET",
                                 headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace")
            return resp.status, body
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", "replace")
        return exc.code, body
    except Exception as exc:  # network / TLS / timeout
        return 0, f"{type(exc).__name__}: {exc}"


def parse_error(body) -> dict:
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            return err
        if body.get("message") or body.get("code"):
            return {"code": body.get("code"), "message": body.get("message")}
        return body
    try:
        data = json.loads(body)
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict):
                return err
            out = {}
            if data.get("code"):
                out["code"] = data.get("code")
            if data.get("message"):
                out["message"] = data.get("message")
            return out or data
    except Exception:
        pass
    return {"message": str(body)[:500]}


def extract_image_ref(data: dict) -> str | None:
    """Find the first image (URL or data-URI) in a DashScope response."""
    output = data.get("output")
    if isinstance(output, dict):
        choices = output.get("choices")
        if isinstance(choices, list):
            for choice in choices:
                if not isinstance(choice, dict):
                    continue
                msg = choice.get("message") or {}
                for part in (msg.get("content") or []):
                    if isinstance(part, dict) and part.get("image"):
                        return str(part["image"])
        results = output.get("results")
        if isinstance(results, list):
            for item in results:
                if not isinstance(item, dict):
                    continue
                if item.get("url"):
                    return str(item["url"])
                if item.get("b64_json"):
                    return "data:image/png;base64," + str(item["b64_json"])
    items = data.get("data")
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue
            if item.get("url"):
                return str(item["url"])
            if item.get("b64_json"):
                return "data:image/png;base64," + str(item["b64_json"])
    return None


def download(url: str, timeout: float) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "hatch-pet/aliyun-imagegen"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def fetch_image(ref: str, timeout: float) -> bytes:
    if ref.startswith("data:"):
        _, _, b64 = ref.partition(",")
        return base64.b64decode(b64)
    if ref.startswith("http://") or ref.startswith("https://"):
        return download(ref, timeout=timeout)
    raise ValueError(f"unsupported image reference: {ref[:80]}")


def poll_task(base_url: str, api_key: str, task_id: str, timeout: float) -> tuple[bool, dict, dict]:
    """Poll GET <base>/tasks/{task_id} until SUCCEEDED/FAILED. Returns (ok, data, error)."""
    url = f"{base_url.rstrip('/')}/tasks/{task_id}"
    deadline = time.time() + max(1.0, float(timeout))
    interval = POLL_INITIAL_SECONDS
    last_status = "PENDING"
    while True:
        remaining = deadline - time.time()
        if remaining <= 0:
            return False, {}, {"code": "Timeout", "message": f"task {task_id} still {last_status} after {timeout}s"}
        status, body = request_json(url, api_key, timeout=min(30.0, max(5.0, remaining)))
        if status != 200:
            return False, {}, {"http_status": status, **parse_error(body)}
        try:
            data = json.loads(body)
        except Exception as exc:
            return False, {}, {"message": f"task response is not JSON: {exc}", "raw": str(body)[:300]}
        output = data.get("output") if isinstance(data, dict) else None
        output = output if isinstance(output, dict) else {}
        last_status = str(output.get("task_status") or "UNKNOWN")
        if last_status == "SUCCEEDED":
            return True, data, {}
        if last_status in ("FAILED", "CANCELED", "UNKNOWN"):
            err = {"code": output.get("code") or data.get("code"),
                   "message": output.get("message") or data.get("message") or f"task_status={last_status}"}
            return False, data, err
        sleep_for = min(interval, max(0.0, deadline - time.time()))
        if sleep_for > 0:
            time.sleep(sleep_for)
        interval = min(interval * 1.5, POLL_MAX_SECONDS)


def generate(args) -> int:
    cfg, source, path, warnings = IC.discover(args.config)
    if cfg is None:
        print(json.dumps({"ok": False, "error": "no image config found", "warnings": warnings},
                         ensure_ascii=False, indent=2))
        return 1
    if args.api_key:
        cfg["api_key"] = args.api_key
    if args.base_url:
        cfg["base_url"] = IC.normalize_base_url(args.base_url, "aliyun")
    if args.model:
        cfg["model"] = args.model
    if args.edit_model:
        cfg["edit_model"] = args.edit_model

    base_url = cfg.get("base_url") or DEFAULT_ALIYUN_BASE
    api_key = cfg.get("api_key")
    if not api_key:
        print(json.dumps({"ok": False, "error": "config has no api_key"}, ensure_ascii=False))
        return 1

    prompt = args.prompt
    if args.prompt_file:
        prompt = Path(args.prompt_file).read_text(encoding="utf-8")
    if not prompt or not prompt.strip():
        print(json.dumps({"ok": False, "error": "empty prompt"}, ensure_ascii=False))
        return 1

    images = [Path(p).expanduser().resolve() for p in (args.image or [])]
    for img in images:
        if not img.exists():
            print(json.dumps({"ok": False, "error": f"reference image not found: {img}"},
                             ensure_ascii=False))
            return 1

    model, images, ref_warnings = resolve_model_and_refs(cfg, images)
    warnings = list(warnings) + ref_warnings
    legacy = is_legacy_wan(model)
    family = model_family(model)
    protocol = "legacy-async" if legacy else "sync-multimodal"

    if legacy:
        url = base_url.rstrip("/") + LEGACY_T2I_PATH
        payload = build_legacy_payload(model, prompt, args.size)
    else:
        url = base_url.rstrip("/") + MULTIMODAL_PATH
        payload = build_new_payload(model, prompt, args.size, images)

    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)

    def masked_payload():
        p = json.loads(json.dumps(payload))
        content = (((p.get("input") or {}).get("messages") or [{}])[0].get("content") or [])
        for part in content:
            if isinstance(part, dict) and "image" in part:
                part["image"] = "<data-uri image>"
            if isinstance(part, dict) and "text" in part:
                txt = str(part["text"])
                part["text"] = txt[:120] + ("..." if len(txt) > 120 else "")
        inp = p.get("input") or {}
        if isinstance(inp.get("prompt"), str):
            txt = inp["prompt"]
            inp["prompt"] = txt[:120] + ("..." if len(txt) > 120 else "")
        return p

    if args.dry_run:
        print(json.dumps({
            "ok": True, "dry_run": True, "provider": "aliyun", "family": family,
            "protocol": protocol, "source": source, "path": path, "url": url,
            "config": {"api_key": IC.mask_key(api_key), "base_url": base_url, "model": model},
            "payload": masked_payload(), "warnings": warnings,
        }, ensure_ascii=False, indent=2))
        return 0

    started = time.time()
    headers = {"X-DashScope-Async": "enable"} if legacy else None
    status, body = request_json(url, api_key, timeout=args.timeout, payload=payload,
                                extra_headers=headers)
    if status != 200:
        err = parse_error(body)
        print(json.dumps({"ok": False, "provider": "aliyun", "family": family,
                          "protocol": protocol, "url": url, "status": status,
                          "model": model, "error": err, "warnings": warnings},
                         ensure_ascii=False, indent=2))
        return 1

    try:
        data = json.loads(body)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": f"response is not JSON: {exc}",
                          "raw": str(body)[:400]}, ensure_ascii=False))
        return 1

    if legacy:
        output = data.get("output") if isinstance(data, dict) else None
        task_id = output.get("task_id") if isinstance(output, dict) else None
        if not task_id:
            print(json.dumps({"ok": False, "provider": "aliyun", "family": family,
                              "protocol": protocol, "url": url, "status": status,
                              "error": parse_error(body), "warnings": warnings},
                             ensure_ascii=False, indent=2))
            return 1
        ok, task_data, task_err = poll_task(base_url, api_key, str(task_id), args.timeout)
        if not ok:
            print(json.dumps({"ok": False, "provider": "aliyun", "family": family,
                              "protocol": protocol, "task_id": task_id, "model": model,
                              "error": task_err, "warnings": warnings},
                             ensure_ascii=False, indent=2))
            return 1
        data = task_data
        task_meta = {"task_id": task_id, "task_status": "SUCCEEDED"}
    else:
        task_meta = None

    ref = extract_image_ref(data if isinstance(data, dict) else {})
    if not ref:
        print(json.dumps({"ok": False, "provider": "aliyun", "family": family,
                          "protocol": protocol, "model": model,
                          "error": "response has no image",
                          "response": data if isinstance(data, dict) else str(data)[:400]},
                         ensure_ascii=False, indent=2))
        return 1

    try:
        raw = fetch_image(ref, timeout=args.timeout)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": f"could not fetch generated image: {exc}"},
                         ensure_ascii=False))
        return 1

    tmp = out.with_suffix(".download")
    tmp.write_bytes(raw)
    dims = {}
    try:
        from PIL import Image
        with Image.open(tmp) as im:
            im.load()
            dims = {"width": im.width, "height": im.height}
            if im.format != "PNG" or tmp != out:
                rgb = im.convert("RGB") if im.mode not in ("RGB", "RGBA") else im
                rgb.save(out, format="PNG")
            else:
                os.replace(tmp, out)
        if tmp.exists():
            tmp.unlink()
    except Exception:
        os.replace(tmp, out)

    elapsed = round(time.time() - started, 2)
    sidecar = out.with_suffix(".meta.json")
    meta = {
        "provider": "aliyun",
        "family": family,
        "protocol": protocol,
        "mode": "edit" if images else "generate",
        "url": url,
        "model": model,
        "size": args.size,
        "output": str(out),
        "dimensions": dims,
        "usage": data.get("usage") if isinstance(data, dict) else None,
        "images": [str(p) for p in images],
        "prompt_file": args.prompt_file,
        "prompt_snapshot": prompt,
        "config_source": source,
        "config_path": path,
        "base_url": base_url,
        "task": task_meta,
        "warnings": warnings,
        "elapsed_seconds": elapsed,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    sidecar.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    size_ok = True
    want = parse_wxh(args.size)
    if dims and want:
        size_ok = (dims.get("width"), dims.get("height")) == want
    print(json.dumps({
        "ok": True, "provider": "aliyun", "family": family, "protocol": protocol,
        "output": str(out), "dimensions": dims, "size_ok": size_ok, "model": model,
        "elapsed_seconds": elapsed, "sidecar": str(sidecar), "warnings": warnings,
    }, ensure_ascii=False, indent=2))
    return 0


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(
        prog="aliyun-imagegen",
        description="Alibaba Cloud Model Studio (DashScope) image generation: Qwen-Image / Wan")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("generate", help="text-to-image / image-to-image via DashScope")
    p.add_argument("--config", default=None, help="config json (default: image_config discovery)")
    p.add_argument("--api-key", default=None)
    p.add_argument("--base-url", default=None)
    p.add_argument("--model", default=None, help="qwen-image-* or wan* / wanx-* model id")
    p.add_argument("--edit-model", default=None, help="model used when reference images are passed")
    p.add_argument("--prompt", default=None)
    p.add_argument("--prompt-file", default=None)
    p.add_argument("--size", default=None, help="WxH, e.g. 1024x1024 or 3072x1024")
    p.add_argument("--out", required=True)
    p.add_argument("--image", action="append", default=[], help="reference image (repeatable)")
    p.add_argument("--timeout", type=int, default=300)
    p.add_argument("--dry-run", action="store_true")
    args = ap.parse_args(argv)
    if args.cmd == "generate":
        return generate(args)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

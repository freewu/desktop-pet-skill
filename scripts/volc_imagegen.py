#!/usr/bin/env python3
"""Volcengine Ark (火山方舟) image generation client for hatch-pet.

Talks to `POST <base_url>/images/generations` with the Seedream /
SeedEdit models (`doubao-seedream-4-0-250828`, `doubao-seededit-3-0-i2i-250628`, ...).
Credentials come from the config written by `image_config.py set`
(provider=volcengine), never from env vars.

Usage:
  python volc_imagegen.py generate --config ~/.hatch-pet/image-config.json \
      --prompt-file prompts/base.md --size 1280x1280 --out raw/base.png \
      [--image ref1.png --image ref2.png] [--model M] [--edit-model M]
      [--timeout 300] [--dry-run]
"""
from __future__ import annotations

import argparse
import base64
import json
import mimetypes
import os
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import image_config as IC  # noqa: E402

DEFAULT_VOLC_BASE = "https://ark.cn-beijing.volces.com/api/v3"
DEFAULT_VOLC_MODEL = "doubao-seedream-4-0-250828"
MAX_INLINE_IMAGE_BYTES = 9 * 1024 * 1024


def data_uri_for(path: Path) -> str:
    raw = path.read_bytes()
    if len(raw) > MAX_INLINE_IMAGE_BYTES:
        raise ValueError(f"reference image too large to inline (>9MB): {path}")
    mime = mimetypes.guess_type(path.name)[0]
    if not mime or not mime.startswith("image/"):
        mime = "image/png"
    return f"data:{mime};base64," + base64.b64encode(raw).decode("ascii")


def build_payload(cfg: dict, prompt: str, size: str, images: list[Path]) -> dict:
    edit = bool(images)
    model = (cfg.get("edit_model") if edit else cfg.get("model")) or cfg.get("model") or DEFAULT_VOLC_MODEL
    payload: dict = {
        "model": model,
        "prompt": prompt,
        "size": size,
        "response_format": "url",
        "watermark": False,
    }
    if "seedream-4" in model.lower() or "seedream-5" in model.lower():
        payload["sequential_image_generation"] = "disabled"
    if edit:
        uris = [data_uri_for(p) for p in images]
        payload["image"] = uris[0] if len(uris) == 1 else uris
    return payload


def post_json(url: str, payload: dict, api_key: str, timeout: float) -> tuple[int, dict | str]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers={
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json",
    })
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
        return body
    try:
        data = json.loads(body)
        if isinstance(data, dict):
            err = data.get("error")
            if isinstance(err, dict):
                return err
            return data
    except Exception:
        pass
    return {"message": str(body)[:500]}


def download(url: str, timeout: float) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": "hatch-pet/volc-imagegen"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read()


def generate(args) -> int:
    cfg, source, path, warnings = IC.discover(args.config)
    if cfg is None:
        print(json.dumps({"ok": False, "error": "no image config found", "warnings": warnings},
                         ensure_ascii=False, indent=2))
        return 1
    if args.api_key:
        cfg["api_key"] = args.api_key
    if args.base_url:
        cfg["base_url"] = IC.normalize_base_url(args.base_url, "volcengine")
    if args.model:
        cfg["model"] = args.model
    if args.edit_model:
        cfg["edit_model"] = args.edit_model

    base_url = cfg.get("base_url") or DEFAULT_VOLC_BASE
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

    payload = build_payload(cfg, prompt, args.size, images)
    url = base_url.rstrip("/") + "/images/generations"
    out = Path(args.out).expanduser()
    out.parent.mkdir(parents=True, exist_ok=True)

    def masked_payload():
        p = dict(payload)
        if "image" in p:
            n = len(p["image"]) if isinstance(p["image"], list) else 1
            p["image"] = f"<{n} data-uri image(s)>"
        p["prompt"] = p["prompt"][:120] + ("..." if len(p["prompt"]) > 120 else "")
        return p

    if args.dry_run:
        print(json.dumps({"ok": True, "dry_run": True, "provider": "volcengine",
                          "source": source, "path": path, "url": url,
                          "config": {"api_key": IC.mask_key(api_key), "base_url": base_url,
                                     "model": cfg.get("model"), "edit_model": cfg.get("edit_model")},
                          "payload": masked_payload()}, ensure_ascii=False, indent=2))
        return 0

    started = time.time()
    status, body = post_json(url, payload, api_key, timeout=args.timeout)
    if status != 200 and "sequential_image_generation" in payload:
        err = parse_error(body)
        if "sequential_image_generation" in json.dumps(err, ensure_ascii=False):
            payload.pop("sequential_image_generation", None)
            status, body = post_json(url, payload, api_key, timeout=args.timeout)
    if status != 200:
        err = parse_error(body)
        result = {"ok": False, "provider": "volcengine", "url": url, "status": status,
                  "model": payload["model"], "error": err}
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 1

    try:
        data = json.loads(body)
    except Exception as exc:
        print(json.dumps({"ok": False, "error": f"response is not JSON: {exc}",
                          "raw": str(body)[:400]}, ensure_ascii=False))
        return 1

    items = data.get("data") if isinstance(data, dict) else None
    if not isinstance(items, list) or not items:
        print(json.dumps({"ok": False, "error": "response has no data[]",
                          "response": data if isinstance(data, dict) else str(data)[:400]},
                         ensure_ascii=False, indent=2))
        return 1
    item = items[0] if isinstance(items[0], dict) else {}
    try:
        if item.get("b64_json"):
            raw = base64.b64decode(item["b64_json"])
        elif item.get("url"):
            raw = download(item["url"], timeout=args.timeout)
        else:
            raise ValueError("first data[] item has neither url nor b64_json")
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
        "provider": "volcengine",
        "mode": "edit" if images else "generate",
        "url": url,
        "model": payload["model"],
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
        "elapsed_seconds": elapsed,
        "created_at": datetime.now().isoformat(timespec="seconds"),
    }
    sidecar.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    size_ok = True
    if dims and args.size and "x" in args.size:
        try:
            w, h = (int(v) for v in args.size.lower().split("x", 1))
            size_ok = (dims.get("width"), dims.get("height")) == (w, h)
        except Exception:
            pass
    print(json.dumps({
        "ok": True, "provider": "volcengine", "output": str(out),
        "dimensions": dims, "size_ok": size_ok, "model": payload["model"],
        "elapsed_seconds": elapsed, "sidecar": str(sidecar),
    }, ensure_ascii=False, indent=2))
    return 0


def main(argv=None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(prog="volc-imagegen",
                                 description="Volcengine Ark image generation (Seedream/SeedEdit)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("generate", help="text-to-image or image-to-image via Ark /images/generations")
    p.add_argument("--config", default=None, help="config json (default: image_config discovery)")
    p.add_argument("--api-key", default=None)
    p.add_argument("--base-url", default=None)
    p.add_argument("--model", default=None, help="text-to-image model / endpoint id")
    p.add_argument("--edit-model", default=None, help="image-to-image model / endpoint id")
    p.add_argument("--prompt", default=None)
    p.add_argument("--prompt-file", default=None)
    p.add_argument("--size", default="1280x1280", help="WxH, e.g. 1280x1280 or 3840x1280")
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

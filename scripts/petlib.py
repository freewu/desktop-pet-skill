"""Shared helpers for the hatch-pet skill.

Contract: 8 columns x 9 rows atlas, cell 192x208, total 1536x1872, RGBA,
package format WebP (lossless, alpha preserved).
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CELL_W = 192
CELL_H = 208
COLS = 8
ROWS = 9
ATLAS_W = CELL_W * COLS
ATLAS_H = CELL_H * ROWS
ATLAS_FORMAT = "webp"
ALPHA_THRESHOLD = 8

ROWS_SPEC = [
    {"index": 0, "name": "idle", "frames": 6,
     "description": "待机循环：呼吸起伏、眨眼、轻微重心移动"},
    {"index": 1, "name": "running-right", "frames": 8,
     "description": "向右奔跑循环（完整 8 帧步态）：身体侧身朝右，双腿前后交替迈步、膝盖弯曲、抬脚离地，双臂反向摆动；不是原地滑行",
     "poses": [
         "右脚向前迈出、脚跟着地，脚尖略翘；左腿在后蹬直、脚尖点地；右臂向后摆、左臂向前摆",
         "重心下压落在右腿，右膝明显弯曲；左腿屈膝从后向前收离地面；身体略低",
         "左腿屈膝从右腿旁向前摆过，双腿一前一后交错；右脚支撑，身体略微升高",
         "左腿向前伸出准备落地；右腿在后蹬离地面、膝盖弯曲；身体到达最高点，双脚离地或仅右脚尖点地",
         "左脚向前落地、脚跟着地；右腿在后蹬直、脚尖离地；左臂向后摆、右臂向前摆（与第1帧左右脚/手臂互换）",
         "重心下压落在左腿，左膝明显弯曲；右腿屈膝从后向前收离地面；身体略低",
         "右腿屈膝从左腿旁向前摆过，双腿一前一后交错；左脚支撑，身体略微升高",
         "右脚向前伸出准备落地；左腿在后蹬离地面、膝盖弯曲；身体到达最高点，接回第1帧右脚落地",
     ]},
    {"index": 2, "name": "running-left", "frames": 8,
     "description": "向左奔跑循环（完整 8 帧步态）：身体侧身朝左，双腿前后交替迈步、膝盖弯曲、抬脚离地，双臂反向摆动；默认由 running-right 水平镜像派生（须确认对称安全）",
     "poses": [
         "左脚向前迈出、脚跟着地，脚尖略翘；右腿在后蹬直、脚尖点地；左臂向后摆、右臂向前摆",
         "重心下压落在左腿，左膝明显弯曲；右腿屈膝从后向前收离地面；身体略低",
         "右腿屈膝从左腿旁向前摆过，双腿一前一后交错；左脚支撑，身体略微升高",
         "右腿向前伸出准备落地；左腿在后蹬离地面、膝盖弯曲；身体到达最高点，双脚离地或仅左脚尖点地",
         "右脚向前落地、脚跟着地；左腿在后蹬直、脚尖离地；右臂向后摆、左臂向前摆（与第1帧左右脚/手臂互换）",
         "重心下压落在右腿，右膝明显弯曲；左腿屈膝从后向前收离地面；身体略低",
         "左腿屈膝从右腿旁向前摆过，双腿一前一后交错；右脚支撑，身体略微升高",
         "左脚向前伸出准备落地；右腿在后蹬离地面、膝盖弯曲；身体到达最高点，接回第1帧左脚落地",
     ]},
    {"index": 3, "name": "waving", "frames": 4,
     "description": "挥手打招呼：抬手、摆动、收回"},
    {"index": 4, "name": "jumping", "frames": 5,
     "description": "原地跳跃：下蹲蓄力→蹬地起跳→最高点→下落→落地缓冲"},
    {"index": 5, "name": "failed", "frames": 8,
     "description": "失败/沮丧：垂头、摊手、泄气，最后回到待机姿态"},
    {"index": 6, "name": "waiting", "frames": 6,
     "description": "等待用户输入或审核：期盼张望、轻点脚、歪头"},
    {"index": 7, "name": "running", "frames": 6,
     "description": "执行中/思考中：专注、忙碌的小动作、轻微抖动"},
    {"index": 8, "name": "review", "frames": 6,
     "description": "审阅/检查：端详、点头、翻看"},
]
ROW_BY_NAME = {r["name"]: r for r in ROWS_SPEC}
ROW_BY_INDEX = {r["index"]: r for r in ROWS_SPEC}

CHROMA_DEFAULT = "#00FF00"
GREEN_HINTS = ("green", "绿", "青蛙", "frog", "蛇", "snake", "草", "leaf", "叶子",
               "dino", "恐龙", "turtle", "龟", "leaf")
MAGENTA_HINTS = ("magenta", "粉色", "粉红", "pink", "purple", "紫", "洋红")

STYLE_RULES = (
    "统一角色设计：同一套配色、轮廓、比例、道具",
    "轮廓在 192x208 格子里必须清晰可读，角色占格子高度约 70%-90%",
    "单角色、全身、居中；不得出现第二个角色或本体以外的物体",
    "禁止文字、字母、数字、水印、边框、分格线、对话气泡",
    "禁止漂浮特效、光晕、发光粒子、速度线、烟雾、影子/投影",
    "背景必须是单一纯色（chroma key），角色周围不能有渐变色块或地面",
    "所有帧使用同一机位与同一比例，角色不要忽大忽小",
)


# --------------------------------------------------------------------------
# small utils
# --------------------------------------------------------------------------
def job_id_for_row(row: dict) -> str:
    return f"row-{row['index']:02d}-{row['name']}"


def slugify(text: str) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "-", (text or "").strip().lower()).strip("-")
    return text or "pet"


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S")


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path, default=None):
    path = Path(path)
    if not path.exists():
        return default
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def write_json(path: Path, data) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
        fh.write("\n")


def default_run_root() -> Path:
    return Path(os.environ.get("HATCH_PET_HOME", Path.home() / ".hatch-pet")) / "runs"


def default_pets_dir() -> Path:
    codex_home = os.environ.get("CODEX_HOME") or str(Path.home() / ".codex")
    return Path(codex_home) / "pets"


def hex_to_rgb(value: str):
    value = value.strip().lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    if len(value) != 6:
        raise ValueError(f"bad hex colour: {value!r}")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def choose_chroma_key(description: str, requested: str | None = None) -> str:
    """Pick a chroma key that cannot collide with the character palette."""
    if requested:
        hex_to_rgb(requested)  # validate
        return "#" + requested.strip().lstrip("#").upper()
    text = (description or "").lower()
    if any(h in text for h in MAGENTA_HINTS):
        return CHROMA_DEFAULT
    if any(h in text for h in GREEN_HINTS):
        return "#FF00FF"
    return CHROMA_DEFAULT


# --------------------------------------------------------------------------
# run directory layout
# --------------------------------------------------------------------------
RUN_DIRS = [
    "prompts", "guides", "imagegen", "imagegen/history",
    "decoded", "decoded/frames", "videos",
]


def ensure_run_dirs(run_dir: Path) -> None:
    for sub in RUN_DIRS:
        (run_dir / sub).mkdir(parents=True, exist_ok=True)


def load_frame(run_dir: Path, row_name: str, index: int) -> Image.Image:
    return Image.open(run_dir / "decoded" / "frames" / row_name / f"{index:02d}.png").convert("RGBA")


def load_row_frames(run_dir: Path, row: dict):
    return [load_frame(run_dir, row["name"], i) for i in range(row["frames"])]


def frames_meta_path(run_dir: Path) -> Path:
    return run_dir / "decoded" / "frames.json"


# --------------------------------------------------------------------------
# image helpers
# --------------------------------------------------------------------------
def get_font(size: int = 16):
    try:
        return ImageFont.load_default(size=size)
    except Exception:  # pragma: no cover - very old Pillow
        return ImageFont.load_default()


def checkerboard(size, cell: int = 16, c1=(208, 208, 208), c2=(232, 232, 232)) -> Image.Image:
    w, h = size
    xs = (np.arange(w) // cell)[None, :]
    ys = (np.arange(h) // cell)[:, None]
    pattern = ((xs + ys) % 2).astype(np.uint8)
    arr = np.where(pattern[..., None] == 0, np.array(c1, np.uint8), np.array(c2, np.uint8))
    return Image.fromarray(arr.astype(np.uint8), "RGB")


def flatten_on_checker(img: Image.Image, cell: int = 16) -> Image.Image:
    rgba = img.convert("RGBA")
    bg = checkerboard(rgba.size, cell).convert("RGBA")
    return Image.alpha_composite(bg, rgba).convert("RGB")


def already_transparent(im: Image.Image) -> bool:
    if im.mode not in ("RGBA", "LA", "PA") and "transparency" not in im.info:
        return False
    rgba = np.asarray(im.convert("RGBA"))
    alpha = rgba[..., 3]
    frac = float((alpha < ALPHA_THRESHOLD).mean())
    corners = np.array([alpha[0, 0], alpha[0, -1], alpha[-1, 0], alpha[-1, -1]])
    return frac > 0.10 and float(corners.mean()) < 40


def clean_alpha_islands(alpha: np.ndarray, min_pixels: int = 24, thresh: int = ALPHA_THRESHOLD) -> np.ndarray:
    """Zero out tiny detached alpha blobs (chroma leftovers, specks)."""
    mask = alpha > thresh
    if not mask.any():
        return alpha
    h, w = mask.shape
    seen = np.zeros((h, w), dtype=bool)
    out = alpha.copy()
    ys, xs = np.nonzero(mask)
    for sy, sx in zip(ys.tolist(), xs.tolist()):
        if seen[sy, sx]:
            continue
        stack = [(sy, sx)]
        seen[sy, sx] = True
        comp = []
        while stack:
            y, x = stack.pop()
            comp.append((y, x))
            for dy in (-1, 0, 1):
                ny = y + dy
                if ny < 0 or ny >= h:
                    continue
                for dx in (-1, 0, 1):
                    nx = x + dx
                    if dx == 0 and dy == 0:
                        continue
                    if nx < 0 or nx >= w:
                        continue
                    if mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
        if len(comp) < min_pixels:
            for y, x in comp:
                out[y, x] = 0
    return out


KEY_TOL = 44.0       # RGB distance from the key treated as pure background
KEY_SOFT = 120.0     # width of the alpha ramp (wide enough to cover edge blends)
KEY_ALPHA_FLOOR = 0.04  # alpha below this is compression haze -> zero
DESPILL_STRENGTH = 1.0  # 1.0 = fully clamp the key-dominant channel(s)


def key_axes(key_rgb):
    """Split the key's RGB channels into key-dominant ('high') and reference ('low').

    Green key -> high=[G], low=[R,B]; magenta key -> high=[R,B], low=[G];
    blue key -> high=[B], low=[R,G]; etc. Returns None for near-grey keys.
    """
    key = np.asarray(key_rgb, dtype=np.float32)
    mx, mn = float(key.max()), float(key.min())
    span = mx - mn
    if span < 40.0:
        return None
    high = [i for i in range(3) if key[i] >= mn + 0.55 * span]
    low = [i for i in range(3) if key[i] <= mn + 0.25 * span]
    if high and low and not (set(high) & set(low)) and len(high) + len(low) == 3:
        return high, low
    if high and low and not (set(high) & set(low)):
        # one channel sits in the middle: treat as one-side key using the extreme
        c = int(np.argmax(key))
        return [c], [i for i in range(3) if i != c]
    return None


def despill_colours(rgb: np.ndarray, key_rgb, strength: float = DESPILL_STRENGTH):
    """Neutralise chroma-key colour spill in an RGB float array.

    A pixel = a*fg + (1-a)*key, so residual background contamination always
    pushes the pixel toward the key hue. For a green key that means G above
    both R and B; clamping G to max(R, B) removes the green fringe while
    leaving neutral / warm pixels untouched. For a magenta key both R and B
    above G are pulled down together. Returns (clean_rgb, spilled_mask).
    """
    axes = key_axes(key_rgb)
    out = rgb.copy()
    spilled = np.zeros(rgb.shape[:2], dtype=bool)
    if axes is None or strength <= 0.0:
        return out, spilled
    high, low = axes
    if len(high) == 1:
        c = high[0]
        o1, o2 = low[0], low[1]
        excess = rgb[..., c] - np.maximum(rgb[..., o1], rgb[..., o2])
        spilled = excess > 1.0
        out[..., c] = np.where(spilled, rgb[..., c] - excess * strength, rgb[..., c])
    else:
        l = low[0]
        h1, h2 = high[0], high[1]
        excess = np.minimum(rgb[..., h1], rgb[..., h2]) - rgb[..., l]
        spilled = excess > 1.0
        for h in (h1, h2):
            out[..., h] = np.where(spilled, rgb[..., h] - excess * strength, rgb[..., h])
    return np.clip(out, 0.0, 255.0), spilled


def key_spill_mask(rgb: np.ndarray, key_rgb, threshold: float = 20.0) -> np.ndarray:
    """Boolean mask of pixels whose colour is skewed toward the key hue."""
    axes = key_axes(key_rgb)
    if axes is None:
        return np.zeros(rgb.shape[:2], dtype=bool)
    high, low = axes
    if len(high) == 1:
        excess = rgb[..., high[0]] - np.maximum(rgb[..., low[0]], rgb[..., low[1]])
    else:
        excess = np.minimum(rgb[..., high[0]], rgb[..., high[1]]) - rgb[..., low[0]]
    return excess > threshold


def key_out_chroma(im: Image.Image, key_rgb, tol: float = KEY_TOL, soft: float = KEY_SOFT,
                   min_island: int = 24, despill_strength: float = DESPILL_STRENGTH):
    """Remove a flat chroma background: soft alpha, colour un-mixing, despill.

    The alpha ramp is deliberately wide (KEY_TOL..KEY_TOL+KEY_SOFT) because
    antialiased edge pixels are blends of foreground and key: with a narrow
    ramp they stay fully opaque and keep their key tint (the classic green
    fringe). After un-mixing the key contribution, any remaining key-hue
    excess is clamped by `despill_colours`.
    """
    rgba = np.asarray(im.convert("RGBA"), dtype=np.float32)
    rgb = rgba[..., :3]
    a0 = rgba[..., 3] / 255.0
    key = np.array(key_rgb, dtype=np.float32)
    dist = np.linalg.norm(rgb - key, axis=-1)
    dist_cheb = np.abs(rgb - key).max(axis=-1)
    d = np.minimum(dist, dist_cheb * 1.7)
    alpha = np.clip((d - tol) / max(soft, 1.0), 0.0, 1.0) * a0
    alpha = np.where(alpha < KEY_ALPHA_FLOOR, 0.0, alpha)
    # pixel = a*fg + (1-a)*key  ->  fg = (pixel - (1-a)*key) / a
    safe = np.maximum(alpha, 1e-3)[..., None]
    fg = np.clip((rgb - (1.0 - alpha[..., None]) * key) / safe, 0.0, 255.0)
    fg, spilled = despill_colours(fg, key_rgb, despill_strength)
    out = np.dstack([fg, alpha * 255.0])
    out[alpha <= 0.004] = 0.0
    out_u8 = np.clip(out.round(), 0, 255).astype(np.uint8)
    out_u8[..., 3] = clean_alpha_islands(out_u8[..., 3], min_pixels=min_island)
    h, w = out_u8.shape[:2]
    k = max(1, min(h, w) // 40)
    patches = [out_u8[:k, :k, 3], out_u8[:k, -k:, 3], out_u8[-k:, :k, 3], out_u8[-k:, -k:, 3]]
    corner_opaque = float(np.mean([float((p > ALPHA_THRESHOLD).mean()) for p in patches]))
    visible = out_u8[..., 3] > ALPHA_THRESHOLD
    dispilled_visible = int((spilled & visible).sum())
    stats = {
        "mode": "chroma_key",
        "key_rgb": list(key_rgb),
        "transparent_fraction": round(float((out_u8[..., 3] < ALPHA_THRESHOLD).mean()), 4),
        "opaque_fraction": round(float((out_u8[..., 3] >= ALPHA_THRESHOLD).mean()), 4),
        "corner_opaque_fraction": round(corner_opaque, 4),
        "despilled_fraction": round(float(dispilled_visible / max(int(visible.sum()), 1)), 4),
    }
    return Image.fromarray(out_u8, "RGBA"), stats


def key_out_background(im: Image.Image, chroma_hex: str | None = CHROMA_DEFAULT):
    """Turn an image into RGBA with the background removed (auto-detects alpha)."""
    if already_transparent(im):
        rgba = im.convert("RGBA")
        arr = np.asarray(rgba).copy()
        arr[..., 3] = clean_alpha_islands(arr[..., 3])
        stats = {
            "mode": "native_alpha",
            "transparent_fraction": round(float((arr[..., 3] < ALPHA_THRESHOLD).mean()), 4),
            "opaque_fraction": round(float((arr[..., 3] >= ALPHA_THRESHOLD).mean()), 4),
            "corner_opaque_fraction": 0.0,
        }
        return Image.fromarray(arr, "RGBA"), stats
    return key_out_chroma(im, hex_to_rgb(chroma_hex or CHROMA_DEFAULT))


def resize_rgba(im: Image.Image, size) -> Image.Image:
    """Resize RGBA with premultiplied alpha to avoid dark fringes."""
    size = (max(1, int(round(size[0]))), max(1, int(round(size[1]))))
    if im.size == size:
        return im.convert("RGBA")
    arr = np.asarray(im.convert("RGBA"), dtype=np.float32)
    a = arr[..., 3:4] / 255.0
    pm = np.dstack([arr[..., :3] * a, arr[..., 3:4]])
    pm_img = Image.fromarray(np.clip(pm.round(), 0, 255).astype(np.uint8), "RGBA")
    res = pm_img.resize(size, Image.LANCZOS)
    r = np.asarray(res, dtype=np.float32)
    alpha = np.maximum(r[..., 3:4] / 255.0, 1e-3)
    rgb = np.clip(r[..., :3] / alpha, 0, 255)
    out = np.dstack([rgb, r[..., 3:4]])
    return Image.fromarray(np.clip(out.round(), 0, 255).astype(np.uint8), "RGBA")


def content_bbox(im: Image.Image, thresh: int = ALPHA_THRESHOLD):
    arr = np.asarray(im.convert("RGBA"))[..., 3]
    mask = arr > thresh
    if not mask.any():
        return None
    ys, xs = np.nonzero(mask)
    return [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1]


# --------------------------------------------------------------------------
# strip -> frames (row-consistent scale + shared ground line)
# --------------------------------------------------------------------------
def strip_aspect_deviation(width: int, height: int, frames: int) -> float:
    expected = (frames * CELL_W) / CELL_H
    actual = width / max(height, 1)
    return abs(actual - expected) / expected


def strip_layout_check(strip: Image.Image, frames: int, coverage_floor: float = 0.2,
                       leak_ceiling: float = 0.12) -> dict:
    """Verify that `frames` sprites are spread evenly across the keyed strip.

    Works on the RGBA strip after background removal. Every equal-width column
    must carry a comparable share of content (so frames are not crammed into
    part of the canvas) and the column boundaries must be nearly empty (so no
    sprite straddles a boundary)."""
    arr = np.asarray(strip.convert("RGBA"))[..., 3]
    mask = arr > ALPHA_THRESHOLD
    h, w = mask.shape
    bounds = [int(round(i * w / frames)) for i in range(frames + 1)]
    cols = []
    for i in range(frames):
        x0, x1 = bounds[i], max(bounds[i + 1], bounds[i] + 1)
        cols.append(float(mask[:, x0:x1].mean()))
    med = float(np.median(cols)) if cols else 0.0
    if med <= 0:
        return {"ok": False,
                "reason": "strip has no opaque content after background removal",
                "column_coverage": [round(c, 4) for c in cols],
                "boundary_leak": [],
                "failed_columns": list(range(frames)),
                "leaked_boundaries": []}
    thin = [i for i, c in enumerate(cols) if c < max(coverage_floor * med, 1e-4)]
    bw = max(2, int(round(w * 0.006)))
    leaks = []
    for i in range(1, frames):
        x = bounds[i]
        band = mask[:, max(0, x - bw):min(w, x + bw)]
        leaks.append(float(band.mean()) if band.size else 0.0)
    leaked = [i for i, v in enumerate(leaks, start=1) if v > leak_ceiling]
    reason = ""
    if thin:
        reason = (f"frames are not spread evenly across the strip: column(s) {thin} hold far less "
                  "content than the rest (sprites crammed or off-centre)")
    if leaked:
        tail = (f"sprite content crosses equal-cell boundaries {leaked} "
                "(frames overlap or are unevenly spaced)")
        reason = f"{reason}; {tail}" if reason else tail
    return {"ok": not thin and not leaked, "reason": reason,
            "column_coverage": [round(c, 4) for c in cols],
            "boundary_leak": [round(v, 4) for v in leaks],
            "failed_columns": thin, "leaked_boundaries": leaked,
            "leak_ceiling": leak_ceiling}


def strip_to_frames(strip: Image.Image, frames: int, margin: int = 5):
    """Split a horizontal strip into `frames` cells, then normalise the row.

    The whole row shares one scale factor and one placement offset so that
    vertical motion (jump height, run bounce) is preserved across frames.
    """
    w, h = strip.size
    bounds = [int(round(i * w / frames)) for i in range(frames + 1)]
    cells = []
    for i in range(frames):
        x0, x1 = bounds[i], bounds[i + 1]
        cells.append(strip.crop((x0, 0, max(x1, x0 + 1), h)).convert("RGBA"))
    out_frames, meta = normalize_row(cells, margin=margin)
    for i, cell_meta in enumerate(meta["cells"]):
        cell_meta["source_x_range"] = [bounds[i], bounds[i + 1]]
    meta["strip_size"] = [w, h]
    meta["aspect_deviation"] = round(float(strip_aspect_deviation(w, h, frames)), 4)
    meta["layout"] = strip_layout_check(strip, frames)
    trimmed = content_bbox(strip)
    if trimmed:
        tw, th = trimmed[2] - trimmed[0], trimmed[3] - trimmed[1]
        meta["content_box"] = trimmed
        meta["content_aspect_deviation"] = round(float(strip_aspect_deviation(tw, th, frames)), 4)
    return out_frames, meta


def frames_to_row(frame_imgs, margin: int = 5):
    """Fallback path: normalise independent single-frame images into one row.

    All frames are centred horizontally in a shared canvas of the largest size,
    then the same union-scale + shared-offset normalisation is applied.
    """
    W = max(im.width for im in frame_imgs)
    H = max(im.height for im in frame_imgs)
    cells = []
    for im in frame_imgs:
        canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        canvas.alpha_composite(im.convert("RGBA"), ((W - im.width) // 2, H - im.height))
        cells.append(canvas)
    out_frames, meta = normalize_row(cells, margin=margin)
    meta["strip_size"] = [W, H]
    meta["aspect_deviation"] = 0.0
    meta["source_mode"] = "single_frames"
    return out_frames, meta


def normalize_row(cells, margin: int = 5, target_fill: float = 0.82):
    """Shared scale + shared offset for a row of equal-sized RGBA cells.

    Scale is driven by the median frame size (so the character keeps the same
    on-screen size across rows) and clamped by the row union (so vertical or
    horizontal motion never gets clipped)."""
    frames = len(cells)
    boxes = [content_bbox(cell) for cell in cells]
    valid = [b for b in boxes if b is not None]
    if not valid:
        raise ValueError("row has no opaque content after background removal")
    ux0 = min(b[0] for b in valid)
    uy0 = min(b[1] for b in valid)
    ux1 = max(b[2] for b in valid)
    uy1 = max(b[3] for b in valid)
    uw = max(ux1 - ux0, 1)
    uh = max(uy1 - uy0, 1)
    med_w = max(1.0, float(np.median([b[2] - b[0] for b in valid])))
    med_h = max(1.0, float(np.median([b[3] - b[1] for b in valid])))

    avail_w = CELL_W - 2 * margin
    avail_h = CELL_H - 2 * margin
    scale = min(
        target_fill * avail_w / med_w,   # keep character size consistent across rows
        target_fill * avail_h / med_h,
        avail_w / uw,                    # never clip the row's motion envelope
        avail_h / uh,
    )

    # horizontal: centre the row's union bbox; vertical: bottom-align on the ground line
    off_x = CELL_W / 2.0 - (ux0 + ux1) / 2.0 * scale
    off_y = (CELL_H - margin) - uy1 * scale

    out_frames = []
    cells_meta = []
    for i, cell in enumerate(cells):
        canvas = Image.new("RGBA", (CELL_W, CELL_H), (0, 0, 0, 0))
        scaled = resize_rgba(cell, (cell.width * scale, cell.height * scale))
        canvas.alpha_composite(scaled, (int(round(off_x)), int(round(off_y))))
        # kill resampling ringing: near-invisible alpha noise + detached specks
        arr = np.asarray(canvas).copy()
        arr[arr[..., 3] < 10] = 0
        arr[..., 3] = clean_alpha_islands(arr[..., 3], min_pixels=24)
        canvas = Image.fromarray(arr, "RGBA")
        out_frames.append(canvas)
        cells_meta.append({
            "index": i,
            "source_bbox": boxes[i],
            "bbox": content_bbox(canvas),
        })

    meta = {
        "frames": frames,
        "scale": round(float(scale), 5),
        "median_frame_size": [round(med_w, 1), round(med_h, 1)],
        "union_bbox": [ux0, uy0, ux1, uy1],
        "offset": [round(float(off_x), 2), round(float(off_y), 2)],
        "cells": cells_meta,
    }
    return out_frames, meta


# --------------------------------------------------------------------------
# layout guides
# --------------------------------------------------------------------------
def build_layout_guide(path: Path, chroma_hex: str = CHROMA_DEFAULT) -> Path:
    """Full 8x9 atlas guide (reference only; grid must not appear in output)."""
    img = Image.new("RGB", (ATLAS_W, ATLAS_H), hex_to_rgb(chroma_hex))
    draw = ImageDraw.Draw(img)
    f_small = get_font(13)
    f_row = get_font(18)
    line = (255 if hex_to_rgb(chroma_hex)[0] < 128 else 0, 0, 0)
    for row in ROWS_SPEC:
        y0 = row["index"] * CELL_H
        for col in range(COLS):
            x0 = col * CELL_W
            used = col < row["frames"]
            outline = (255, 255, 255) if used else (140, 140, 140)
            draw.rectangle([x0 + 2, y0 + 2, x0 + CELL_W - 3, y0 + CELL_H - 3],
                           outline=outline, width=2 if used else 1)
            label = f"{col + 1}" if used else "-"
            draw.text((x0 + 8, y0 + 6), label, fill=outline, font=f_small)
        label = f"r{row['index']} {row['name']} x{row['frames']}"
        draw.text((8, y0 + CELL_H - 28), label, fill=(30, 30, 30), font=f_row)
    draw.text((12, 10), "LAYOUT GUIDE ONLY - DO NOT RENDER GRID/LABELS", fill=(0, 0, 0), font=f_row)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path


def build_row_guide(path: Path, row: dict, chroma_hex: str = CHROMA_DEFAULT) -> Path:
    """Single-row strip guide: 1536x208 with `frames` cells + frame numbers."""
    img = Image.new("RGB", (row["frames"] * CELL_W, CELL_H), hex_to_rgb(chroma_hex))
    draw = ImageDraw.Draw(img)
    f_num = get_font(20)
    for col in range(row["frames"]):
        x0 = col * CELL_W
        draw.rectangle([x0 + 2, 2, x0 + CELL_W - 3, CELL_H - 3], outline=(255, 255, 255), width=2)
        draw.text((x0 + 10, 8), f"{col + 1}", fill=(0, 0, 0), font=f_num)
        # ground line hint (bottom baseline for the character)
        draw.line([x0 + 10, CELL_H - 8, x0 + CELL_W - 10, CELL_H - 8], fill=(0, 0, 0), width=1)
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path)
    return path

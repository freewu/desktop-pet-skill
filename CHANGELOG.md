# Changelog

All notable changes to this project are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/); versions follow [SemVer](https://semver.org/).

## [Unreleased]

### Added
- Alibaba Cloud Model Studio / DashScope image backend (`provider=aliyun`): new `scripts/aliyun_imagegen.py` drives 千问 Qwen-Image (`qwen-image-3.0-pro` / `qwen-image-3.0` / `qwen-image-2.1-*` / `qwen-image-2.0*`) and 万象 Wan (`wan2.7-image-pro` / `wan2.7-image` / `wan2.6-t2i` via the sync multimodal endpoint, plus legacy async `wan2.5-t2i-preview` / `wan2.2-t2i-*` / `wan2.1-t2i-*` / `wanx-v1` with task polling); `image_config.py` adds defaults (`base_url=https://dashscope.aliyuncs.com/api/v1`, `model=qwen-image-3.0`), auth probe, live test, workspace/region URL normalization and `DASHSCOPE_API_KEY` import aliases; `hatch_config.py` accepts `provider=aliyun|dashscope|百炼|通义|qwen|千问|wan|万象|万相` and model shorthands `qwen`/`wan`/`wanx`; `run_imagegen.py` adds per-model canvas sizes and reference handling (Qwen 2.x/3.x and wan2.7 accept reference images; legacy Wan is text-only and drops references with a warning); docs and `/hatch-config` prompt updated across README / SKILL / website i18n.
- WorkBuddy support: skill installs to `~/.workbuddy/skills/hatch-pet` (also `~/.codebuddy/skills`, `~/.agents/skills`); docs cover WorkBuddy usage and built-in `ImageGen` / `ImageEdit` image backend; `SKILL.md` adds `description_en`, `license`, and WorkBuddy install/invocation section.
- `scripts/install_skill.py`: install/update `hatch-pet` for Pi Agent / WorkBuddy / CodeBuddy / generic Agent Skills clients (`--target auto|all|pi|workbuddy|codebuddy|agents`, `--mode copy|link|clone`, `--dest`, `--dry-run`, `--check`, `--json`); copies `prompts/hatch-config.md` for Pi and verifies Python + Pillow + numpy.
- `/hatch-config` Pi slash command (`prompts/hatch-config.md`): configure `provider` / `model` / `access_key` (plus `base_url`, `edit_model`, `quality`, `timeout`) with `key=value` arguments, or run `show` / `test [--live]` / `clear`.
- `scripts/hatch_config.py`: key=value front-end over `scripts/image_config.py` (aliases `access_key` / `api_key` / `key`, standard `--provider` / `--model` / `--access-key` flags, `--config`, `--from`, `test` after set); never prints the raw key.
- One-line agent self-install prompt `安装 skill https://github.com/freewu/desktop-pet-skill` documented in all three READMEs and as a copyable Agent Install card in the website quickstart.
- Website live demo mascot switched to **赵宜宁** (`zhaoyining` spritesheet, 57 frames / 1536×1872); demo card title, visual hint, quickstart example prompt and terminal output path updated across all 5 languages.
- Website pet tabs in the hero card and live demo switch between **赵宜宁** (`demo-spritesheet-zhaoyining.webp`) and the previous **Sprout** (`demo-spritesheet-sprout.webp`), both 57-frame 1536×1872 sheets; both canvases, row thumbnails, card title/hint and language changes stay in sync, and the choice persists via `localStorage` / `?pet=`.
- Official static project website under `docs/` (no build step): 5 languages (`zh-CN`, `zh-TW`, `en`, `ja`, `es`), light / dark themes with persistent toggle, responsive layout, live 8×9 sprite-sheet demo (`docs/assets/demo-spritesheet-zhaoyining.webp` / `demo-spritesheet-sprout.webp`, 9 rows / 57 frames), pipeline, QA, quickstart and FAQ sections; preview locally with `just website [port]` (`justfile` recipe serves `docs/` on port 8000 by default).

### Changed
- `scripts/image_config.py`: `set` now also accepts `--access-key` and config files use `access_key` as an api-key alias.
- `scripts/petlib.py` chroma keying: wider soft-alpha ramp (`KEY_TOL=44`, `KEY_SOFT=120`, low-alpha haze floor) plus new `despill_colours()` / `key_spill_mask()` that clamp the key-dominant channel(s) back to the reference channels (green key: `G <= max(R,B)`; magenta key: pull R/B down together); un-mixed foreground is despilled after alpha extraction. Eliminates the green fringe / halo left on anti-aliased opaque outline pixels (measured on a sample run: visible green-tinted pixels 6.0% → 0.02%, green-tinted opaque edge pixels 16.8% → 0.0%).
- `scripts/inspect_frames.py`: new QA gates for key-hue spill (`spill_pixels`, `edge_spill_pixels`) with `SPILL_WARN/FAIL` and `EDGE_SPILL_WARN/FAIL` thresholds.
- `references/qa-rubric.md`, `references/pet-contract.md`, `SKILL.md`: document the despill step and the new spill/fringe QA gates.
- `scripts/petlib.py`: `ROWS_SPEC` now carries per-frame key poses (`poses`) for `running-right` / `running-left` (contact / down / passing / flight cycle, left-right legs alternating) and clearer stride descriptions.
- `scripts/prepare_pet_run.py`: running prompts include the per-frame pose list plus an "action wins over base standing pose" clause and explicit anti-slide rules (feet must alternate forward/back, lift off, body may bob, no planted feet gliding); duplicated base anchor block removed.
- `scripts/inspect_frames.py`: new running-row gait gate (`running_leg_motion`): `foot_motion` (median foot-silhouette XOR/union between frames) and `foot_shift` (px travel of the foot centroid); `FOOT_SHIFT_FAIL=8` / `FOOT_MOTION_FAIL=0.12` fail, `FOOT_SHIFT_WARN=10` / `FOOT_MOTION_WARN=0.22` warn — catches runs where both feet stay planted and the character only glides.
- `references/animation-rows.md`, `references/qa-rubric.md`, `SKILL.md`: document the running gait key poses, the action-priority rule, and the new running gait QA gate.
- `scripts/run_imagegen.py`: volcengine row canvas now respects Ark Seedream's 4,624,220 px area limit (`VOLC_MAX_AREA`), capping 1280-high strips at 3600x1280 instead of 3840x1280 (which the API rejected with `InvalidParameter: image area must be at most 4624220 pixels`).
- `scripts/derive_running_left_from_running_right.py`: mirror each frame cell in place instead of flipping the entire strip, preserving frame order (whole-strip flip also reversed the animation into a moonwalk and failed mirror comparison); `scripts/validate_atlas.py` mirror comparison now tolerates a 1px alignment rounding before warning.

### Fixed
- Green/chroma-coloured fringe around character outlines after background removal: opaque edge pixels that were partial blends with the key colour kept their key tint because they fell outside the old narrow soft-alpha band; they are now un-mixed, despilled, and gated by QA.
- Left/right running rows had no visible leg motion (feet planted, character sliding/upright standing pose copied from the description): running prompts now specify 8 keyframe poses with alternating legs/arms and forbid slide-running, and the new gait QA gate rejects stiff runs instead of letting them through.

## [1.0.0] - 2026-07-07

### Added
- `hatch-pet` skill: deterministic 6-step pipeline turning a character description (+ optional reference image) into an 8×9 desktop-pet sprite sheet (cell 192×208, atlas 1536×1872, transparent WebP) with `pet.json` + `spritesheet.webp`.
- `scripts/`: run preparation, imagegen orchestration (OpenAI-compatible relay / Volcengine Ark), frame extraction, frame & atlas QA, atlas composition, previews, packaging, repair queue.
- `references/`: asset contract, 9 animation-row spec, QA rubric.
- Three-language README (English default, 简体中文, 繁體中文) with agent-assisted install prompt for Pi Agent / Workbuddy.
- `AGENTS.md` conventions: commit & push after every change; tag + per-version summary on version bump.

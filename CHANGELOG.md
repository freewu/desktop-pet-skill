# Changelog

All notable changes to this project are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/); versions follow [SemVer](https://semver.org/).

## [Unreleased]

### Added
- WorkBuddy support: skill installs to `~/.workbuddy/skills/hatch-pet` (also `~/.codebuddy/skills`, `~/.agents/skills`); docs cover WorkBuddy usage and built-in `ImageGen` / `ImageEdit` image backend; `SKILL.md` adds `description_en`, `license`, and WorkBuddy install/invocation section.
- `scripts/install_skill.py`: install/update `hatch-pet` for Pi Agent / WorkBuddy / CodeBuddy / generic Agent Skills clients (`--target auto|all|pi|workbuddy|codebuddy|agents`, `--mode copy|link|clone`, `--dest`, `--dry-run`, `--check`, `--json`); copies `prompts/hatch-config.md` for Pi and verifies Python + Pillow + numpy.
- `/hatch-config` Pi slash command (`prompts/hatch-config.md`): configure `provider` / `model` / `access_key` (plus `base_url`, `edit_model`, `quality`, `timeout`) with `key=value` arguments, or run `show` / `test [--live]` / `clear`.
- `scripts/hatch_config.py`: key=value front-end over `scripts/image_config.py` (aliases `access_key` / `api_key` / `key`, standard `--provider` / `--model` / `--access-key` flags, `--config`, `--from`, `test` after set); never prints the raw key.

### Changed
- `scripts/image_config.py`: `set` now also accepts `--access-key` and config files use `access_key` as an api-key alias.
- `scripts/petlib.py` chroma keying: wider soft-alpha ramp (`KEY_TOL=44`, `KEY_SOFT=120`, low-alpha haze floor) plus new `despill_colours()` / `key_spill_mask()` that clamp the key-dominant channel(s) back to the reference channels (green key: `G <= max(R,B)`; magenta key: pull R/B down together); un-mixed foreground is despilled after alpha extraction. Eliminates the green fringe / halo left on anti-aliased opaque outline pixels (measured on a sample run: visible green-tinted pixels 6.0% → 0.02%, green-tinted opaque edge pixels 16.8% → 0.0%).
- `scripts/inspect_frames.py`: new QA gates for key-hue spill (`spill_pixels`, `edge_spill_pixels`) with `SPILL_WARN/FAIL` and `EDGE_SPILL_WARN/FAIL` thresholds.
- `references/qa-rubric.md`, `references/pet-contract.md`, `SKILL.md`: document the despill step and the new spill/fringe QA gates.

### Fixed
- Green/chroma-coloured fringe around character outlines after background removal: opaque edge pixels that were partial blends with the key colour kept their key tint because they fell outside the old narrow soft-alpha band; they are now un-mixed, despilled, and gated by QA.

## [1.0.0] - 2026-07-07

### Added
- `hatch-pet` skill: deterministic 6-step pipeline turning a character description (+ optional reference image) into an 8×9 desktop-pet sprite sheet (cell 192×208, atlas 1536×1872, transparent WebP) with `pet.json` + `spritesheet.webp`.
- `scripts/`: run preparation, imagegen orchestration (OpenAI-compatible relay / Volcengine Ark), frame extraction, frame & atlas QA, atlas composition, previews, packaging, repair queue.
- `references/`: asset contract, 9 animation-row spec, QA rubric.
- Three-language README (English default, 简体中文, 繁體中文) with agent-assisted install prompt for Pi Agent / Workbuddy.
- `AGENTS.md` conventions: commit & push after every change; tag + per-version summary on version bump.

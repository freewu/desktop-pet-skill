# Changelog

All notable changes to this project are documented in this file.
Format follows [Keep a Changelog](https://keepachangelog.com/); versions follow [SemVer](https://semver.org/).

## [1.0.0] - 2026-07-07

### Added
- `hatch-pet` skill: deterministic 6-step pipeline turning a character description (+ optional reference image) into an 8×9 desktop-pet sprite sheet (cell 192×208, atlas 1536×1872, transparent WebP) with `pet.json` + `spritesheet.webp`.
- `scripts/`: run preparation, imagegen orchestration (OpenAI-compatible relay / Volcengine Ark), frame extraction, frame & atlas QA, atlas composition, previews, packaging, repair queue.
- `references/`: asset contract, 9 animation-row spec, QA rubric.
- Three-language README (English default, 简体中文, 繁體中文) with agent-assisted install prompt for Pi Agent / Workbuddy.
- `AGENTS.md` conventions: commit & push after every change; tag + per-version summary on version bump.

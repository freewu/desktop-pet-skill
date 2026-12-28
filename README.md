# desktop-pet-skill

English | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md)

A **Pi Agent / Workbuddy** skill named **hatch-pet**: turn a one-line character description (plus an optional reference image) into an installable desktop-pet asset — a deterministic pipeline that produces an 8×9 sprite sheet (cell 192×208, total 1536×1872, transparent background, WebP) and emits `pet.json` + `spritesheet.webp`.

Image generation is delegated to your image tool (`imagine` or a configured OpenAI-compatible / Volcengine Ark endpoint); everything else — chroma-key matting, frame extraction, QA, atlas composition, previews, packaging — is done deterministically by the bundled Python scripts.

## Install

### Option A — let your agent install it (recommended)

Copy the prompt below into **Pi Agent** or **Workbuddy**:

```text
Install the skill "hatch-pet" from https://github.com/freewu/desktop-pet-skill
1. Clone the repo into ~/.pi/agent/skills/hatch-pet (for Pi Agent) or into Workbuddy's skills directory (for Workbuddy). If the repo already exists, pull instead.
2. Verify <skills-dir>/hatch-pet/SKILL.md exists and that each script under scripts/ is present.
3. Check Python 3.11+ with Pillow and numpy installed; install them if missing.
4. Report the final path and how to invoke the skill.
```

### Option B — manual install

Pi Agent (`~/.pi/agent/skills/hatch-pet`):

```bash
git clone https://github.com/freewu/desktop-pet-skill.git ~/.pi/agent/skills/hatch-pet
# already installed? update in place:
git -C ~/.pi/agent/skills/hatch-pet pull

# Windows alternative — directory junction so edits in the repo take effect immediately:
powershell -NoProfile -Command "New-Item -ItemType Junction -Path \"$env:USERPROFILE\.pi\agent\skills\hatch-pet\" -Target \"$(pwd)\""
```

Workbuddy / other Agent Skills clients: clone the repo (the directory containing `SKILL.md`) into the client's skills directory, or upload the whole folder as a skill.

## Requirements

```bash
python3 -c "import PIL, numpy; print(PIL.__version__, numpy.__version__)"
```

- Python 3.11+
- Pillow, numpy
- An image-generation backend, either:
  - Pi's image tool (e.g. the `imagine` extension), or
  - a configured endpoint: `python3 scripts/image_config.py set --provider openai|volcengine ...`

## Usage

In Pi Agent, invoke explicitly:

```text
/skill:hatch-pet
```

or just describe what you want — the skill triggers on: `hatch a pet`, `generate pet`, `codex pet`, `pet sprite sheet`, `宠物精灵表`.

Example:

```text
/skill:hatch-pet a small green dinosaur programmer wearing goggles, named Sprout
```

The skill runs a 6-step pipeline: prepare run → generate canonical base image → generate 9 animation row strips → extract/inspect/compose/validate → preview & package → repair loop on failed rows (max 3 rounds).

## Repository layout

```
SKILL.md          # skill entry point and full workflow
AGENTS.md         # contribution / release conventions
references/       # asset contract, animation-row spec, QA rubric
scripts/          # deterministic Python pipeline
CHANGELOG.md      # release notes
```

## License

[MIT](LICENSE)

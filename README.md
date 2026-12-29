# desktop-pet-skill

English | [简体中文](README.zh-CN.md) | [繁體中文](README.zh-TW.md)

A **Pi Agent / Workbuddy** skill named **hatch-pet**: turn a one-line character description (plus an optional reference image) into an installable desktop-pet asset — a deterministic pipeline that produces an 8×9 sprite sheet (cell 192×208, total 1536×1872, transparent background, WebP) and emits `pet.json` + `spritesheet.webp`.

Image generation is delegated to your image tool (Pi's `imagine`, WorkBuddy's built-in `ImageGen` / `ImageEdit`, or a configured OpenAI-compatible / Volcengine Ark endpoint); everything else — chroma-key matting, frame extraction, QA, atlas composition, previews, packaging — is done deterministically by the bundled Python scripts.

**Supported clients / skill directories:**

| Client | Skills directory |
| --- | --- |
| Pi Agent | `~/.pi/agent/skills/hatch-pet` |
| WorkBuddy (Tencent) | `~/.workbuddy/skills/hatch-pet` |
| CodeBuddy / generic Agent Skills | `~/.codebuddy/skills/hatch-pet`, `~/.agents/skills/hatch-pet` |

## Install

### Option A — let your agent install it (recommended)

Copy the prompt below into **Pi Agent** or **Workbuddy**:

```text
Install the skill https://github.com/freewu/desktop-pet-skill
```

Your agent will:
1. Clone the repo into ~/.pi/agent/skills/hatch-pet (Pi Agent) or ~/.workbuddy/skills/hatch-pet (WorkBuddy). If the repo already exists, pull instead. If the repo is already checked out locally, run: python3 scripts/install_skill.py --target auto
2. Verify <skills-dir>/hatch-pet/SKILL.md exists and that each script under scripts/ is present.
3. Check Python 3.11+ with Pillow and numpy installed; install them if missing.
4. For Pi Agent, copy <skills-dir>/hatch-pet/prompts/hatch-config.md into ~/.pi/agent/prompts/ so the /hatch-config slash command is available.
5. Report the final path and how to invoke the skill.

### Option B — one-command installer (from a local checkout)

```bash
python3 scripts/install_skill.py                    # auto-detect installed clients (Pi / WorkBuddy / CodeBuddy / ~/.agents)
python3 scripts/install_skill.py --target workbuddy # or: --target pi | all
python3 scripts/install_skill.py --mode link        # symlink / NTFS junction to this repo (edits take effect immediately)
python3 scripts/install_skill.py --mode clone       # git clone or git pull from the remote instead of copying files
python3 scripts/install_skill.py --check            # verify an existing installation
```

The installer copies the skill into the client's skills directory, copies `prompts/hatch-config.md` into `~/.pi/agent/prompts/` when Pi Agent is targeted, and checks Python 3.11+ with Pillow + numpy.

### Option C — manual install

WorkBuddy (`~/.workbuddy/skills/hatch-pet`):

```bash
git clone https://github.com/freewu/desktop-pet-skill.git ~/.workbuddy/skills/hatch-pet
# already installed? update in place:
git -C ~/.workbuddy/skills/hatch-pet pull

# Windows alternative — directory junction so edits in the repo take effect immediately:
powershell -NoProfile -Command "New-Item -ItemType Junction -Path \"$env:USERPROFILE\.workbuddy\skills\hatch-pet\" -Target \"$(pwd)\""
```

WorkBuddy loads user skills from `~/.workbuddy/skills/<name>/SKILL.md` (it also scans `~/.codebuddy/skills/` and `~/.agents/skills/`). No slash-command prompt is required; the skill is picked up from its `SKILL.md` frontmatter (`name` / `description` / `description_en`).

Pi Agent (`~/.pi/agent/skills/hatch-pet`):

```bash
git clone https://github.com/freewu/desktop-pet-skill.git ~/.pi/agent/skills/hatch-pet
# already installed? update in place:
git -C ~/.pi/agent/skills/hatch-pet pull

# Windows alternative — directory junction so edits in the repo take effect immediately:
powershell -NoProfile -Command "New-Item -ItemType Junction -Path \"$env:USERPROFILE\.pi\agent\skills\hatch-pet\" -Target \"$(pwd)\""

# enable the /hatch-config slash command in Pi Agent
mkdir -p ~/.pi/agent/prompts
cp ~/.pi/agent/skills/hatch-pet/prompts/hatch-config.md ~/.pi/agent/prompts/hatch-config.md
```

Other Agent Skills clients: clone the repo (the directory containing `SKILL.md`) into the client's skills directory, or upload the whole folder as a skill.

## Requirements

```bash
python3 -c "import PIL, numpy; print(PIL.__version__, numpy.__version__)"
```

- Python 3.11+
- Pillow, numpy
- An image-generation backend, either:
  - the client's image tool — Pi's `imagine` extension, or WorkBuddy's built-in `ImageGen` / `ImageEdit` tools — then register each output with `record_imagegen_result.py`, or
  - a configured endpoint: `/hatch-config provider=... model=... access_key=...` (or `python3 scripts/image_config.py set --provider openai|volcengine|aliyun ...`)

## Usage

In Pi Agent, invoke explicitly:

```text
/skill:hatch-pet
```

or just describe what you want — the skill triggers on: `hatch a pet`, `generate pet`, `codex pet`, `pet sprite sheet`, `宠物精灵表`.

In **WorkBuddy**, just describe the pet in chat (e.g. `生成宠物：一只绿色的小恐龙程序员，戴护目镜`) or explicitly reference the `hatch-pet` skill. WorkBuddy has no Pi-style `/hatch-config` slash command — configure the image backend by running `python3 scripts/hatch_config.py ...` (or let the agent use WorkBuddy's built-in `ImageGen` / `ImageEdit` tools and register the outputs).

Example:

```text
/skill:hatch-pet a small green dinosaur programmer wearing goggles, named Sprout
```

The skill runs a 6-step pipeline: prepare run → generate canonical base image → generate 9 animation row strips → extract/inspect/compose/validate → preview & package → repair loop on failed rows (max 3 rounds).

### Image backend config (`/hatch-config`)

Configure the image backend without editing env vars (stored in `~/.hatch-pet/image-config.json`, key masked on display):

```text
/hatch-config                                                                  # show current config
/hatch-config provider=volcengine model=doubao-seedream-4-0-250828 access_key=<ARK_KEY>
/hatch-config provider=aliyun model=qwen-image-3.0 access_key=<DASHSCOPE_API_KEY>
/hatch-config provider=aliyun model=wan2.7-image access_key=<DASHSCOPE_API_KEY> base_url=https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/api/v1
/hatch-config provider=openai model=gpt-image-2 access_key=<KEY> base_url=https://host/v1
/hatch-config test                                                             # auth probe (no image, no billing)
/hatch-config test --live                                                      # also generate one test image (billed)
/hatch-config clear
```

Without `model`, the existing/default model is kept; switching to `volcengine` / `aliyun` resets `base_url`/`model` to that provider's defaults. `aliyun` (aliases `qwen`, `wan`, `dashscope`, `百炼`, `千问`, `万象` …) covers Alibaba Cloud Model Studio Qwen-Image (`qwen-image-3.0-pro` / `qwen-image-3.0` / `qwen-image-2.1-*` / `qwen-image-2.0*`) and Wan (`wan2.7-image*`, `wan2.6-t2i`, `wan2.5-t2i-preview`, `wan2.2-t2i-*`, `wan2.1-t2i-*`, `wanx-v1`); model shorthands: `qwen` → `qwen-image-3.0`, `wan` → `wan2.7-image`, `wanx` → `wan2.6-t2i`. The same logic is available as `python3 scripts/hatch_config.py ...` and `python3 scripts/image_config.py ...`.

## Official website

The static project site lives in `docs/` — no build step, 5 languages (简体中文 / 繁體中文 / English / 日本語 / Español), light / dark themes, and a live 57-frame 8×9 sprite-sheet demo. Preview it locally with [just](https://github.com/casey/just):

```bash
just website        # serves docs/ at http://localhost:8000/
just website 8080   # custom port
```

## Repository layout

```
SKILL.md          # skill entry point and full workflow
AGENTS.md         # contribution / release conventions
references/       # asset contract, animation-row spec, QA rubric
prompts/          # Pi slash-command prompt templates (hatch-config.md)
scripts/          # deterministic Python pipeline (+ install_skill.py installer)
docs/             # official static website (5 languages, light / dark, live demo)
justfile          # local preview recipe: just website [port]
CHANGELOG.md      # release notes
```

## License

[MIT](LICENSE)

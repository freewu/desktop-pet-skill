# desktop-pet-skill

[English](README.md) | 简体中文 | [繁體中文](README.zh-TW.md)

支持 **Pi Agent / Workbuddy** 的 skill：**hatch-pet**。把一句话角色描述（+ 可选参考图）变成可安装的桌面宠物资产：一条确定性流水线产出 8×9 精灵表（cell 192×208，总尺寸 1536×1872，透明底 WebP），并生成 `pet.json` + `spritesheet.webp`。

图像生成交给你的图像工具（Pi 的 `imagine`、WorkBuddy 内置的 `ImageGen` / `ImageEdit`，或配置好的 OpenAI 兼容中转 / 火山方舟 Ark 端点）；其余工作——抠色、抽帧、QA、拼表、预览、打包——全部由内置 Python 脚本确定性完成。

**支持的客户端与 skills 目录：**

| 客户端 | skills 目录 |
| --- | --- |
| Pi Agent | `~/.pi/agent/skills/hatch-pet` |
| WorkBuddy（腾讯） | `~/.workbuddy/skills/hatch-pet` |
| CodeBuddy / 通用 Agent Skills | `~/.codebuddy/skills/hatch-pet`、`~/.agents/skills/hatch-pet` |

## 安装

### 方式一：让 Agent 帮你装（推荐）

把下面这句指令粘贴给 **Pi Agent** 或 **Workbuddy**：

```text
安装 skill https://github.com/freewu/desktop-pet-skill
```

Agent 会自动完成：
1. 将仓库克隆到 ~/.pi/agent/skills/hatch-pet（Pi Agent）或 ~/.workbuddy/skills/hatch-pet（WorkBuddy）；若已存在则改为 pull。如果本机已有仓库检出，直接运行：python3 scripts/install_skill.py --target auto
2. 确认 <skills-dir>/hatch-pet/SKILL.md 存在，且 scripts/ 下脚本齐全。
3. 检查 Python 3.11+ 与 Pillow、numpy 是否安装，缺失则安装。
4. 若目标是 Pi Agent，把 <skills-dir>/hatch-pet/prompts/hatch-config.md 复制到 ~/.pi/agent/prompts/，以启用 /hatch-config 斜杠指令。
5. 汇报最终路径以及如何调用该 skill。

### 方式二：一条命令安装（在本地仓库检出中执行）

```bash
python3 scripts/install_skill.py                    # 自动检测已安装的客户端（Pi / WorkBuddy / CodeBuddy / ~/.agents）
python3 scripts/install_skill.py --target workbuddy # 也可 --target pi | all
python3 scripts/install_skill.py --mode link        # 目录联接/软链到本仓库，改动即时生效
python3 scripts/install_skill.py --mode clone       # 改为从远端 git clone / git pull
python3 scripts/install_skill.py --check            # 校验已有安装是否完整
```

安装脚本会把 skill 复制到客户端的 skills 目录；目标是 Pi Agent 时同时把 `prompts/hatch-config.md` 复制到 `~/.pi/agent/prompts/`；并检查 Python 3.11+ 与 Pillow、numpy。

### 方式三：手动安装

WorkBuddy（`~/.workbuddy/skills/hatch-pet`）：

```bash
git clone https://github.com/freewu/desktop-pet-skill.git ~/.workbuddy/skills/hatch-pet
# 已安装过？原地更新：
git -C ~/.workbuddy/skills/hatch-pet pull

# Windows 备选：目录联接，改仓库即生效
powershell -NoProfile -Command "New-Item -ItemType Junction -Path \"$env:USERPROFILE\.workbuddy\skills\hatch-pet\" -Target \"$(pwd)\""
```

WorkBuddy 从 `~/.workbuddy/skills/<name>/SKILL.md` 加载用户 skill（同时也会扫描 `~/.codebuddy/skills/`、`~/.agents/skills/`），无需斜杠指令模板；技能根据 `SKILL.md` frontmatter（`name` / `description` / `description_en`）自动发现。

Pi Agent（`~/.pi/agent/skills/hatch-pet`）：

```bash
git clone https://github.com/freewu/desktop-pet-skill.git ~/.pi/agent/skills/hatch-pet
# 已安装过？原地更新：
git -C ~/.pi/agent/skills/hatch-pet pull

# Windows 备选：目录联接，改仓库即生效
powershell -NoProfile -Command "New-Item -ItemType Junction -Path \"$env:USERPROFILE\.pi\agent\skills\hatch-pet\" -Target \"$(pwd)\""

# 启用 Pi Agent 的 /hatch-config 斜杠指令
mkdir -p ~/.pi/agent/prompts
cp ~/.pi/agent/skills/hatch-pet/prompts/hatch-config.md ~/.pi/agent/prompts/hatch-config.md
```

其它 Agent Skills 客户端：把本仓库（包含 `SKILL.md` 的目录）克隆到其 skills 目录，或直接上传整个文件夹作为 skill。

## 依赖

```bash
python3 -c "import PIL, numpy; print(PIL.__version__, numpy.__version__)"
```

- Python 3.11+
- Pillow、numpy
- 图像生成后端（二选一）：
  - 客户端图像工具——Pi 的 `imagine` 扩展，或 WorkBuddy 内置 `ImageGen` / `ImageEdit`——每张出图用 `record_imagegen_result.py` 登记；
  - 配置好的端点：`/hatch-config provider=... model=... access_key=...`（或 `python3 scripts/image_config.py set --provider openai|volcengine|aliyun ...`）

## 使用

在 Pi Agent 中显式调用：

```text
/skill:hatch-pet
```

或直接描述需求，命中关键词即可触发：`hatch a pet`、`生成宠物`、`制作 Codex 宠物`、`codex pet`、`宠物精灵表`。

在 **WorkBuddy** 中：直接在对话里描述宠物（如 `生成宠物：一只绿色的小恐龙程序员，戴护目镜`）或显式引用 `hatch-pet` 技能即可。WorkBuddy 没有 Pi 的 `/hatch-config` 斜杠指令，请直接运行 `python3 scripts/hatch_config.py ...` 配置生图后端（或让 Agent 用内置 `ImageGen` / `ImageEdit` 出图并登记）。

示例：

```text
/skill:hatch-pet 一只绿色的小恐龙程序员，戴护目镜，名字叫 Sprout
```

流水线共 6 步：初始化 run → 生成基准角色图 → 并行生成 9 条动画行 strip → 抽帧/校验/拼表 → 预览与打包 → 失败行走修复队列（最多 3 轮）。

### 图像后端配置（`/hatch-config`）

用配置文件和斜杠指令管理生图后端，无需改环境变量（保存在 `~/.hatch-pet/image-config.json`，展示时自动脱敏）：

```text
/hatch-config                                                                  # 查看当前配置
/hatch-config provider=volcengine model=doubao-seedream-4-0-250828 access_key=<ARK_KEY>
/hatch-config provider=aliyun model=qwen-image-3.0 access_key=<DASHSCOPE_API_KEY>
/hatch-config provider=aliyun model=wan2.7-image access_key=<DASHSCOPE_API_KEY> base_url=https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/api/v1
/hatch-config provider=openai model=gpt-image-2 access_key=<KEY> base_url=https://host/v1
/hatch-config test                                                             # 鉴权探测（不出图、不计费）
/hatch-config test --live                                                      # 额外真出 1 张测试图（会计费）
/hatch-config clear
```

不传 `model` 时保留已有/默认模型；切换到 `volcengine` / `aliyun` 会重置为对应 provider 的默认 `base_url` 与模型。`aliyun`（别名 `qwen` / `wan` / `dashscope` / `百炼` / `千问` / `万象` 等）覆盖阿里云百炼千问 Qwen-Image（`qwen-image-3.0-pro` / `qwen-image-3.0` / `qwen-image-2.1-*` / `qwen-image-2.0*`）与万象 Wan（`wan2.7-image*`、`wan2.6-t2i`、`wan2.5-t2i-preview`、`wan2.2-t2i-*`、`wan2.1-t2i-*`、`wanx-v1`）；模型简写：`qwen` → `qwen-image-3.0`、`wan` → `wan2.7-image`、`wanx` → `wan2.6-t2i`。也可直接运行 `python3 scripts/hatch_config.py ...` 或 `python3 scripts/image_config.py ...`。

## 官方网站

静态项目官网位于 `docs/`：无构建步骤，支持 5 种语言（简体中文 / 繁體中文 / English / 日本語 / Español）、浅色 / 深色主题，以及 57 帧 8×9 精灵表实时演示。安装 [just](https://github.com/casey/just) 后可本地预览：

```bash
just website        # 在 http://localhost:8000/ 预览 docs/
just website 8080   # 指定端口
```

## 目录结构

```
SKILL.md          # skill 入口与完整工作流
AGENTS.md         # 开发 / 发版约定
references/       # 资产契约、动画行规格、QA 阈值
prompts/          # Pi 斜杠指令模板（hatch-config.md）
scripts/          # 确定性 Python 流水线（含 install_skill.py 安装脚本）
docs/             # 官方网站静态文件（5 语言、浅色 / 深色、实时演示）
justfile          # 本地预览命令：just website [port]
CHANGELOG.md      # 版本更新记录
```

## 许可

[MIT](LICENSE)

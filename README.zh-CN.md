# desktop-pet-skill

[English](README.md) | 简体中文 | [繁體中文](README.zh-TW.md)

支持 **Pi Agent / Workbuddy** 的 skill：**hatch-pet**。把一句话角色描述（+ 可选参考图）变成可安装的桌面宠物资产：一条确定性流水线产出 8×9 精灵表（cell 192×208，总尺寸 1536×1872，透明底 WebP），并生成 `pet.json` + `spritesheet.webp`。

图像生成交给你的图像工具（`imagine` 或配置好的 OpenAI 兼容中转 / 火山方舟 Ark 端点）；其余工作——抠色、抽帧、QA、拼表、预览、打包——全部由内置 Python 脚本确定性完成。

## 安装

### 方式一：让 Agent 帮你装（推荐）

把下面这段指令粘贴给 **Pi Agent** 或 **Workbuddy**：

```text
请安装 skill "hatch-pet"：https://github.com/freewu/desktop-pet-skill
1. 将仓库克隆到 ~/.pi/agent/skills/hatch-pet（Pi Agent）或 Workbuddy 的 skills 目录；若已存在则改为 pull。
2. 确认 <skills-dir>/hatch-pet/SKILL.md 存在，且 scripts/ 下脚本齐全。
3. 检查 Python 3.11+ 与 Pillow、numpy 是否安装，缺失则安装。
4. 若目标是 Pi Agent，把 <skills-dir>/hatch-pet/prompts/hatch-config.md 复制到 ~/.pi/agent/prompts/，以启用 /hatch-config 斜杠指令。
5. 汇报最终路径以及如何调用该 skill。
```

### 方式二：手动安装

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

Workbuddy / 其它 Agent Skills 客户端：把本仓库（包含 `SKILL.md` 的目录）克隆到其 skills 目录，或直接上传整个文件夹作为 skill。

## 依赖

```bash
python3 -c "import PIL, numpy; print(PIL.__version__, numpy.__version__)"
```

- Python 3.11+
- Pillow、numpy
- 图像生成后端（二选一）：
  - Pi 的图像工具（如 `imagine` 扩展）；
  - 配置好的端点：`/hatch-config provider=... model=... access_key=...`（或 `python3 scripts/image_config.py set --provider openai|volcengine ...`）

## 使用

在 Pi Agent 中显式调用：

```text
/skill:hatch-pet
```

或直接描述需求，命中关键词即可触发：`hatch a pet`、`生成宠物`、`制作 Codex 宠物`、`codex pet`、`宠物精灵表`。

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
/hatch-config provider=openai model=gpt-image-2 access_key=<KEY> base_url=https://host/v1
/hatch-config test                                                             # 鉴权探测（不出图、不计费）
/hatch-config test --live                                                      # 额外真出 1 张测试图（会计费）
/hatch-config clear
```

不传 `model` 时保留已有/默认模型；切换到 `volcengine` 会重置为 Ark 默认 `base_url` 与模型。也可直接运行 `python3 scripts/hatch_config.py ...` 或 `python3 scripts/image_config.py ...`。

## 目录结构

```
SKILL.md          # skill 入口与完整工作流
AGENTS.md         # 开发 / 发版约定
references/       # 资产契约、动画行规格、QA 阈值
prompts/          # Pi 斜杠指令模板（hatch-config.md）
scripts/          # 确定性 Python 流水线
CHANGELOG.md      # 版本更新记录
```

## 许可

[MIT](LICENSE)

# desktop-pet-skill

支持 Pi Agent / Workbuddy 的 codex pet 生成 skill：**hatch-pet**。

把角色描述（+ 可选参考图）通过确定性流水线打包成 8×9 精灵表宠物资产（cell 192×208，总尺寸 1536×1872，透明底 WebP），产出 `pet.json` + `spritesheet.webp`。

## 目录结构

```
SKILL.md              # skill 入口与完整工作流说明
references/           # 资产契约、9 行动画规格、QA 阈值
scripts/              # 确定性流水线（Python 3.11+，依赖 Pillow / numpy）
```

## 安装

### Pi Agent

把本仓库放到 skills 目录（复制或目录联接均可）：

```bash
# 方式一：目录联接（Windows，改仓库即生效）
powershell -NoProfile -Command "New-Item -ItemType Junction -Path \"$env:USERPROFILE\.pi\agent\skills\hatch-pet\" -Target \"$(pwd)\""

# 方式二：复制
cp -r . ~/.pi/agent/skills/hatch-pet
```

之后在 Pi 中用 `/skill:hatch-pet` 调用。

### Workbuddy / Agent Skills

将整个仓库（含 `SKILL.md`）放入其 skills 目录即可。

## 依赖

```bash
python3 -c "import PIL, numpy; print(PIL.__version__, numpy.__version__)"
```

图像生成后端：Pi 的 `imagine` 工具，或通过 `scripts/image_config.py set` 配置 OpenAI 兼容中转 / 火山方舟 Ark。

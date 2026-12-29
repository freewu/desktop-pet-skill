# 宠物资产契约

## 1. 精灵表（atlas）

| 项 | 值 |
| --- | --- |
| 网格 | 8 列 × 9 行 |
| 单元格 cell | 192 × 208 px |
| 总尺寸 | 1536 × 1872 px |
| 像素格式 | RGBA，非预乘 alpha |
| 打包格式 | WebP（lossless，`exact=True` 保留 alpha） |
| 单元格定位 | `x = col * 192`，`y = row * 208` |

- 行顺序与帧数见 `animation-rows.md`。
- 行内帧从第 0 列开始连续摆放；**未使用的格子必须 alpha 全为 0**（RGB 也置 0）。
- 角色轮廓在 192×208 的格子里必须清晰可读，建议占格子高度 70%–90%，四周留 4–8 px 安全边距，不允许贴边或溢出。

## 2. 中间产物（run 目录）

```
<run-dir>/
├── pet_request.json        # name / displayName / description / reference / chroma_key
├── run_config.json         # 契约常量 + 9 行规格（工具读取）
├── imagegen-jobs.json      # 任务清单：base + 9 条 row；状态、哈希、attempt、修复历史
├── layout_guide.png        # 8×9 整体布局参考图（仅参考，不得画进成品）
├── guides/<job-id>.png     # 单行 strip 布局参考（帧数 + 地面线）
├── prompts/<job-id>.md     # 每个任务的生成提示词
├── reference.<ext>         # 可选：用户上传的参考图
├── imagegen/<job-id>.png   # 已登记（recorded）的生成结果
├── imagegen/history/       # 旧尝试 / 被修复任务归档
├── raw/<job-id>.png        # run_imagegen.py 的原始出图（+ .meta.json 生成元数据）
├── decoded/frames/<row>/NN.png   # 抽帧后的 192×208 RGBA 帧
├── decoded/frames.json     # 每行抽帧元数据（来源哈希、缩放、并集框、告警）
├── decoded/mirror.json     # 若 running-left 由镜像派生，记录来源与哈希
├── inspection_report.json  # inspect_frames.py 输出
├── atlas.png               # 拼装后的 1536×1872 RGBA
├── atlas_meta.json         # 拼装记录
├── qa_report.json          # validate_atlas.py 输出（打包闸门）
├── contact_sheet.png       # 人工 QA 预览
├── videos/<row>.webp|gif   # 每行动画预览
└── packaged/pet.json       # 打包后的副本（供状态查询）
```

## 3. 安装产物（客户端）

安装目录：`${CODEX_HOME:-$HOME/.codex}/pets/<pet-id>/`

```
<pet-id>/
├── pet.json
└── spritesheet.webp
```

`pet.json` 字段（`package_custom_pet.py` 写入）：

```json
{
  "id": "sprout",
  "displayName": "Sprout",
  "description": "a small green coding companion",
  "spritesheetPath": "spritesheet.webp",
  "spec": {
    "cell": [192, 208],
    "cols": 8,
    "rows": 9,
    "atlas": [1536, 1872],
    "format": "webp",
    "animations": [
      { "row": 0, "name": "idle", "frames": 6 },
      { "row": 1, "name": "running-right", "frames": 8 }
    ]
  },
  "spritesheetSha256": "<sha256>",
  "installedAt": "2026-01-01T00:00:00"
}
```

- `spritesheetPath` 相对宠物目录；读取方应按宠物目录解析，不要写死绝对路径。
- 客户端 `/pet`（或等价命令）只负责显示已安装的宠物，**不负责生成**；生成的入口是本 skill。
- 重新安装同一 `pet-id` 需要 `package_custom_pet.py --force`（会整体替换目录）。

## 4. 背景与透明

- 生成阶段背景为单一纯色 chroma key（默认 `#00FF00`，角色主色偏绿时自动换 `#FF00FF`，可用 `--chroma-key` 指定）。
- 角色本体不能使用 chroma key 颜色（描边、眼睛高光同理），否则抠图会打洞。
- 抠图使用软 alpha + 颜色去污染（decontamination）+ 键色溢色抑制（despill），再清掉小连通域杂点；结果必须是**完全透明**背景，不能留半透明底色方块，也不能在描边/抗锯齿边缘残留偏键色的「绿边 / 毛边」。
- 若生成图本身已带 alpha（原生透明 PNG），可直接使用，脚本会自动识别。

---
name: hatch-pet
description: 把角色描述（可带参考图）通过一条确定性流水线打包成 8×9 精灵表宠物资产（cell 192×208，总尺寸 1536×1872，透明底，WebP），产出 pet.json + spritesheet.webp 并安装到宠物目录。当用户说 hatch a pet / 生成宠物 / 制作 Codex 宠物 / codex pet / 宠物精灵表 时使用此 skill；在 Pi 中也可用 /skill:hatch-pet 显式调用。
description_en: Turn a one-line character description (plus an optional reference image) into an installable 8×9 sprite-sheet desktop pet asset (cell 192×208, atlas 1536×1872, transparent WebP) via a deterministic pipeline that emits pet.json + spritesheet.webp. Use when the user says hatch a pet, generate pet, codex pet, or pet sprite sheet.
compatibility: 需要 Python 3.11+、Pillow、numpy；图像生成依赖客户端图像工具（Pi 的 imagine、WorkBuddy 的 ImageGen/ImageEdit 等）或配置好的 relay-imagegen / 火山方舟 Ark 端点。
license: MIT
metadata:
  version: "1.0.0"
  agent: pi
  also_compatible: workbuddy
---

# hatch-pet

这是一个 **Pi Agent / WorkBuddy skill**（兼容 Agent Skills 规范：Pi 用 `/skill:hatch-pet` 显式调用；WorkBuddy 中直接描述需求或引用 `hatch-pet` 技能）。把「一句话角色描述（+ 可选参考图）」变成可安装的宠物资产：**视觉生成委托给图像生成工具，其余全部由本 skill 的 Python 脚本确定性完成**（抠图、抽帧、校验、拼表、预览、打包）。脚本不会凭空画图，也不会补全角色。

## 安装位置与更新

| 客户端 | skills 目录 | 调用 |
| --- | --- | --- |
| Pi Agent | `~/.pi/agent/skills/hatch-pet` | `/skill:hatch-pet`；`/hatch-config`（需 `prompts/hatch-config.md` 复制到 `~/.pi/agent/prompts/`） |
| WorkBuddy | `~/.workbuddy/skills/hatch-pet` | 对话中直接描述（如「生成宠物」）或显式引用 `hatch-pet` 技能 |
| CodeBuddy / 通用 Agent Skills | `~/.codebuddy/skills/hatch-pet`、`~/.agents/skills/hatch-pet` | 让 Agent 加载 `hatch-pet` 技能 |

安装 / 更新一条命令（仓库内执行，自动识别已安装的客户端；也可 `--target workbuddy|pi|all`，`--mode link` 做目录联接便于开发）：

```bash
python3 scripts/install_skill.py                  # 自动检测目标并安装/更新
python3 scripts/install_skill.py --target workbuddy
python3 scripts/install_skill.py --check          # 校验安装是否完整
```

WorkBuddy 不提供 Pi 的 `/hatch-config` 斜杠指令，Agent 直接运行 `python3 $S/hatch_config.py ...` 即可（见下文）。

## 一句话结论

`hatch-pet` 是一条 6 步流水线：`prepare_pet_run` → 生成基准角色图 → 并行生成 9 条动画 strip → `extract/inspect/compose/validate` → `package`。中间任何一行 QA 不过，走 `queue_pet_repairs` 只重生成那一行。

- 资产契约（尺寸、行协议、`pet.json`）：`references/pet-contract.md`
- 9 行动画规格：`references/animation-rows.md`
- QA 阈值与修复轮次：`references/qa-rubric.md`

## 前置条件

```bash
python3 -c "import PIL, numpy; print(PIL.__version__, numpy.__version__)"   # 需要 Pillow + numpy
```

图像生成后端（二选一，脚本本身不调任何图像 API 时交 `record_imagegen_result.py`；否则由 `run_imagegen.py` 按配置驱动下方三种 provider）：

1. 客户端自带的图像工具（Pi 的 `imagine` 扩展；WorkBuddy 的 `ImageGen` / `ImageEdit` 内置工具；或任何可用的图像生成工具/脚本），生成后交 `record_imagegen_result.py` 登记。WorkBuddy 中每次出图后把结果保存到本地文件（如 `$RUN/out/base.png`）再登记；
2. `run_imagegen.py` 批量驱动，按 `image-config` 里的 `provider` 自动分派：
   - `openai`（默认）：`relay-imagegen` CLI，读取项目配置 / `~/.hatch-pet/image-config.json` 里的 `api_key` / `base_url` / `model`，也兼容 Codex config/auth、cc-switch，**不需要环境变量**；
   - `volcengine`：火山方舟 Ark Seedream / SeedEdit 生图（本 skill 自带 `volc_imagegen.py`，调 `POST <base_url>/images/generations`，同样只读配置文件）；
   - `aliyun`：阿里云百炼 / DashScope 生图（本 skill 自带 `aliyun_imagegen.py`，支持千问 Qwen-Image `qwen-image-3.0-pro` / `qwen-image-3.0` / `qwen-image-2.1-*` / `qwen-image-2.0*` 与万象 Wan `wan2.7-image-pro` / `wan2.7-image` / `wan2.6-t2i` / `wan2.5-t2i-preview` / `wan2.2-t2i-*` / `wan2.1-t2i-*` / `wanx-v1`；默认 `base_url=https://dashscope.aliyuncs.com/api/v1`，也支持业务空间专属域名 `https://{WorkspaceId}.{region}.maas.aliyuncs.com/api/v1`，只读配置文件）。

下文 `$S` 指本 skill 的 `scripts/` 绝对路径，`$RUN` 指本次 run 目录。

### /hatch-config 与 image-config 指令（图像配置）

统一管理 `~/.hatch-pet/image-config.json`（字段：`provider` / `api_key` / `base_url` / `model` / `edit_model` / `quality` / `timeout`）。

**在 Pi 中直接输入 `/hatch-config`**（由 `~/.pi/agent/prompts/hatch-config.md` 提供，底层调用 `scripts/hatch_config.py`）；WorkBuddy / 其它客户端直接运行等价的 `python3 $S/hatch_config.py ...`：

```text
/hatch-config                                       # 显示当前配置（key 脱敏）
/hatch-config provider=volcengine model=doubao-seedream-4-0-250828 access_key=<ARK_KEY>
/hatch-config provider=aliyun model=qwen-image-3.0 access_key=<DASHSCOPE_API_KEY>
/hatch-config provider=aliyun model=wan2.7-image access_key=<DASHSCOPE_API_KEY> base_url=https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/api/v1
/hatch-config provider=openai model=gpt-image-2 access_key=<KEY> base_url=https://host/v1
/hatch-config test                                  # 鉴权探测（不出图、不计费）
/hatch-config test --live                           # 额外真出 1 张测试图（会计费）
/hatch-config clear
```

- 键值语法：`provider=` / `model=` / `access_key=`（也接受 `api_key=` / `key=`）/ `base_url=` / `edit_model=` / `quality=` / `timeout=`；只写部分键即为部分更新。
- 等价命令行（也可以用标准 `--provider` / `--api-key` / `--access-key` / `--model` 等 flag）：
  `python3 $S/hatch_config.py provider=volcengine model=doubao-seedream-4-0-250828 access_key=<ARK_KEY>`
- 未传 `model` 时沿用已有值；`provider` 切换为 `volcengine` / `aliyun` 会自动使用对应默认 `base_url` 与默认模型。`provider` 也接受别名：`aliyun` / `dashscope` / `bailian` / `百炼` / `阿里云` / `通义` / `qwen` / `千问` / `wan` / `万象` / `万相` 都映射到 `aliyun`；`aliyun` 的模型简写：`qwen` → `qwen-image-3.0`、`wan` → `wan2.7-image`、`wanx` → `wan2.6-t2i`。

也能直接使用 `image_config.py`：

```bash
# OpenAI 兼容中转（relay-imagegen）
python3 $S/image_config.py set --api-key sk-... --base-url https://host/v1 [--model gpt-image-2]
python3 $S/image_config.py set --from /path/to/.secrets/config.json   # 从已有项目配置导入

# 火山方舟 Volcengine Ark（Seedream 文生图 / SeedEdit 图生图）
python3 $S/image_config.py set --provider volcengine --api-key <ARK_API_KEY>
# → base_url 默认 https://ark.cn-beijing.volces.com/api/v3
# → model 默认 doubao-seedream-4-0-250828；可加 --model / --edit-model 覆盖
python3 $S/image_config.py set --provider volcengine --api-key <KEY> \
    --model doubao-seedream-4-0-250828 --edit-model doubao-seededit-3-0-i2i-250628

# 阿里云百炼（千问 Qwen-Image / 万象 Wan 文生图）
python3 $S/image_config.py set --provider aliyun --api-key <DASHSCOPE_API_KEY>
# → base_url 默认 https://dashscope.aliyuncs.com/api/v1
# → model 默认 qwen-image-3.0；可加 --model wan2.7-image / wan2.6-t2i / wan2.5-t2i-preview 等
# 业务空间专属域名（推荐）与地域 API Key 需匹配：
python3 $S/image_config.py set --provider aliyun --api-key <KEY> \
    --base-url https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/api/v1 --model qwen-image-3.0

python3 $S/image_config.py show          # 当前生效配置（key 脱敏）+ 来源；--json 可机读
python3 $S/image_config.py test          # openai: GET <base_url>/models；volcengine/aliyun: 用一个假模型名 POST 探测鉴权（不出图、不计费）
python3 $S/image_config.py test --live   # 额外真实出 1 张测试图（openai/aliyun 1024x1024 / volcengine 及 wan2.5/2.6 为 1280x1280）
python3 $S/image_config.py clear         # 删除 ~/.hatch-pet/image-config.json
```

- `provider` 未显式给出时：`base_url` 命中 `dashscope` / `aliyuncs.com` / `maas.aliyun` / `bailian` 或模型名是 `qwen-image*` / `wan*` / `wanx*` / `z-image*` 会自动判为 `aliyun`；`base_url` 命中 `volces.com` / `volcengine` / `ark.cn-` 判为 `volcengine`；其余 `openai`；`--provider` 切换时会把 `base_url` / `model` 重置为新 provider 的默认值。
- 火山方舟尺寸约束：宽高均在 1280–4096 之间、比例 ≤ 3:1，因此 `run_imagegen.py` 对 volcengine 自动使用 base `1280x1280`、行条带最大 `3600x1280`（受 1280 最小边、3:1 比例与 4624220 像素面积上限共同约束）；行任务的参考图（base + guide）放入请求的 `image` 字段，模型优先取 `edit_model`。
- 阿里云百炼协议与尺寸：同步模型（千问 `qwen-image-*`、`wan2.6-t2i`、`wan2.7-*`）走 `POST <base_url>/services/aigc/multimodal-generation/generation`（DashScope 尺寸格式 `宽*高`，参考图以 data URI 放入 `input.messages[].content[]`）；`wan2.5` 及更早与 `wanx-*` 走异步 `POST /services/aigc/text2image/image-synthesis`（带 `X-DashScope-Async: enable`，再轮询 `GET /tasks/{task_id}`），纯文生图、不接受参考图（`run_imagegen.py` 会给出告警并忽略参考图；需要图生图请换 `qwen-image-2.1+` / `qwen-image-3.x` / `wan2.7-*`，或设置 `edit_model` 为支持参考图的模型）。`run_imagegen.py` 默认尺寸：`qwen-image-*` 与 `wan2.7-*` base `1024x1024` / 行 `3072x1024`；`wan2.5`/`wan2.6` base `1280x1280` / 行 `2400x800`；`wan2.2`/`wan2.1`/`wanx-*` base `1024x1024` / 行 `1440x512`。
- 阿里云 Key 与地域：不同地域（北京 / 新加坡等）的 API Key 与 `base_url` 不可混用；默认 `https://dashscope.aliyuncs.com/api/v1` 为北京旧域名，仍可用。`base_url` 传 `https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com` 或 `.../compatible-mode/v1` 时会自动规范化为 `.../api/v1`。`api_key` 同时识别 `DASHSCOPE_API_KEY` / `dashscope_api_key` 等字段导入。
- `run_imagegen.py` 在未显式传 `--config` / `--from-codex` / `--from-ccswitch` 时**会自动使用** `~/.hatch-pet/image-config.json`（或 `HATCH_PET_IMAGEGEN_CONFIG` 指向的文件）；`show`/`test` 的发现顺序：`--config` → 环境变量 → `~/.hatch-pet/image-config.json` → 当前目录 `photo/api_key.json`、`.secrets/{image_api,relay_imagegen,image_config,config}.json` → relay skill 私有配置 → relay 全局配置 → Codex config.toml/auth.json（会提示其对话网关未必支持图像模型）。

## 工作流

### 1. 初始化 run

```bash
python3 $S/prepare_pet_run.py --name sprout --description "一只绿色的小恐龙程序员，戴护目镜" \
  [--display-name "Sprout"] [--reference /path/ref.png] [--out /path/runs] [--force]
```

产出：`pet_request.json`、`run_config.json`、`imagegen-jobs.json`（`base` + 9 条 `row-XX-<name>`）、`layout_guide.png`、`guides/<job>.png`、`prompts/<job>.md`。
脚本会自动选 chroma key（默认 `#00FF00`，角色主色偏绿时换 `#FF00FF`）；也可 `--chroma-key` 指定。
把输出里的 `run_dir` 记为 `$RUN`。

### 2. 生成基准角色图（canonical base）

读取 `$RUN/prompts/base.md`，用你的**图像生成后端**生成一张基准角色图（建议 1024×1024）：

- 用 Pi 图像工具（如 `imagine`）：生成后保存为本地文件（如 `$RUN/out/base.png`），继续登记；
- 只有项目配置文件：用 `run_imagegen.py` 出图（按 `image-config` 的 `provider` 自动走 `relay-imagegen` 或火山方舟 `volc_imagegen.py`，出图到 `raw/base.png` 并自动登记；未先 `image-config set` 时用 `--config /path/to/.secrets/config.json` 指定）：

```bash
python3 $S/run_imagegen.py --run-dir $RUN --job base \
  [--config /path/to/.secrets/config.json] [--model gpt-image-2] [--base-size 1024x1024]
```

登记命令（两路径都需要）：

```bash
python3 $S/record_imagegen_result.py --run-dir $RUN --job base --image $RUN/out/base.png
```

这行之后，`imagegen/base.png` 就是所有动画行的唯一角色锚点（`depends_on: ["base"]`）。

### 3. 并行生成 9 条动画行 strip

读取 `$RUN/prompts/row-XX-<name>.md`，**每条行任务必须 grounded**：把引导图 `guides/row-XX-<name>.png`（分格 + 地面线参考）和 `imagegen/base.png`（角色锚点）作为参考图一起提供给图像工具，提示词里明确「参考图的分格线/数字/文字绝对不能出现在结果里」。

9 条行任务彼此独立，可以**并行**（例如用 `multi_dispatch` 多 Agent 同时生成，或逐条调用图像工具）。生成完逐条登记：

```bash
python3 $S/record_imagegen_result.py --run-dir $RUN --job row-00-idle --image /path/idle.png
```

行图输出画幅默认 `3072x1024`（openai 后端）或最大 `3600x1280`（volcengine 后端：Seedream 最小边 1280、最大面积 4624220 像素），约 3:1，提示词里已要求把 N 帧**等距铺满整幅宽度**、每帧水平居中。用 `run_imagegen.py` 一条命令跑完所有待生成的 pending 行（会跳过可镜像的 `running-left`，已登记的 job 不会重复生成）：

```bash
python3 $S/run_imagegen.py --run-dir $RUN [--config /path/to/.secrets/config.json] [--no-guides] [--size 3072x1024] [--dry-run]
```

参考图：base 永远带上 `imagegen/base.png`；`guides/<job>.png` 默认也作为布局参考传给后端（openai 传 `--image`；volcengine 写入请求的 `image` 字段，模型优先用 `edit_model`；`--no-guides` 可关）；用户参考图默认不带，`--with-user-ref` 可开。

**`running-left` 的镜像策略**：待 `row-01-running-right` 登记完成后，目检角色是否**镜像安全**（无文字/数字、无单侧道具、无反方向光照/阴影、无不对称配饰）。

- 安全 → 用镜像派生，不调用图像工具：
  ```bash
  python3 $S/derive_running_left_from_running_right.py --run-dir $RUN --confirm-symmetric
  ```
- 不安全 → 照常读 `prompts/row-02-running-left.md` 生成并登记。

也可以用 `generate_pet_images.py --run-dir $RUN` 打印当前待生成的 job 清单、参考图与 `record` 命令（不调用图像 API），生成动作本身必须由你完成。

### 4. 抽帧 → 校验 → 拼表

```bash
python3 $S/extract_strip_frames.py --run-dir $RUN            # 全部行；或 --row idle 单行
python3 $S/inspect_frames.py        --run-dir $RUN            # 帧级 QA → inspection_report.json
python3 $S/compose_atlas.py         --run-dir $RUN            # 拼 1536×1872 atlas.png
python3 $S/validate_atlas.py        --run-dir $RUN            # 契约 QA → qa_report.json
```

抽帧说明：脚本会抠掉 chroma key（软 alpha + 颜色反解 + 键色溢色抑制 despill + 清杂点）、把 strip 按帧数等分，并按**帧中位尺寸**定标（保证 9 行角色大小一致），再按整行内容并集钳制后共享同一缩放与偏移、底对齐到地面基线（保留跳跃高度/跑步起伏，不裁切）。三种硬失败会直接判该行 fail：抠图失败（四角仍不透明，chroma key 不对）、**排布校验不过**（某等分列内容量远低于中位数，或内容跨过等分边界 → 帧没铺满画幅/挤在一起/跨格重叠）、**奔跑行脚部不动**（`running-right` / `running-left` 的脚部剪影 `foot_motion` / `foot_shift` 低于阈值，说明生成成了双脚钉死原地滑行）。

奔跑行提示词内置 8 帧逐帧姿势（前后交替迈步、屈膝抬脚、身体起伏、手臂反摆）并声明「动作优先」：角色描述里的「正面站立 / 双手自然垂放」只适用于基准图与待机行，奔跑行必须侧身朝跑动方向并完全替换四肢姿势；如果生成结果仍像站姿滑行，`queue_pet_repairs.py --note` 里强调「双腿前后交替迈步、抬脚离地、不要双脚并拢」重生成该行。

### 5. 预览与打包

```bash
python3 $S/make_contact_sheet.py      --run-dir $RUN          # contact_sheet.png（人工 QA）
python3 $S/render_animation_videos.py --run-dir $RUN          # videos/<row>.webp + .gif
python3 $S/package_custom_pet.py      --run-dir $RUN [--force] [--pets-dir DIR]
```

打包产物默认落到 `${CODEX_HOME:-~/.codex}/pets/<pet-id>/`：`pet.json` + `spritesheet.webp`。打包前会强制检查 `qa_report.json valid=true` 且 atlas 未被替换（`--skip-qa` 仅供调试，不要用于交付）。

一次跑完尾部全部步骤（含可选安装）：

```bash
python3 $S/finalize_pet_run.py --run-dir $RUN [--install] [--skip-videos] [--force-package]
```

### 6. 修复分支

`inspect_frames.py` 或 `validate_atlas.py` 有 fail 时：

```bash
python3 $S/queue_pet_repairs.py --run-dir $RUN [--note "额外要求"]
```

脚本会把失败行的旧 strip 归档到 `imagegen/history/`、清掉该行解码帧、`attempt += 1`、状态重置为 `pending`，并写出 `prompts/<job>.repair<N>.md`（原提示词 + 具体缺陷清单 + 针对性修正要求）。
然后只重生成这些 job：读修复提示词 → 用图像工具生成 → `record_imagegen_result.py` → 回到第 4 步。用 relay 后端时 `run_imagegen.py --run-dir $RUN` 会优先使用 `prompts/<job>.repair<N>.md`（任务仍为 pending）并自动登记。
最多 3 轮自动修复；仍失败就停下来向用户汇报失败行、每轮 issue 与建议（换参考图 / 改写描述 / 换 chroma key）。

### 状态查询

```bash
python3 $S/pet_job_status.py --run-dir $RUN [--json]
```

输出当前阶段（prepared / generating / extracting / composed / validated / packaged / qa_failed）、每个 job 的状态、失败行与下一步命令。

## 工具

| 脚本 | 作用 |
| --- | --- |
| `prepare_pet_run.py` | 初始化 run：请求、配置、任务清单、布局参考图、提示词 |
| `record_imagegen_result.py` | 登记一次图像生成结果（复制、哈希、尺寸、早期排布校验告警） |
| `run_imagegen.py` | 按配置 provider 批量出图并自动登记（openai → relay-imagegen；volcengine → volc_imagegen.py；支持 `--dry-run`） |
| `hatch_config.py` | `/hatch-config` 指令前端：`provider=... model=... access_key=...`、`show` / `test [--live]` / `clear`；转调 `image_config.py` |
| `install_skill.py` | 安装/更新 skill 到 Pi Agent、WorkBuddy（`~/.workbuddy/skills`）、CodeBuddy、通用 `~/.agents/skills`（`--mode copy\|link\|clone`、`--check`、`--dry-run`） |
| `image_config.py` | `image-config` 指令：`set`（`--provider openai\|volcengine`、`--access-key` 别名）/ `show` / `test [--live]` / `clear` 图像配置 |
| `volc_imagegen.py` | 火山方舟 Ark 生图客户端（Seedream 文生图 / SeedEdit 图生图），由 `run_imagegen.py` / `image_config.py test --live` 调用 |
| `derive_running_left_from_running_right.py` | `running-left` 镜像派生（需 `--confirm-symmetric`） |
| `pet_job_status.py` | run 状态 / 阶段 / 下一步 |
| `extract_strip_frames.py` | strip → 192×208 帧（抠图、等分、行级归一并保留位移） |
| `inspect_frames.py` | 帧级 QA（尺寸、覆盖率、裁切、色边、杂点、一致性） |
| `compose_atlas.py` | 组装 8×9 atlas（未用格子保持全透明） |
| `validate_atlas.py` | 契约校验（尺寸、空格全透明、帧一致性、镜像一致性、过期 atlas） |
| `make_contact_sheet.py` | 人工 QA 预览图 |
| `render_animation_videos.py` | 每行动画预览（animated WebP + GIF） |
| `package_custom_pet.py` | 安装到 `${CODEX_HOME:-~/.codex}/pets/<id>/`（`pet.json` + `spritesheet.webp`） |
| `queue_pet_repairs.py` | 失败行入修复队列 + 生成修复提示词 |
| `finalize_pet_run.py` | 尾部流水线一键执行（可选 `--install`） |
| `generate_pet_images.py` | 列出待生成 job、参考图与提示词路径（不调用图像 API） |
| `import_single_frames.py` | 兜底：把逐帧单图导入为该行动画 |
| `petlib.py` | 共享常量与工具（契约、抠图、缩放、布局图） |

## 边界约定（硬约束，不可协商）

- 脚本**不能**画图、补全角色、伪造像素；**唯一**允许的派生是确认对称安全后的 `running-left` 水平镜像。
- 图像生成由 Pi 图像工具或项目配置驱动的 `relay-imagegen` / 火山方舟 Ark（`volc_imagegen.py`）完成；凭据只从项目配置文件/CLI 配置读取（`/hatch-config` / `image-config` / `run_imagegen.py --config`），不强迫用户设 `OPENAI_API_KEY` 或 `ARK_API_KEY`。
- 透明背景是契约：chroma key 要抠干净（无半透明残底、无杂点、无描边键色溢色/绿边），未使用格子必须完全透明。
- 风格硬约束（写进每个提示词）：轮廓在 192×208 可读；统一配色/比例/道具；禁止漂浮特效、文字、分格线、阴影、光晕、地面。
- 一次 run 只产出一个宠物；目录名即 `pet-id`（slug）。
- 不通过 QA 的 atlas 不允许打包；`--skip-qa` 只用于本地调试。
- 不负责客户端：`/pet` 之类的唤醒/显示命令是 App 的能力，本 skill 只交付 `pet.json` + `spritesheet.webp`。

## 常见失败与处理

| 现象 | 原因 | 处理 |
| --- | --- | --- |
| `strip layout check failed ... not spread evenly` / `content crosses equal-cell boundaries` | 帧没铺满画幅宽度、挤在中间、或跨格重叠 | 重生成该行（修复提示词已强调等距铺满整幅宽度）；或改用 `import_single_frames.py` 逐帧导入 |
| `cell almost fully opaque` / 透明化 < 5% | chroma key 选错或背景不是纯色 | `--chroma-key` 或 `queue_pet_repairs` 时在 `--note` 里强调纯色背景 |
| `content touches cell border` | 角色太大 / 帧重叠 | 该行重生成，提示词强调留白与单帧完整 |
| `unused cell is not fully transparent` | strip 里有残影 / 分格线 | 该行重生成，强调禁止残影与线框 |
| 目检发现角色不一致 | row 任务没 grounded 到 base 参考 | 重生成该行，把 `imagegen/base.png` 作为主参考图 |
| `atlas differs from decoded frames` | 抽帧后没重新 compose | 重跑 `compose_atlas.py` 再 `validate_atlas.py` |

**分帧兜底**：若图像工具实在无法产出长条 strip，可为该行逐帧生成单张图（192:208 比例，文件名按 `00.png`、`01.png`… 排序即动画顺序），然后导入：

```bash
python3 $S/import_single_frames.py --run-dir $RUN --row idle --frames-dir /path/to/frames
```

导入会走同样的抠图 + 行级归一（共享缩放/偏移，保留帧间位移），之后照常 `inspect_frames → compose_atlas → validate_atlas`。

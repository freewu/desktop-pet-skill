# desktop-pet-skill

[English](README.md) | [简体中文](README.zh-CN.md) | 繁體中文

支援 **Pi Agent / Workbuddy** 的 skill：**hatch-pet**。把一句角色描述（+ 可選參考圖）變成可安裝的桌面寵物資產：一條確定性流水線產出 8×9 精靈表（cell 192×208，總尺寸 1536×1872，透明底 WebP），並輸出 `pet.json` + `spritesheet.webp`。

圖像生成交給你的圖像工具（Pi 的 `imagine`、WorkBuddy 內建的 `ImageGen` / `ImageEdit`，或設定好的 OpenAI 相容中轉 / 火山方舟 Ark 端點）；其餘工作——去背、抽幀、QA、拼表、預覽、打包——全部由內建 Python 腳本確定性完成。

**支援的用戶端與 skills 目錄：**

| 用戶端 | skills 目錄 |
| --- | --- |
| Pi Agent | `~/.pi/agent/skills/hatch-pet` |
| WorkBuddy（騰訊） | `~/.workbuddy/skills/hatch-pet` |
| CodeBuddy / 通用 Agent Skills | `~/.codebuddy/skills/hatch-pet`、`~/.agents/skills/hatch-pet` |

## 安裝

### 方式一：讓 Agent 幫你安裝（推薦）

把下面這句指令貼給 **Pi Agent** 或 **Workbuddy**：

```text
安裝 skill https://github.com/freewu/desktop-pet-skill
```

Agent 會自動完成：
1. 將倉庫 clone 到 ~/.pi/agent/skills/hatch-pet（Pi Agent）或 ~/.workbuddy/skills/hatch-pet（WorkBuddy）；若已存在則改為 pull。如果本機已有倉庫檢出，直接執行：python3 scripts/install_skill.py --target auto
2. 確認 <skills-dir>/hatch-pet/SKILL.md 存在，且 scripts/ 下腳本齊全。
3. 檢查 Python 3.11+ 與 Pillow、numpy 是否已安裝，缺少則安裝。
4. 若目標是 Pi Agent，把 <skills-dir>/hatch-pet/prompts/hatch-config.md 複製到 ~/.pi/agent/prompts/，以啟用 /hatch-config 斜線指令。
5. 回報最終路徑以及如何呼叫該 skill。

### 方式二：一鍵安裝（在本地倉庫檢出中執行）

```bash
python3 scripts/install_skill.py                    # 自動偵測已安裝的用戶端（Pi / WorkBuddy / CodeBuddy / ~/.agents）
python3 scripts/install_skill.py --target workbuddy # 也可 --target pi | all
python3 scripts/install_skill.py --mode link        # 目錄聯接/符號連結到本倉庫，改動即時生效
python3 scripts/install_skill.py --mode clone       # 改為從遠端 git clone / git pull
python3 scripts/install_skill.py --check            # 校驗既有安裝是否完整
```

安裝腳本會把 skill 複製到用戶端的 skills 目錄；目標為 Pi Agent 時同時把 `prompts/hatch-config.md` 複製到 `~/.pi/agent/prompts/`；並檢查 Python 3.11+ 與 Pillow、numpy。

### 方式三：手動安裝

WorkBuddy（`~/.workbuddy/skills/hatch-pet`）：

```bash
git clone https://github.com/freewu/desktop-pet-skill.git ~/.workbuddy/skills/hatch-pet
# 已安裝過？原地更新：
git -C ~/.workbuddy/skills/hatch-pet pull

# Windows 備選：目錄聯接，改倉庫即生效
powershell -NoProfile -Command "New-Item -ItemType Junction -Path \"$env:USERPROFILE\.workbuddy\skills\hatch-pet\" -Target \"$(pwd)\""
```

WorkBuddy 從 `~/.workbuddy/skills/<name>/SKILL.md` 載入使用者 skill（同時也會掃描 `~/.codebuddy/skills/`、`~/.agents/skills/`），無需斜線指令範本；技能會依 `SKILL.md` frontmatter（`name` / `description` / `description_en`）自動發現。

Pi Agent（`~/.pi/agent/skills/hatch-pet`）：

```bash
git clone https://github.com/freewu/desktop-pet-skill.git ~/.pi/agent/skills/hatch-pet
# 已安裝過？原地更新：
git -C ~/.pi/agent/skills/hatch-pet pull

# Windows 備選：目錄聯接，改倉庫即生效
powershell -NoProfile -Command "New-Item -ItemType Junction -Path \"$env:USERPROFILE\.pi\agent\skills\hatch-pet\" -Target \"$(pwd)\""

# 啟用 Pi Agent 的 /hatch-config 斜線指令
mkdir -p ~/.pi/agent/prompts
cp ~/.pi/agent/skills/hatch-pet/prompts/hatch-config.md ~/.pi/agent/prompts/hatch-config.md
```

其他 Agent Skills 用戶端：把本倉庫（包含 `SKILL.md` 的目錄）clone 到其 skills 目錄，或直接上傳整個資料夾作為 skill。

## 依賴

```bash
python3 -c "import PIL, numpy; print(PIL.__version__, numpy.__version__)"
```

- Python 3.11+
- Pillow、numpy
- 圖像生成後端（二選一）：
  - 用戶端圖像工具——Pi 的 `imagine` 擴充，或 WorkBuddy 內建 `ImageGen` / `ImageEdit`——每張出圖用 `record_imagegen_result.py` 登記；
  - 設定好的端點：`/hatch-config provider=... model=... access_key=...`（或 `python3 scripts/image_config.py set --provider openai|volcengine|aliyun ...`）

## 使用

在 Pi Agent 中明確呼叫：

```text
/skill:hatch-pet
```

或直接描述需求，命中關鍵詞即可觸發：`hatch a pet`、`生成寵物`、`製作 Codex 寵物`、`codex pet`、`寵物精靈表`。

在 **WorkBuddy** 中：直接在對話裡描述寵物（如 `生成寵物：一隻綠色的小恐龍程式設計師，戴護目鏡`）或明確引用 `hatch-pet` 技能即可。WorkBuddy 沒有 Pi 的 `/hatch-config` 斜線指令，請直接執行 `python3 scripts/hatch_config.py ...` 設定生圖後端（或讓 Agent 用內建 `ImageGen` / `ImageEdit` 出圖並登記）。

範例：

```text
/skill:hatch-pet 一隻綠色的小恐龍程式設計師，戴護目鏡，名字叫 Sprout
```

流水線共 6 步：初始化 run → 生成基準角色圖 → 並行生成 9 條動畫列 strip → 抽幀/校驗/拼表 → 預覽與打包 → 失敗列進修復佇列（最多 3 輪）。

### 圖像後端設定（`/hatch-config`）

用設定檔與斜線指令管理生圖後端，不需改環境變數（儲存於 `~/.hatch-pet/image-config.json`，顯示時自動脫敏）：

```text
/hatch-config                                                                  # 檢視目前設定
/hatch-config provider=volcengine model=doubao-seedream-4-0-250828 access_key=<ARK_KEY>
/hatch-config provider=aliyun model=qwen-image-3.0 access_key=<DASHSCOPE_API_KEY>
/hatch-config provider=aliyun model=wan2.7-image access_key=<DASHSCOPE_API_KEY> base_url=https://{WorkspaceId}.cn-beijing.maas.aliyuncs.com/api/v1
/hatch-config provider=openai model=gpt-image-2 access_key=<KEY> base_url=https://host/v1
/hatch-config test                                                             # 驗證探測（不出圖、不計費）
/hatch-config test --live                                                      # 額外真出 1 張測試圖（會計費）
/hatch-config clear
```

未傳 `model` 時保留既有/預設模型；切換到 `volcengine` / `aliyun` 會重設為對應 provider 的預設 `base_url` 與模型。`aliyun`（別名 `qwen` / `wan` / `dashscope` / `百煉` / `千問` / `萬象` 等）涵蓋阿里雲百煉千問 Qwen-Image（`qwen-image-3.0-pro` / `qwen-image-3.0` / `qwen-image-2.1-*` / `qwen-image-2.0*`）與萬象 Wan（`wan2.7-image*`、`wan2.6-t2i`、`wan2.5-t2i-preview`、`wan2.2-t2i-*`、`wan2.1-t2i-*`、`wanx-v1`）；模型簡寫：`qwen` → `qwen-image-3.0`、`wan` → `wan2.7-image`、`wanx` → `wan2.6-t2i`。也可直接執行 `python3 scripts/hatch_config.py ...` 或 `python3 scripts/image_config.py ...`。

## 官方網站

靜態專案官網位於 `docs/`：無建置步驟，支援 5 種語言（简体中文 / 繁體中文 / English / 日本語 / Español）、淺色 / 深色主題，以及 57 幀 8×9 精靈表即時示範。安裝 [just](https://github.com/casey/just) 後可本地預覽：

```bash
just website        # 在 http://localhost:8000/ 預覽 docs/
just website 8080   # 指定連接埠
```

## 目錄結構

```
SKILL.md          # skill 入口與完整工作流
AGENTS.md         # 開發 / 發版約定
references/       # 資產契約、動畫列規格、QA 閾值
prompts/          # Pi 斜線指令模板（hatch-config.md）
scripts/          # 確定性 Python 流水線（含 install_skill.py 安裝腳本）
docs/             # 官方網站靜態檔案（5 語言、淺色 / 深色、即時示範）
justfile          # 本地預覽指令：just website [port]
CHANGELOG.md      # 版本更新記錄
```

## 授權

[MIT](LICENSE)

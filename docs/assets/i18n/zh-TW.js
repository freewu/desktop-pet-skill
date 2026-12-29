window.HATCH_I18N = window.HATCH_I18N || {};
window.HATCH_I18N['zh-TW'] = {
  meta: {
    title: 'hatch-pet — 一句話孵化桌面寵物',
    description: '把一句角色描述（可選參考圖）變成可安裝的 8×9 精靈表桌面寵物：192×208 儲存格、透明 WebP，輸出 pet.json 與 spritesheet.webp。'
  },
  a11y: {
    skip: '跳到主要內容',
    nav: '主導覽',
    themeToggle: '切換淺色 / 深色模式',
    language: '選擇語言',
    demoCanvas: '示範寵物動畫預覽',
    playPause: '播放或暫停動畫',
    copy: '複製程式碼'
  },
  nav: {
    features: '功能特色',
    pipeline: '工作流程',
    animations: '動畫規格',
    quickstart: '快速開始',
    faq: '常見問題',
    github: 'GitHub',
    menu: '開啟選單',
    langLabel: '語言'
  },
  hero: {
    badge: '開源 · MIT · Pi Agent / WorkBuddy / Agent Skills',
    title: '一句話，<span class="accent">孵化</span>一隻桌面寵物。',
    desc: '把一句角色描述（可選參考圖）變成可安裝的 8×9 精靈表寵物：192×208 儲存格、透明底 WebP，再輸出 pet.json 與 spritesheet.webp。生成交給你的圖像後端，其餘全部由確定性 Python 流水線完成。',
    ctaPrimary: '快速開始',
    ctaSecondary: '檢視動畫規格',
    stats: [
      { value: '9', label: '行動畫' },
      { value: '57', label: '幀精靈' },
      { value: '192×208', label: '儲存格' },
      { value: 'WebP', label: '透明 RGBA' }
    ],
    cardTitle: '趙宜寧 · demo-spritesheet-zhaoyining.webp',
    actionsLabel: '切換示範動作',
    tryLabel: '試玩動作',
    visualHint: '示範角色趙宜寧直接讀取 1536×1872 的 8×9 精靈表逐幀播放，不是影片或 GIF。',
    petTabsLabel: '切換示範寵物',
    pets: [
      { id: 'zhaoyining', tab: '趙宜寧', title: '趙宜寧 · demo-spritesheet-zhaoyining.webp', hint: '示範角色趙宜寧直接讀取 1536×1872 的 8×9 精靈表逐幀播放，不是影片或 GIF。' },
      { id: 'sprout', tab: 'Sprout', title: 'Sprout · demo-spritesheet-sprout.webp', hint: '初代示範角色 Sprout 同樣直接讀取 1536×1872 的 8×9 精靈表逐幀播放，可與趙宜寧隨時切換對比。' }
    ]
  },
  clients: {
    title: '適配你正在使用的 Agent 用戶端與圖像後端',
    items: [
      { mark: 'Pi', name: 'Pi Agent', note: '/skill:hatch-pet · 支援 /hatch-config' },
      { mark: 'WB', name: 'WorkBuddy', note: '~/.workbuddy/skills/hatch-pet' },
      { mark: 'CB', name: 'CodeBuddy / Agent Skills', note: '~/.codebuddy/skills/hatch-pet' },
      { mark: 'API', name: '圖像後端', note: 'imagine · ImageGen / ImageEdit · OpenAI 相容 · 火山方舟' }
    ]
  },
  features: {
    eyebrow: 'WHY HATCH-PET',
    title: '把不確定的圖像生成，裝進確定的工程流水線',
    desc: '只讓模型做它擅長的部分——畫角色；去背、對齊、QA、拼表與打包全部交給可重現的腳本。',
    items: [
      { icon: 'prompt', title: '一句話開工', desc: '描述外觀、風格與名字即可開始；可選參考圖，並依角色主色自動選擇去背鍵色（綠色角色自動換成品紅底）。' },
      { icon: 'pipeline', title: '確定性流水線', desc: '提示詞、版面參考圖、抽幀、QA、拼表、預覽與打包全部由倉庫內 Python 腳本完成，每一步都可重現、可檢查。' },
      { icon: 'atlas', title: '9 行動畫契約', desc: '固定 8×9 網格、192×208 儲存格、1536×1872 透明 WebP；57 幀涵蓋待機、左右奔跑、揮手、跳躍、失敗、等待、執行與檢查。' },
      { icon: 'sparkle', title: '去背乾淨無色邊', desc: '軟 alpha、顏色反解與鍵色溢色抑制（despill）搭配逐幀溢色卡口，邊緣和四角不會留下綠邊或雜點。' },
      { icon: 'shield', title: 'QA 閘門與修復閉環', desc: '自動檢查去背、排布、幀數、溢色與奔跑腿腳動作（foot_motion / foot_shift）；失敗行自動排入修復佇列，最多 3 輪。' },
      { icon: 'install', title: '多端安裝與打包', desc: 'install_skill.py 支援複製、連結或 git clone 安裝到 Pi Agent、WorkBuddy、CodeBuddy 等目錄；打包直出 pet.json + spritesheet.webp。' }
    ]
  },
  pipeline: {
    eyebrow: 'PIPELINE',
    title: '從一句描述，到可安裝的寵物',
    desc: '生成與處理徹底分離：模型只負責畫，腳本負責判斷、修正與交付。',
    steps: [
      { num: '01', title: '初始化 run', cmd: 'prepare_pet_run.py', desc: '寫出 pet_request.json、imagegen-jobs.json、版面參考圖與每條任務的提示詞。' },
      { num: '02', title: '生成基準角色', cmd: 'record_imagegen_result.py', desc: '登記 canonical base，作為所有動畫行唯一的角色錨點。' },
      { num: '03', title: '生成 9 條動畫行', cmd: 'run_imagegen.py / 用戶端圖像工具', desc: '基於 base 與 guides 逐行生成；鏡像安全的 running-left 可直接派生。' },
      { num: '04', title: '抽幀與幀級 QA', cmd: 'extract_strip_frames.py → inspect_frames.py', desc: '去背、定標對齊到底線，檢查排布、溢色與奔跑腿腳動作。' },
      { num: '05', title: '拼表與契約校驗', cmd: 'compose_atlas.py → validate_atlas.py', desc: '拼出 1536×1872 atlas，校驗尺寸、幀數、透明通道與鏡像一致性。' },
      { num: '06', title: '打包與修復', cmd: 'package_custom_pet.py', desc: '寫入 pet.json 與 spritesheet.webp；失敗行用 queue_pet_repairs.py 最多修復 3 輪。' }
    ],
    terminalTitle: '一次完整校驗長什麼樣',
    terminalNote: '尾端步驟也可以一條指令跑完：python3 scripts/finalize_pet_run.py --run-dir $RUN --install'
  },
  animations: {
    eyebrow: 'LIVE SPRITE DEMO',
    title: '9 行動畫，57 幀，全部可預覽',
    desc: '下方示範直接載入 1536×1872 的 8×9 精靈表並按行播放；點擊任意一行檢視對應動畫和幀數。',
    specTitle: '資產契約',
    specs: [
      { label: '儲存格', value: '192 × 208' },
      { label: '網格', value: '8 欄 × 9 列' },
      { label: '整圖', value: '1536 × 1872' },
      { label: '格式', value: 'WebP RGBA' },
      { label: '總幀數', value: '57' },
      { label: '對齊', value: '底對齊地面基線' }
    ],
    contractNote: '打包前強制要求 validate_atlas.py 回傳 valid=true 且 atlas 未被替換；失敗行不會進入交付包。',
    frameLabel: '{current} / {total} 幀',
    play: '播放',
    pause: '暫停',
    rows: [
      { id: 'idle', label: '待機', frames: 6, desc: '輕微呼吸起伏，偶爾眨眼。' },
      { id: 'running-right', label: '向右奔跑', frames: 8, desc: '雙腿前後交替邁步，抬腳、擺臂與身體起伏。' },
      { id: 'running-left', label: '向左奔跑', frames: 8, desc: '由向右奔跑鏡像派生，幀順序保持正確。' },
      { id: 'waving', label: '揮手', frames: 4, desc: '抬起手臂揮動，搭配開心表情。' },
      { id: 'jumping', label: '跳躍', frames: 5, desc: '下蹲蓄力、騰空收腿、落地緩衝。' },
      { id: 'failed', label: '失敗', frames: 8, desc: '垂頭沮喪、冒汗滴，等待修復。' },
      { id: 'waiting', label: '等待', frames: 6, desc: '左右張望、輕點腳，耐心等你操作。' },
      { id: 'running', label: '執行中', frames: 6, desc: '抱著筆電飛快敲程式碼。' },
      { id: 'review', label: '檢查', frames: 6, desc: '舉著放大鏡認真點頭檢查。' }
    ]
  },
  qa: {
    eyebrow: 'QUALITY GATES',
    title: '不靠感覺，靠可量化的卡口',
    desc: '每一行、每一幀都必須過閘；失敗會自動產生修復提示詞並重新排隊。',
    checks: [
      '去背與透明通道：四角透明、軟 alpha、despill 去邊',
      '排布校驗：內容不得擠在一起、跨格或沒鋪滿畫幅',
      '溢色閘門：統計每幀殘留鍵色像素並在超限時判失敗',
      '奔跑步態：檢測腳部剪影運動與質心擺幅，拒絕原地滑行',
      '鏡像一致性：running-left 與 running-right 逐幀比對（容差 1px）'
    ]
  },
  quickstart: {
    eyebrow: 'QUICKSTART',
    title: '三步孵化你的第一隻寵物',
    desc: '支援 Pi Agent、WorkBuddy 與任意 Agent Skills 用戶端；圖像後端可用用戶端內建工具，也可以設定相容端點。',
    agentTag: 'AGENT INSTALL',
    agentTitle: '讓 Agent 自己安裝',
    agentDesc: '把下面這句指令直接發給 Pi Agent 或 WorkBuddy，它會自動 clone 倉庫、校驗腳本與依賴，並回報如何使用。',
    agentPrompt: '安裝 skill https://github.com/freewu/desktop-pet-skill',
    steps: [
      {
        tag: 'STEP 01',
        title: '安裝技能',
        desc: '自動偵測本機已安裝的用戶端並複製 / 更新 skill；也可用 --mode link 或 --mode clone。',
        code: 'python3 scripts/install_skill.py --target auto',
        lang: 'bash'
      },
      {
        tag: 'STEP 02',
        title: '設定圖像後端（可選）',
        desc: '用戶端內建 imagine / ImageGen / ImageEdit 時可跳過；否則用 /hatch-config 或 image_config.py 儲存 OpenAI 相容 / 火山方舟 / 阿里雲百煉（千問 Qwen-Image + 萬象 Wan）端點。',
        code: '/hatch-config provider=volcengine access_key=<ARK_KEY>\n# 或: /hatch-config provider=aliyun model=qwen-image-3.0 access_key=<DASHSCOPE_API_KEY>',
        lang: 'text'
      },
      {
        tag: 'STEP 03',
        title: '描述你的寵物',
        desc: '在 Pi Agent 用 /skill:hatch-pet，在 WorkBuddy 直接自然語言描述即可，可附參考圖。',
        code: '/skill:hatch-pet 一位古風佳人，烏髮高髻配金色步搖，身穿米白淡金漢服與白狐毛領，名叫趙宜寧',
        lang: 'text'
      }
    ],
    facts: [
      '執行環境：Python 3.11+，Pillow，numpy',
      '輸出目錄：${CODEX_HOME:-~/.codex}/pets/<pet-id>/',
      '修復上限：3 輪自動修復後回報失敗行'
    ],
    copied: '已複製',
    copy: '複製'
  },
  faq: {
    eyebrow: 'FAQ',
    title: '常見問題',
    items: [
      { q: '沒有 API Key，可以用嗎？', a: '可以。直接讓 Pi Agent 的 imagine 擴充或 WorkBuddy 的 ImageGen / ImageEdit 出圖，再用 record_imagegen_result.py 登記即可；只有用命令列 run_imagegen.py 出圖時才需要設定端點。' },
      { q: '除了 Pi Agent 和 WorkBuddy，還支援誰？', a: '任何遵循 Agent Skills 目錄約定的用戶端都可以：install_skill.py 支援 ~/.codebuddy/skills 與 ~/.agents/skills，或直接把倉庫放進你的 skills 目錄。' },
      { q: '為什麼用色度鍵而不是直接生成透明圖？', a: '純色底生成更穩定，也更容易做軟 alpha 與顏色反解；腳本會依角色主色避開鍵色，再用逐幀溢色檢測與 despill 去掉綠邊或品紅邊。' },
      { q: '奔跑動作看起來像原地滑行怎麼辦？', a: '奔跑提示詞內建 8 幀交替邁步姿勢，inspect_frames.py 還會檢查腳部動作指標；若不達標，用 queue_pet_repairs.py --note 強調抬腳邁步重新生成該行。' },
      { q: '寵物會安裝到哪裡？', a: '預設安裝到 ${CODEX_HOME:-~/.codex}/pets/<pet-id>/，包含 pet.json 與 spritesheet.webp；pet.json 記錄 spritesheet 的 sha256 便於校驗。' }
    ]
  },
  footer: {
    tagline: '把一句角色描述，孵化成可安裝的桌面寵物。',
    repo: 'GitHub 倉庫',
    skill: 'SKILL.md',
    changelog: '更新日誌',
    license: 'MIT License',
    note: '官網使用純靜態 HTML / CSS / JS，無建置步驟；執行 just website 即可本機預覽。',
    rights: '保留所有權利。'
  }
};

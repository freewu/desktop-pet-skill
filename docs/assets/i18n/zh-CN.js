window.HATCH_I18N = window.HATCH_I18N || {};
window.HATCH_I18N['zh-CN'] = {
  meta: {
    title: 'hatch-pet — 一句话孵化桌面宠物',
    description: '把一句角色描述（可选参考图）变成可安装的 8×9 精灵表桌面宠物：192×208 单元格、透明 WebP，输出 pet.json 与 spritesheet.webp。'
  },
  a11y: {
    skip: '跳到主要内容',
    nav: '主导航',
    themeToggle: '切换浅色 / 深色模式',
    language: '选择语言',
    demoCanvas: '演示宠物动画预览',
    playPause: '播放或暂停动画',
    copy: '复制代码'
  },
  nav: {
    features: '功能',
    pipeline: '工作流',
    animations: '动画规格',
    quickstart: '快速开始',
    faq: '常见问题',
    github: 'GitHub',
    menu: '打开菜单',
    langLabel: '语言'
  },
  hero: {
    badge: '开源 · MIT · Pi Agent / WorkBuddy / Agent Skills',
    title: '一句话，<span class="accent">孵化</span>一只桌面宠物。',
    desc: '把一句角色描述（可选参考图）变成可安装的 8×9 精灵表宠物：192×208 单元格、透明底 WebP，再输出 pet.json 与 spritesheet.webp。生成交给你的图像后端，其余全部由确定性 Python 流水线完成。',
    ctaPrimary: '快速开始',
    ctaSecondary: '查看动画规格',
    stats: [
      { value: '9', label: '行动画' },
      { value: '57', label: '帧精灵' },
      { value: '192×208', label: '单元格' },
      { value: 'WebP', label: '透明 RGBA' }
    ],
    cardTitle: '赵宜宁 · demo-spritesheet-zhaoyining.webp',
    actionsLabel: '切换演示动作',
    tryLabel: '试玩动作',
    visualHint: '演示角色赵宜宁直接读取 1536×1872 的 8×9 精灵表逐帧播放，不是视频或 GIF。',
    petTabsLabel: '切换演示宠物',
    pets: [
      { id: 'zhaoyining', tab: '赵宜宁', title: '赵宜宁 · demo-spritesheet-zhaoyining.webp', hint: '演示角色赵宜宁直接读取 1536×1872 的 8×9 精灵表逐帧播放，不是视频或 GIF。' },
      { id: 'sprout', tab: 'Sprout', title: 'Sprout · demo-spritesheet-sprout.webp', hint: '初代演示角色 Sprout 同样直接读取 1536×1872 的 8×9 精灵表逐帧播放，可与赵宜宁随时切换对比。' }
    ]
  },
  clients: {
    title: '适配你正在用的 Agent 客户端与图像后端',
    items: [
      { mark: 'Pi', name: 'Pi Agent', note: '/skill:hatch-pet · 支持 /hatch-config' },
      { mark: 'WB', name: 'WorkBuddy', note: '~/.workbuddy/skills/hatch-pet' },
      { mark: 'CB', name: 'CodeBuddy / Agent Skills', note: '~/.codebuddy/skills/hatch-pet' },
      { mark: 'API', name: '图像后端', note: 'imagine · ImageGen / ImageEdit · OpenAI 兼容 · 火山方舟' }
    ]
  },
  features: {
    eyebrow: 'WHY HATCH-PET',
    title: '把不确定的图像生成，装进确定的工程流水线',
    desc: '只让模型做它擅长的部分——画角色；抠图、对齐、QA、拼表与打包全部交给可复现的脚本。',
    items: [
      { icon: 'prompt', title: '一句话开工', desc: '描述外观、风格与名字即可开始；可选参考图，并按角色主色自动选择抠图键色（绿色角色自动换品红底）。' },
      { icon: 'pipeline', title: '确定性流水线', desc: '提示词、布局参考图、抽帧、QA、拼表、预览与打包全部由仓库内 Python 脚本完成，每一步都可复现、可检查。' },
      { icon: 'atlas', title: '9 行动画契约', desc: '固定 8×9 网格、192×208 单元格、1536×1872 透明 WebP；57 帧覆盖待机、左右奔跑、挥手、跳跃、失败、等待、运行与检查。' },
      { icon: 'sparkle', title: '抠图干净无色边', desc: '软 alpha、颜色反解与键色溢色抑制（despill）配合逐帧溢色卡口，边缘和四角不会留下绿边或脏点。' },
      { icon: 'shield', title: 'QA 闸门与修复闭环', desc: '自动检查抠图、排布、帧数、溢色与奔跑腿脚动作（foot_motion / foot_shift）；失败行自动入队修复，最多 3 轮。' },
      { icon: 'install', title: '多端安装与打包', desc: 'install_skill.py 支持复制、软链或 git clone 安装到 Pi Agent、WorkBuddy、CodeBuddy 等目录；打包直出 pet.json + spritesheet.webp。' }
    ]
  },
  pipeline: {
    eyebrow: 'PIPELINE',
    title: '从一句描述，到可安装的宠物',
    desc: '生成与处理彻底分离：模型只负责画，脚本负责判断、修正与交付。',
    steps: [
      { num: '01', title: '初始化 run', cmd: 'prepare_pet_run.py', desc: '写出 pet_request.json、imagegen-jobs.json、布局参考图与每条任务的提示词。' },
      { num: '02', title: '生成基准角色', cmd: 'record_imagegen_result.py', desc: '登记 canonical base，作为所有动画行唯一的角色锚点。' },
      { num: '03', title: '生成 9 条动画行', cmd: 'run_imagegen.py / 客户端图像工具', desc: '基于 base 与 guides 逐行生成；镜像安全的 running-left 可直接派生。' },
      { num: '04', title: '抽帧与帧级 QA', cmd: 'extract_strip_frames.py → inspect_frames.py', desc: '抠掉色度键、定标对齐到底线，检查排布、溢色与奔跑腿脚动作。' },
      { num: '05', title: '拼表与契约校验', cmd: 'compose_atlas.py → validate_atlas.py', desc: '拼出 1536×1872 atlas，校验尺寸、帧数、透明通道与镜像一致性。' },
      { num: '06', title: '打包与修复', cmd: 'package_custom_pet.py', desc: '写入 pet.json 与 spritesheet.webp；失败行用 queue_pet_repairs.py 最多修复 3 轮。' }
    ],
    terminalTitle: '一次完整校验长什么样',
    terminalNote: '尾部步骤也可以一条命令跑完：python3 scripts/finalize_pet_run.py --run-dir $RUN --install'
  },
  animations: {
    eyebrow: 'LIVE SPRITE DEMO',
    title: '9 行动画，57 帧，全部可预览',
    desc: '下方演示直接加载 1536×1872 的 8×9 精灵表并按行播放；点击任意一行查看对应动画和帧数。',
    specTitle: '资产契约',
    specs: [
      { label: '单元格', value: '192 × 208' },
      { label: '网格', value: '8 列 × 9 行' },
      { label: '整图', value: '1536 × 1872' },
      { label: '格式', value: 'WebP RGBA' },
      { label: '总帧数', value: '57' },
      { label: '对齐', value: '底对齐地面基线' }
    ],
    contractNote: '打包前强制要求 validate_atlas.py 返回 valid=true 且 atlas 未被替换；失败行不会进入交付包。',
    frameLabel: '{current} / {total} 帧',
    play: '播放',
    pause: '暂停',
    rows: [
      { id: 'idle', label: '待机', frames: 6, desc: '轻微呼吸起伏，偶尔眨眼。' },
      { id: 'running-right', label: '向右奔跑', frames: 8, desc: '双腿前后交替迈步，抬脚、摆臂与身体起伏。' },
      { id: 'running-left', label: '向左奔跑', frames: 8, desc: '由向右奔跑镜像派生，帧顺序保持正确。' },
      { id: 'waving', label: '挥手', frames: 4, desc: '抬起手臂挥动，搭配开心表情。' },
      { id: 'jumping', label: '跳跃', frames: 5, desc: '下蹲蓄力、腾空收腿、落地缓冲。' },
      { id: 'failed', label: '失败', frames: 8, desc: '垂头沮丧、冒汗滴，等待修复。' },
      { id: 'waiting', label: '等待', frames: 6, desc: '左右张望、轻点脚，耐心等你操作。' },
      { id: 'running', label: '运行中', frames: 6, desc: '抱着笔记本飞快敲代码。' },
      { id: 'review', label: '检查', frames: 6, desc: '举着放大镜认真点头检查。' }
    ]
  },
  qa: {
    eyebrow: 'QUALITY GATES',
    title: '不靠感觉，靠可量化的卡口',
    desc: '每一行、每一帧都必须过闸；失败会自动生成修复提示词并重新排队。',
    checks: [
      '抠图与透明通道：四角透明、软 alpha、despill 去边',
      '排布校验：内容不得挤在一起、跨格或没铺满画幅',
      '溢色闸门：统计每帧残留键色像素并在超限时判失败',
      '奔跑步态：检测脚部剪影运动与质心摆幅，拒绝原地滑行',
      '镜像一致性：running-left 与 running-right 逐帧比对（容差 1px）'
    ]
  },
  quickstart: {
    eyebrow: 'QUICKSTART',
    title: '三步孵化你的第一只宠物',
    desc: '支持 Pi Agent、WorkBuddy 与任意 Agent Skills 客户端；图像后端可用客户端自带工具，也可以配置兼容端点。',
    agentTag: 'AGENT INSTALL',
    agentTitle: '让 Agent 自己安装',
    agentDesc: '把下面这句指令直接发给 Pi Agent 或 WorkBuddy，它会自动克隆仓库、校验脚本与依赖，并汇报如何使用。',
    agentPrompt: '安装 skill https://github.com/freewu/desktop-pet-skill',
    steps: [
      {
        tag: 'STEP 01',
        title: '安装技能',
        desc: '自动检测本机已安装的客户端并复制 / 更新 skill；也可用 --mode link 或 --mode clone。',
        code: 'python3 scripts/install_skill.py --target auto',
        lang: 'bash'
      },
      {
        tag: 'STEP 02',
        title: '配置图像后端（可选）',
        desc: '客户端自带 imagine / ImageGen / ImageEdit 时可跳过；否则用 /hatch-config 或 image_config.py 保存 OpenAI 兼容 / 火山方舟 / 阿里云百炼（千问 Qwen-Image + 万象 Wan）端点。',
        code: '/hatch-config provider=volcengine access_key=<ARK_KEY>\n# 或: /hatch-config provider=aliyun model=qwen-image-3.0 access_key=<DASHSCOPE_API_KEY>',
        lang: 'text'
      },
      {
        tag: 'STEP 03',
        title: '描述你的宠物',
        desc: '在 Pi Agent 用 /skill:hatch-pet，在 WorkBuddy 直接自然语言描述即可，可附参考图。',
        code: '/skill:hatch-pet 一位古风佳人，乌发高髻配金色步摇，身穿米白淡金汉服与白狐毛领，名叫赵宜宁',
        lang: 'text'
      }
    ],
    facts: [
      '运行环境：Python 3.11+，Pillow，numpy',
      '输出目录：${CODEX_HOME:-~/.codex}/pets/<pet-id>/',
      '修复上限：3 轮自动修复后汇报失败行'
    ],
    copied: '已复制',
    copy: '复制'
  },
  faq: {
    eyebrow: 'FAQ',
    title: '常见问题',
    items: [
      { q: '没有 API Key，可以用吗？', a: '可以。直接让 Pi Agent 的 imagine 扩展或 WorkBuddy 的 ImageGen / ImageEdit 出图，再用 record_imagegen_result.py 登记即可；只有用命令行 run_imagegen.py 出图时才需要配置端点。' },
      { q: '除了 Pi Agent 和 WorkBuddy，还支持谁？', a: '任何遵循 Agent Skills 目录约定的客户端都可以：install_skill.py 支持 ~/.codebuddy/skills 与 ~/.agents/skills，或直接把仓库放进你的 skills 目录。' },
      { q: '为什么用色度键而不是直接生成透明图？', a: '纯色底生成更稳定，也更容易做软 alpha 与颜色反解；脚本会按角色主色避开键色，再用逐帧溢色检测与 despill 去掉绿边或品红边。' },
      { q: '奔跑动作看起来像原地滑行怎么办？', a: '奔跑提示词内置 8 帧交替迈步姿势，inspect_frames.py 还会检查脚部动作指标；若不达标，用 queue_pet_repairs.py --note 强调抬脚迈步重生成该行。' },
      { q: '宠物会安装到哪里？', a: '默认安装到 ${CODEX_HOME:-~/.codex}/pets/<pet-id>/，包含 pet.json 与 spritesheet.webp；pet.json 记录 spritesheet 的 sha256 便于校验。' }
    ]
  },
  footer: {
    tagline: '把一句角色描述，孵化成可安装的桌面宠物。',
    repo: 'GitHub 仓库',
    skill: 'SKILL.md',
    changelog: '更新日志',
    license: 'MIT License',
    note: '官网使用纯静态 HTML / CSS / JS，无构建步骤；运行 just website 即可本地预览。',
    rights: '保留所有权利。'
  }
};

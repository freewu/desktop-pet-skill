window.HATCH_I18N = window.HATCH_I18N || {};
window.HATCH_I18N['ja'] = {
  meta: {
    title: 'hatch-pet — ひとことからデスクトップペットを孵化',
    description: 'キャラクターのひとこと説明（参考画像は任意）から、インストール可能な 8×9 スプライトシートのデスクトップペットを作成。192×208 セル・透過 WebP、pet.json と spritesheet.webp を出力します。'
  },
  a11y: {
    skip: 'メインコンテンツへ移動',
    nav: 'メインナビゲーション',
    themeToggle: 'ライト / ダークモードを切り替え',
    language: '言語を選択',
    demoCanvas: 'デモペットのアニメーションプレビュー',
    playPause: 'アニメーションを再生または一時停止',
    copy: 'コードをコピー'
  },
  nav: {
    features: '機能',
    pipeline: 'パイプライン',
    animations: 'アニメーション',
    quickstart: 'クイックスタート',
    faq: 'よくある質問',
    github: 'GitHub',
    menu: 'メニューを開く',
    langLabel: '言語'
  },
  hero: {
    badge: 'オープンソース · MIT · Pi Agent / WorkBuddy / Agent Skills',
    title: 'ひとことから、<span class="accent">デスクトップペット</span>を孵化。',
    desc: 'キャラクターのひとこと説明（参考画像は任意）から、インストール可能な 8×9 スプライトシートのペットを作成します。192×208 セル・透過 WebP に加え、pet.json と spritesheet.webp を出力。描画はお好みの画像バックエンドに任せ、それ以外はすべて決定論的な Python パイプラインが処理します。',
    ctaPrimary: 'はじめる',
    ctaSecondary: 'アニメーション仕様を見る',
    stats: [
      { value: '9', label: 'アニメーション行' },
      { value: '57', label: 'スプライトフレーム' },
      { value: '192×208', label: 'セルサイズ' },
      { value: 'WebP', label: '透過 RGBA' }
    ],
    cardTitle: '趙宜寧 · demo-spritesheet-zhaoyining.webp',
    actionsLabel: 'デモアクションを切り替え',
    tryLabel: 'アクションを試す',
    visualHint: 'デモキャラクター趙宜寧は 1536×1872 の 8×9 スプライトシートを直接読み込み、フレームごとに再生しています。動画や GIF ではありません。',
    petTabsLabel: 'デモペットを切り替える',
    pets: [
      { id: 'zhaoyining', tab: '趙宜寧', title: '趙宜寧 · demo-spritesheet-zhaoyining.webp', hint: 'デモキャラクター趙宜寧は 1536×1872 の 8×9 スプライトシートを直接読み込み、フレームごとに再生しています。動画や GIF ではありません。' },
      { id: 'sprout', tab: 'Sprout', title: 'Sprout · demo-spritesheet-sprout.webp', hint: '初代デモキャラクター Sprout も同じ 1536×1872 の 8×9 スプライトシートを直接読み込み、フレームごとに再生します。趙宜寧といつでも切り替えて比較できます。' }
    ]
  },
  clients: {
    title: 'いつものエージェントクライアントと画像バックエンドに対応',
    items: [
      { mark: 'Pi', name: 'Pi Agent', note: '/skill:hatch-pet · /hatch-config 対応' },
      { mark: 'WB', name: 'WorkBuddy', note: '~/.workbuddy/skills/hatch-pet' },
      { mark: 'CB', name: 'CodeBuddy / Agent Skills', note: '~/.codebuddy/skills/hatch-pet' },
      { mark: 'API', name: '画像バックエンド', note: 'imagine · ImageGen / ImageEdit · OpenAI 互換 · Volcengine Ark' }
    ]
  },
  features: {
    eyebrow: 'WHY HATCH-PET',
    title: '不確実な画像生成を、確実なエンジニアリングへ',
    desc: 'モデルには得意なことだけを——キャラクターを描くこと。切り抜き、位置合わせ、QA、アトラス合成、パッケージングは再現可能なスクリプトが担当します。',
    items: [
      { icon: 'prompt', title: 'ひとことで開始', desc: '見た目、スタイル、名前を書くだけ。参考画像も任意で指定でき、キャラクターの主色に合わせてクロマキー色を自動選択します（緑のキャラクターはマゼンタ背景に変更）。' },
      { icon: 'pipeline', title: '決定論的パイプライン', desc: 'プロンプト、レイアウトガイド、フレーム抽出、QA、アトラス合成、プレビュー、パッケージングを同梱の Python スクリプトで実行。すべての工程が再現・検証可能です。' },
      { icon: 'atlas', title: '9 行アニメーション規約', desc: '固定の 8×9 グリッド、192×208 セル、1536×1872 透過 WebP。57 フレームでアイドル、左右ランニング、手を振る、ジャンプ、失敗、待機、処理中、レビューをカバー。' },
      { icon: 'sparkle', title: '色にじみのない切り抜き', desc: 'ソフトアルファ、色の復元、デスピルに加えてフレームごとの色にじみゲートを通過。エッジや四隅に緑やマゼンタの縁が残りません。' },
      { icon: 'shield', title: 'QA ゲートと修復ループ', desc: '切り抜き、レイアウト、フレーム数、色にじみ、ランニングの脚動作（foot_motion / foot_shift）を自動検査。失敗行は自動で修復キューへ入り、最大 3 ラウンド。' },
      { icon: 'install', title: 'マルチクライアント導入と梱包', desc: 'install_skill.py はコピー、リンク、git clone で Pi Agent、WorkBuddy、CodeBuddy などへ導入可能。パッケージは pet.json と spritesheet.webp を直接出力します。' }
    ]
  },
  pipeline: {
    eyebrow: 'PIPELINE',
    title: 'ひとことの説明から、インストール可能なペットへ',
    desc: '生成と処理を完全に分離。モデルは描くだけ、スクリプトが判定・補正・納品まで担当します。',
    steps: [
      { num: '01', title: 'run を初期化', cmd: 'prepare_pet_run.py', desc: 'pet_request.json、imagegen-jobs.json、レイアウトガイド、各ジョブのプロンプトを書き出します。' },
      { num: '02', title: '基準キャラクターを生成', cmd: 'record_imagegen_result.py', desc: 'canonical base を登録し、すべてのアニメーション行で唯一のキャラクターアンカーにします。' },
      { num: '03', title: '9 本のアニメーション行を生成', cmd: 'run_imagegen.py / クライアントの画像ツール', desc: 'base と guides をもとに各行を生成。ミラー安全な running-left は直接派生できます。' },
      { num: '04', title: 'フレーム抽出とフレーム QA', cmd: 'extract_strip_frames.py → inspect_frames.py', desc: 'クロマキーを切り抜き、地面ベースラインに整列。レイアウト、色にじみ、ランニングの脚動作を検査します。' },
      { num: '05', title: 'アトラス合成と規約検証', cmd: 'compose_atlas.py → validate_atlas.py', desc: '1536×1872 のアトラスを合成し、サイズ、フレーム数、アルファ、ミラー一致を検証します。' },
      { num: '06', title: 'パッケージと修復', cmd: 'package_custom_pet.py', desc: 'pet.json と spritesheet.webp を書き出し。失敗行は queue_pet_repairs.py で最大 3 ラウンド修復します。' }
    ],
    terminalTitle: '完全な検証ログの例',
    terminalNote: '最後の工程は 1 コマンドでも実行できます: python3 scripts/finalize_pet_run.py --run-dir $RUN --install'
  },
  animations: {
    eyebrow: 'LIVE SPRITE DEMO',
    title: '9 行・57 フレーム、すべてプレビュー可能',
    desc: '下のデモは 1536×1872 の 8×9 スプライトシートを直接読み込み、行ごとに再生します。任意の行をクリックしてアニメーションとフレーム数を確認してください。',
    specTitle: 'アセット規約',
    specs: [
      { label: 'セル', value: '192 × 208' },
      { label: 'グリッド', value: '8 列 × 9 行' },
      { label: 'アトラス', value: '1536 × 1872' },
      { label: '形式', value: 'WebP RGBA' },
      { label: '総フレーム数', value: '57' },
      { label: '整列', value: '地面ベースラインに底合わせ' }
    ],
    contractNote: 'パッケージ前に validate_atlas.py が valid=true を返すこと、およびアトラスが差し替わっていないことを必須確認します。失敗行は納品パッケージに入りません。',
    frameLabel: '{current} / {total} フレーム',
    play: '再生',
    pause: '一時停止',
    rows: [
      { id: 'idle', label: '待機', frames: 6, desc: '穏やかな呼吸の上下と、ときどき瞬き。' },
      { id: 'running-right', label: '右へ走る', frames: 8, desc: '左右の脚を交互に踏み出し、足を上げ、腕を振り、体が弾みます。' },
      { id: 'running-left', label: '左へ走る', frames: 8, desc: '右へ走るアニメーションのミラー派生。フレーム順を保持。' },
      { id: 'waving', label: '手を振る', frames: 4, desc: '腕を上げて手を振り、嬉しそうな表情。' },
      { id: 'jumping', label: 'ジャンプ', frames: 5, desc: 'しゃがんで溜め、ジャンプして脚を畳み、着地でクッション。' },
      { id: 'failed', label: '失敗', frames: 8, desc: 'うなだれて悲しそうに汗をたらし、修復を待っています。' },
      { id: 'waiting', label: '待機中', frames: 6, desc: '左右を見回し、足先でトントンしながら待ちます。' },
      { id: 'running', label: '処理中', frames: 6, desc: '小さなノートパソコンで夢中でコードを打っています。' },
      { id: 'review', label: 'レビュー', frames: 6, desc: '虫眼鏡を掲げて真剣にうなずきながら確認中。' }
    ]
  },
  qa: {
    eyebrow: 'QUALITY GATES',
    title: '感覚ではなく、計測できるゲートで',
    desc: 'すべての行とフレームがゲートを通過する必要があります。失敗すると修復プロンプトが自動生成され、再キューイングされます。',
    checks: [
      '切り抜きとアルファ：四隅が透明、ソフトアルファ、端のデスピル',
      'レイアウト検査：密集・セル境界越え・フレームの余白過多を検出',
      '色にじみゲート：フレームごとの残存キー色ピクセルを計測し、閾値超過で失敗',
      'ランニング歩容：足元シルエットの動きと重心移動を測定し、その場滑りを拒否',
      'ミラー一致：running-left と running-right をフレームごとに比較（許容 1px）'
    ]
  },
  quickstart: {
    eyebrow: 'QUICKSTART',
    title: '3 ステップで最初のペットを孵化',
    desc: 'Pi Agent、WorkBuddy、その他の Agent Skills クライアントに対応。画像バックエンドにはクライアント内蔵ツールを使うか、互換エンドポイントを設定します。',
    agentTag: 'AGENT INSTALL',
    agentTitle: 'エージェントにインストールさせる',
    agentDesc: '次のプロンプトを Pi Agent または WorkBuddy にそのまま送ると、リポジトリの取得、スクリプトと依存関係の確認、使い方の案内まで自動で行います。',
    agentPrompt: 'スキルをインストール https://github.com/freewu/desktop-pet-skill',
    steps: [
      {
        tag: 'STEP 01',
        title: 'スキルをインストール',
        desc: 'インストール済みのクライアントを自動検出し、スキルをコピー / 更新します。--mode link や --mode clone も利用可能。',
        code: 'python3 scripts/install_skill.py --target auto',
        lang: 'bash'
      },
      {
        tag: 'STEP 02',
        title: '画像バックエンドを設定（任意）',
        desc: 'クライアントに imagine / ImageGen / ImageEdit があれば不要です。それ以外は /hatch-config または image_config.py で OpenAI 互換 / Volcengine Ark / Alibaba Cloud Model Studio（Qwen-Image / Wan）エンドポイントを保存します。',
        code: '/hatch-config provider=volcengine access_key=<ARK_KEY>\n# または: /hatch-config provider=aliyun model=qwen-image-3.0 access_key=<DASHSCOPE_API_KEY>',
        lang: 'text'
      },
      {
        tag: 'STEP 03',
        title: 'ペットを説明する',
        desc: 'Pi Agent では /skill:hatch-pet、WorkBuddy では自然な言葉で説明するだけ。参考画像の添付も可能です。',
        code: '/skill:hatch-pet 黒髪の高い髷と金の歩揺、クリーム色と淡い金色の漢服に白い毛皮の襟を合わせた古風な佳人、名前は趙宜寧',
        lang: 'text'
      }
    ],
    facts: [
      '動作環境：Python 3.11+、Pillow、numpy',
      '出力先：${CODEX_HOME:-~/.codex}/pets/<pet-id>/',
      '修復上限：自動修復 3 ラウンド後に失敗行を報告'
    ],
    copied: 'コピーしました',
    copy: 'コピー'
  },
  faq: {
    eyebrow: 'FAQ',
    title: 'よくある質問',
    items: [
      { q: 'API キーがなくても使えますか？', a: '使えます。Pi Agent の imagine 拡張や WorkBuddy の ImageGen / ImageEdit で画像を生成し、record_imagegen_result.py で登録してください。run_imagegen.py を CLI から使う場合のみエンドポイント設定が必要です。' },
      { q: 'Pi Agent と WorkBuddy 以外に対応していますか？', a: 'Agent Skills のディレクトリ規約に従うクライアントなら対応可能です。install_skill.py は ~/.codebuddy/skills と ~/.agents/skills に対応しており、リポジトリを skills ディレクトリへ直接置くこともできます。' },
      { q: '透過画像を直接生成せずクロマキーを使うのはなぜ？', a: '単色背景のほうが生成が安定し、ソフトアルファと色の復元がしやすいからです。スクリプトはキャラクターの主色を避けてキー色を選び、フレームごとの色にじみ検査とデスピルで縁を取り除きます。' },
      { q: 'ランニングがその場滑りに見えるときは？', a: 'ランニング用プロンプトには 8 フレームの交互ストライドが埋め込まれており、inspect_frames.py が脚動作の指標を検査します。不合格の場合は queue_pet_repairs.py --note で足を上げて踏み出すよう指示して再生成します。' },
      { q: 'ペットはどこにインストールされますか？', a: '既定では ${CODEX_HOME:-~/.codex}/pets/<pet-id>/ に pet.json と spritesheet.webp が出力されます。pet.json には spritesheet の sha256 が記録されており、検証に使えます。' }
    ]
  },
  footer: {
    tagline: 'ひとことのキャラクター説明から、インストール可能なデスクトップペットを孵化。',
    repo: 'GitHub リポジトリ',
    skill: 'SKILL.md',
    changelog: '変更履歴',
    license: 'MIT License',
    note: 'このサイトはビルド不要の静的 HTML / CSS / JS です。just website でローカルプレビューできます。',
    rights: 'All rights reserved.'
  }
};

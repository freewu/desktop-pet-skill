window.HATCH_I18N = window.HATCH_I18N || {};
window.HATCH_I18N['en'] = {
  meta: {
    title: 'hatch-pet — Hatch a desktop pet from one line',
    description: 'Turn a one-line character description (plus an optional reference image) into an installable 8×9 sprite-sheet pet: 192×208 cells on transparent WebP, shipped with pet.json and spritesheet.webp.'
  },
  a11y: {
    skip: 'Skip to main content',
    nav: 'Primary navigation',
    themeToggle: 'Toggle light / dark mode',
    language: 'Choose language',
    demoCanvas: 'Animated demo pet preview',
    playPause: 'Play or pause animation',
    copy: 'Copy code'
  },
  nav: {
    features: 'Features',
    pipeline: 'Pipeline',
    animations: 'Animations',
    quickstart: 'Quickstart',
    faq: 'FAQ',
    github: 'GitHub',
    menu: 'Open menu',
    langLabel: 'Language'
  },
  hero: {
    badge: 'Open source · MIT · Pi Agent / WorkBuddy / Agent Skills',
    title: 'One prompt. <span class="accent">Hatch</span> a desktop pet.',
    desc: 'Turn a one-line character description (plus an optional reference image) into an installable 8×9 sprite-sheet pet: 192×208 cells on a transparent WebP, shipped with pet.json and spritesheet.webp. Your image backend does the drawing; a deterministic Python pipeline does everything else.',
    ctaPrimary: 'Get started',
    ctaSecondary: 'Explore the animations',
    stats: [
      { value: '9', label: 'animation rows' },
      { value: '57', label: 'sprite frames' },
      { value: '192×208', label: 'cell size' },
      { value: 'WebP', label: 'RGBA transparent' }
    ],
    cardTitle: 'Zhao Yining · demo-spritesheet-zhaoyining.webp',
    actionsLabel: 'Switch demo action',
    tryLabel: 'Try an action',
    visualHint: 'The demo mascot Zhao Yining plays straight from a real 1536×1872 8×9 sprite sheet — no video or GIF involved.',
    petTabsLabel: 'Switch demo pet',
    pets: [
      { id: 'zhaoyining', tab: 'Zhao Yining', title: 'Zhao Yining · demo-spritesheet-zhaoyining.webp', hint: 'The demo mascot Zhao Yining plays straight from a real 1536×1872 8×9 sprite sheet — no video or GIF involved.' },
      { id: 'sprout', tab: 'Sprout', title: 'Sprout · demo-spritesheet-sprout.webp', hint: 'The original demo mascot Sprout also reads the same 1536×1872 8×9 sprite sheet frame by frame — switch between both pets anytime.' }
    ]
  },
  clients: {
    title: 'Works with the agent clients and image backends you already use',
    items: [
      { mark: 'Pi', name: 'Pi Agent', note: '/skill:hatch-pet · supports /hatch-config' },
      { mark: 'WB', name: 'WorkBuddy', note: '~/.workbuddy/skills/hatch-pet' },
      { mark: 'CB', name: 'CodeBuddy / Agent Skills', note: '~/.codebuddy/skills/hatch-pet' },
      { mark: 'API', name: 'Image backends', note: 'imagine · ImageGen / ImageEdit · OpenAI-compatible · Volcengine Ark' }
    ]
  },
  features: {
    eyebrow: 'WHY HATCH-PET',
    title: 'Deterministic engineering around unpredictable image generation',
    desc: 'Let the model do what it is good at — drawing the character. Chroma keying, alignment, QA, atlas composition, and packaging are handled by reproducible scripts.',
    items: [
      { icon: 'prompt', title: 'Start from one sentence', desc: 'Describe the look, style, and name — an optional reference image is supported. The chroma key is picked automatically around the character palette (green characters switch to magenta).' },
      { icon: 'pipeline', title: 'Deterministic pipeline', desc: 'Prompts, layout guides, frame extraction, QA, atlas composition, previews, and packaging all run through bundled Python scripts. Every step is reproducible and inspectable.' },
      { icon: 'atlas', title: '9-row animation contract', desc: 'A fixed 8×9 grid, 192×208 cells, and a 1536×1872 transparent WebP. 57 frames cover idle, both runs, waving, jumping, failed, waiting, busy, and review.' },
      { icon: 'sparkle', title: 'Clean keying, no coloured fringe', desc: 'Soft alpha, colour un-mixing, and despill pair with per-frame spill gates so edges and corners never keep green or magenta halos.' },
      { icon: 'shield', title: 'QA gates and repair loop', desc: 'Automated checks cover keying, layout, frame count, spill, and running gait (foot_motion / foot_shift). Failed rows are queued for repair automatically, up to 3 rounds.' },
      { icon: 'install', title: 'Multi-client install and packaging', desc: 'install_skill.py copies, links, or clones into Pi Agent, WorkBuddy, CodeBuddy, and more. Packaging emits pet.json and spritesheet.webp directly.' }
    ]
  },
  pipeline: {
    eyebrow: 'PIPELINE',
    title: 'From one sentence to an installed pet',
    desc: 'Generation and processing are fully separated: the model draws, and the scripts judge, correct, and deliver.',
    steps: [
      { num: '01', title: 'Initialise the run', cmd: 'prepare_pet_run.py', desc: 'Writes pet_request.json, imagegen-jobs.json, layout guides, and per-job prompts.' },
      { num: '02', title: 'Generate the canonical base', cmd: 'record_imagegen_result.py', desc: 'Registers the canonical base image as the single character anchor for every animation row.' },
      { num: '03', title: 'Generate 9 animation rows', cmd: 'run_imagegen.py / client image tool', desc: 'Generates each row grounded on the base and guides; a mirror-safe running-left can be derived directly.' },
      { num: '04', title: 'Extract frames and run QA', cmd: 'extract_strip_frames.py → inspect_frames.py', desc: 'Keys out the background, aligns to the ground baseline, and checks layout, spill, and running leg motion.' },
      { num: '05', title: 'Compose and validate the atlas', cmd: 'compose_atlas.py → validate_atlas.py', desc: 'Builds the 1536×1872 atlas and verifies dimensions, frame counts, alpha, and mirror consistency.' },
      { num: '06', title: 'Package and repair', cmd: 'package_custom_pet.py', desc: 'Writes pet.json and spritesheet.webp; failed rows go through queue_pet_repairs.py for up to 3 repair rounds.' }
    ],
    terminalTitle: 'What a clean validation pass looks like',
    terminalNote: 'The tail steps can also run in one command: python3 scripts/finalize_pet_run.py --run-dir $RUN --install'
  },
  animations: {
    eyebrow: 'LIVE SPRITE DEMO',
    title: '9 animation rows, 57 frames, all previewable',
    desc: 'This demo loads the 1536×1872 8×9 sprite sheet directly and plays it row by row. Click any row to see its animation and frame count.',
    specTitle: 'Asset contract',
    specs: [
      { label: 'Cell', value: '192 × 208' },
      { label: 'Grid', value: '8 columns × 9 rows' },
      { label: 'Atlas', value: '1536 × 1872' },
      { label: 'Format', value: 'WebP RGBA' },
      { label: 'Total frames', value: '57' },
      { label: 'Alignment', value: 'Bottom-aligned to baseline' }
    ],
    contractNote: 'Packaging requires validate_atlas.py to report valid=true and verifies the atlas has not been swapped. Failed rows never reach the delivery package.',
    frameLabel: '{current} / {total} frames',
    play: 'Play',
    pause: 'Pause',
    rows: [
      { id: 'idle', label: 'Idle', frames: 6, desc: 'Gentle breathing bob with an occasional blink.' },
      { id: 'running-right', label: 'Run right', frames: 8, desc: 'Alternating stride with lifted feet, swinging arms, and body bounce.' },
      { id: 'running-left', label: 'Run left', frames: 8, desc: 'Mirrored from run-right with frame order preserved.' },
      { id: 'waving', label: 'Wave', frames: 4, desc: 'Raised arm wave with a happy expression.' },
      { id: 'jumping', label: 'Jump', frames: 5, desc: 'Crouch, launch, tuck legs, and land with a soft squash.' },
      { id: 'failed', label: 'Failed', frames: 8, desc: 'Droopy and sad with a little sweat drop, waiting for repair.' },
      { id: 'waiting', label: 'Waiting', frames: 6, desc: 'Looks left and right and taps a foot patiently.' },
      { id: 'running', label: 'Busy', frames: 6, desc: 'Typing away on a tiny laptop.' },
      { id: 'review', label: 'Review', frames: 6, desc: 'Nodding thoughtfully while inspecting with a magnifier.' }
    ]
  },
  qa: {
    eyebrow: 'QUALITY GATES',
    title: 'Measurable gates instead of guesswork',
    desc: 'Every row and every frame must pass. Failures automatically generate repair prompts and re-queue the job.',
    checks: [
      'Keying and alpha: clear corners, soft alpha, despill along the edges',
      'Layout check: content cannot bunch up, cross cell borders, or underfill a frame',
      'Spill gate: counts leftover key-colour pixels per frame and fails over threshold',
      'Running gait: measures foot-band silhouette motion and centroid travel to reject sliding runs',
      'Mirror consistency: compares running-left and running-right frame by frame (1px tolerance)'
    ]
  },
  quickstart: {
    eyebrow: 'QUICKSTART',
    title: 'Hatch your first pet in three steps',
    desc: 'Supports Pi Agent, WorkBuddy, and any Agent Skills client. Use your client’s built-in image tool as the image backend, or configure a compatible endpoint.',
    agentTag: 'AGENT INSTALL',
    agentTitle: 'Let your agent install it',
    agentDesc: 'Paste this prompt into Pi Agent or WorkBuddy. Your agent will clone the repo, verify the scripts and dependencies, and report how to invoke the skill.',
    agentPrompt: 'Install the skill https://github.com/freewu/desktop-pet-skill',
    steps: [
      {
        tag: 'STEP 01',
        title: 'Install the skill',
        desc: 'Detects installed clients and copies or updates the skill. You can also use --mode link or --mode clone.',
        code: 'python3 scripts/install_skill.py --target auto',
        lang: 'bash'
      },
      {
        tag: 'STEP 02',
        title: 'Configure an image backend (optional)',
        desc: 'Skip this if your client already provides imagine / ImageGen / ImageEdit. Otherwise save an OpenAI-compatible, Volcengine Ark, or Alibaba Cloud Model Studio (Qwen-Image / Wan) endpoint with /hatch-config or image_config.py.',
        code: '/hatch-config provider=volcengine access_key=<ARK_KEY>\n# or: /hatch-config provider=aliyun model=qwen-image-3.0 access_key=<DASHSCOPE_API_KEY>',
        lang: 'text'
      },
      {
        tag: 'STEP 03',
        title: 'Describe your pet',
        desc: 'Use /skill:hatch-pet in Pi Agent, or just describe the pet naturally in WorkBuddy. An optional reference image can be attached.',
        code: '/skill:hatch-pet a classical Chinese beauty with an updo and golden hairpins in a cream-and-gold hanfu, named Zhao Yining',
        lang: 'text'
      }
    ],
    facts: [
      'Requirements: Python 3.11+, Pillow, numpy',
      'Output path: ${CODEX_HOME:-~/.codex}/pets/<pet-id>/',
      'Repair limit: up to 3 automatic rounds, then failed rows are reported'
    ],
    copied: 'Copied',
    copy: 'Copy'
  },
  faq: {
    eyebrow: 'FAQ',
    title: 'Frequently asked questions',
    items: [
      { q: 'Can I use it without an API key?', a: 'Yes. Generate images with Pi Agent’s imagine extension or WorkBuddy’s ImageGen / ImageEdit tools, then register each output with record_imagegen_result.py. You only need an endpoint config when generating images through the run_imagegen.py CLI.' },
      { q: 'Which clients are supported besides Pi Agent and WorkBuddy?', a: 'Any client that follows the Agent Skills directory convention. install_skill.py supports ~/.codebuddy/skills and ~/.agents/skills, or you can drop the repository straight into your skills directory.' },
      { q: 'Why use a chroma key instead of generating transparency directly?', a: 'Flat-colour backgrounds are more reliable to generate and easier to un-mix with soft alpha. The script avoids the character’s dominant colour when picking the key, then removes fringes with per-frame spill checks and despill.' },
      { q: 'What if the running animation looks like sliding in place?', a: 'Run prompts embed an 8-frame alternating stride, and inspect_frames.py checks foot-motion metrics. If a row still fails, queue_pet_repairs.py --note can request a regenerate that emphasises lifted feet and a clear stride.' },
      { q: 'Where is the pet installed?', a: 'By default under ${CODEX_HOME:-~/.codex}/pets/<pet-id>/ with pet.json and spritesheet.webp. pet.json records the spritesheet sha256 for easy verification.' }
    ]
  },
  footer: {
    tagline: 'Hatch an installable desktop pet from one line of character description.',
    repo: 'GitHub repository',
    skill: 'SKILL.md',
    changelog: 'Changelog',
    license: 'MIT License',
    note: 'This site is plain static HTML / CSS / JS with no build step. Run just website to preview locally.',
    rights: 'All rights reserved.'
  }
};

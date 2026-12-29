window.HATCH_I18N = window.HATCH_I18N || {};
window.HATCH_I18N['es'] = {
  meta: {
    title: 'hatch-pet — Empolla una mascota de escritorio con una frase',
    description: 'Convierte una descripción de una línea (con imagen de referencia opcional) en una mascota instalable con hoja de sprites 8×9: celdas de 192×208 en WebP transparente, junto con pet.json y spritesheet.webp.'
  },
  a11y: {
    skip: 'Saltar al contenido principal',
    nav: 'Navegación principal',
    themeToggle: 'Cambiar entre modo claro y oscuro',
    language: 'Elegir idioma',
    demoCanvas: 'Vista previa animada de la mascota de demostración',
    playPause: 'Reproducir o pausar la animación',
    copy: 'Copiar código'
  },
  nav: {
    features: 'Funciones',
    pipeline: 'Flujo de trabajo',
    animations: 'Animaciones',
    quickstart: 'Inicio rápido',
    faq: 'Preguntas frecuentes',
    github: 'GitHub',
    menu: 'Abrir menú',
    langLabel: 'Idioma'
  },
  hero: {
    badge: 'Código abierto · MIT · Pi Agent / WorkBuddy / Agent Skills',
    title: 'Una frase. <span class="accent">Empolla</span> una mascota de escritorio.',
    desc: 'Convierte una descripción de una línea (con imagen de referencia opcional) en una mascota instalable con hoja de sprites 8×9: celdas de 192×208 en WebP transparente, junto con pet.json y spritesheet.webp. Tu backend de imágenes dibuja; una canalización determinista en Python hace todo lo demás.',
    ctaPrimary: 'Empezar',
    ctaSecondary: 'Ver las animaciones',
    stats: [
      { value: '9', label: 'filas de animación' },
      { value: '57', label: 'fotogramas' },
      { value: '192×208', label: 'tamaño de celda' },
      { value: 'WebP', label: 'RGBA transparente' }
    ],
    cardTitle: 'Zhao Yining · demo-spritesheet-zhaoyining.webp',
    actionsLabel: 'Cambiar acción de demostración',
    tryLabel: 'Prueba una acción',
    visualHint: 'La mascota de demostración, Zhao Yining, se reproduce directamente desde una hoja de sprites 8×9 de 1536×1872: no es un vídeo ni un GIF.',
    petTabsLabel: 'Cambiar mascota de demostración',
    pets: [
      { id: 'zhaoyining', tab: 'Zhao Yining', title: 'Zhao Yining · demo-spritesheet-zhaoyining.webp', hint: 'La mascota de demostración, Zhao Yining, se reproduce directamente desde una hoja de sprites 8×9 de 1536×1872: no es un vídeo ni un GIF.' },
      { id: 'sprout', tab: 'Sprout', title: 'Sprout · demo-spritesheet-sprout.webp', hint: 'La mascota de demostración original, Sprout, también se reproduce directamente desde la hoja de sprites 8×9 de 1536×1872; cambia entre ambas mascotas cuando quieras.' }
    ]
  },
  clients: {
    title: 'Funciona con tus clientes de agentes y backends de imágenes',
    items: [
      { mark: 'Pi', name: 'Pi Agent', note: '/skill:hatch-pet · compatible con /hatch-config' },
      { mark: 'WB', name: 'WorkBuddy', note: '~/.workbuddy/skills/hatch-pet' },
      { mark: 'CB', name: 'CodeBuddy / Agent Skills', note: '~/.codebuddy/skills/hatch-pet' },
      { mark: 'API', name: 'Backends de imágenes', note: 'imagine · ImageGen / ImageEdit · compatible con OpenAI · Volcengine Ark' }
    ]
  },
  features: {
    eyebrow: 'WHY HATCH-PET',
    title: 'Ingeniería determinista alrededor de la generación de imágenes',
    desc: 'Deja que el modelo haga lo que sabe hacer — dibujar al personaje. El recorte de croma, la alineación, el QA, el montaje del atlas y el empaquetado los hacen scripts reproducibles.',
    items: [
      { icon: 'prompt', title: 'Empieza con una frase', desc: 'Describe aspecto, estilo y nombre; admite una imagen de referencia opcional y elige el color de croma según la paleta del personaje (los personajes verdes pasan automáticamente a fondo magenta).' },
      { icon: 'pipeline', title: 'Canalización determinista', desc: 'Prompts, guías de maquetación, extracción de fotogramas, QA, montaje del atlas, vistas previas y empaquetado se ejecutan con scripts Python incluidos. Cada paso es reproducible y auditable.' },
      { icon: 'atlas', title: 'Contrato de 9 filas', desc: 'Cuadrícula fija 8×9, celdas 192×208 y WebP transparente 1536×1872. Sus 57 fotogramas cubren reposo, carrera derecha e izquierda, saludo, salto, error, espera, ocupado y revisión.' },
      { icon: 'sparkle', title: 'Recorte limpio sin halos de color', desc: 'Alfa suave, desmezcla de color y despill junto con controles de derrame por fotograma para que bordes y esquinas no conserven halos verdes ni magenta.' },
      { icon: 'shield', title: 'Puertas de QA y bucle de reparación', desc: 'Comprobaciones automáticas de recorte, maquetación, número de fotogramas, derrame de color y zancada (foot_motion / foot_shift). Las filas fallidas se ponen en cola de reparación, hasta 3 rondas.' },
      { icon: 'install', title: 'Instalación multiaplicación y empaquetado', desc: 'install_skill.py copia, enlaza o clona en Pi Agent, WorkBuddy, CodeBuddy y más. El empaquetado genera directamente pet.json y spritesheet.webp.' }
    ]
  },
  pipeline: {
    eyebrow: 'PIPELINE',
    title: 'De una frase a una mascota instalada',
    desc: 'Generación y procesado están totalmente separados: el modelo dibuja y los scripts juzgan, corrigen y entregan.',
    steps: [
      { num: '01', title: 'Inicializar la ejecución', cmd: 'prepare_pet_run.py', desc: 'Escribe pet_request.json, imagegen-jobs.json, guías de maquetación y prompts para cada tarea.' },
      { num: '02', title: 'Generar la base canónica', cmd: 'record_imagegen_result.py', desc: 'Registra la imagen base canónica como único ancla del personaje para todas las filas de animación.' },
      { num: '03', title: 'Generar las 9 filas', cmd: 'run_imagegen.py / herramienta del cliente', desc: 'Genera cada fila a partir de la base y las guías; un running-left seguro para espejo puede derivarse directamente.' },
      { num: '04', title: 'Extraer fotogramas y QA', cmd: 'extract_strip_frames.py → inspect_frames.py', desc: 'Recorta el croma, alinea a la línea de suelo y revisa maquetación, derrame de color y movimiento de piernas al correr.' },
      { num: '05', title: 'Montar y validar el atlas', cmd: 'compose_atlas.py → validate_atlas.py', desc: 'Construye el atlas 1536×1872 y valida tamaño, número de fotogramas, canal alfa y coherencia del espejo.' },
      { num: '06', title: 'Empaquetar y reparar', cmd: 'package_custom_pet.py', desc: 'Escribe pet.json y spritesheet.webp; las filas fallidas pasan por queue_pet_repairs.py hasta 3 rondas.' }
    ],
    terminalTitle: 'Así se ve una validación completa correcta',
    terminalNote: 'Los pasos finales también pueden ejecutarse con un solo comando: python3 scripts/finalize_pet_run.py --run-dir $RUN --install'
  },
  animations: {
    eyebrow: 'LIVE SPRITE DEMO',
    title: '9 filas de animación, 57 fotogramas, todo previsualizable',
    desc: 'Esta demostración carga directamente la hoja de sprites 8×9 de 1536×1872 y la reproduce fila por fila. Haz clic en cualquier fila para ver su animación y número de fotogramas.',
    specTitle: 'Contrato del recurso',
    specs: [
      { label: 'Celda', value: '192 × 208' },
      { label: 'Cuadrícula', value: '8 columnas × 9 filas' },
      { label: 'Atlas', value: '1536 × 1872' },
      { label: 'Formato', value: 'WebP RGBA' },
      { label: 'Fotogramas totales', value: '57' },
      { label: 'Alineación', value: 'Base alineada al suelo' }
    ],
    contractNote: 'Antes de empaquetar se exige que validate_atlas.py devuelva valid=true y se verifica que el atlas no haya sido sustituido. Las filas fallidas nunca entran en el paquete final.',
    frameLabel: '{current} / {total} fotogramas',
    play: 'Reproducir',
    pause: 'Pausar',
    rows: [
      { id: 'idle', label: 'Reposo', frames: 6, desc: 'Suave balanceo de respiración y algún parpadeo.' },
      { id: 'running-right', label: 'Correr a la derecha', frames: 8, desc: 'Zancada alterna con pies levantados, brazos oscilantes y rebote del cuerpo.' },
      { id: 'running-left', label: 'Correr a la izquierda', frames: 8, desc: 'Derivada por espejo de correr a la derecha conservando el orden de fotogramas.' },
      { id: 'waving', label: 'Saludar', frames: 4, desc: 'Brazo levantado saludando con expresión alegre.' },
      { id: 'jumping', label: 'Saltar', frames: 5, desc: 'Agacharse, impulsarse, recoger las piernas y amortiguar al caer.' },
      { id: 'failed', label: 'Error', frames: 8, desc: 'Cabizbajo y triste con una gota de sudor, esperando reparación.' },
      { id: 'waiting', label: 'Esperando', frames: 6, desc: 'Mira a ambos lados y golpetea un pie con paciencia.' },
      { id: 'running', label: 'Ocupado', frames: 6, desc: 'Escribiendo código a toda velocidad en un portátil diminuto.' },
      { id: 'review', label: 'Revisión', frames: 6, desc: 'Asintiendo con atención mientras inspecciona con una lupa.' }
    ]
  },
  qa: {
    eyebrow: 'QUALITY GATES',
    title: 'Puertas medibles en lugar de intuición',
    desc: 'Cada fila y cada fotograma deben superar las puertas. Si algo falla, se generan prompts de reparación y se vuelve a encolar automáticamente.',
    checks: [
      'Recorte y alfa: esquinas transparentes, alfa suave y despill en los bordes',
      'Control de maquetación: el contenido no puede amontonarse, cruzar celdas ni dejar huecos',
      'Puerta de derrame: cuenta píxeles residuales del color de croma y falla si supera el umbral',
      'Zancada al correr: mide el movimiento de la silueta del pie y el recorrido del centroide para rechazar carreras deslizantes',
      'Coherencia de espejo: compara running-left y running-right fotograma a fotograma (tolerancia de 1px)'
    ]
  },
  quickstart: {
    eyebrow: 'QUICKSTART',
    title: 'Empolla tu primera mascota en tres pasos',
    desc: 'Compatible con Pi Agent, WorkBuddy y cualquier cliente Agent Skills. Como backend de imágenes puedes usar la herramienta integrada del cliente o configurar un endpoint compatible.',
    agentTag: 'AGENT INSTALL',
    agentTitle: 'Deja que tu agente lo instale',
    agentDesc: 'Pega esta instrucción en Pi Agent o WorkBuddy: clonará el repositorio, comprobará los scripts y las dependencias, y te indicará cómo invocar la skill.',
    agentPrompt: 'Instala la skill https://github.com/freewu/desktop-pet-skill',
    steps: [
      {
        tag: 'STEP 01',
        title: 'Instalar la skill',
        desc: 'Detecta los clientes instalados y copia o actualiza la skill. También admite --mode link o --mode clone.',
        code: 'python3 scripts/install_skill.py --target auto',
        lang: 'bash'
      },
      {
        tag: 'STEP 02',
        title: 'Configurar el backend de imágenes (opcional)',
        desc: 'Si tu cliente ya ofrece imagine / ImageGen / ImageEdit, puedes omitir este paso. Si no, guarda un endpoint compatible con OpenAI, Volcengine Ark o Alibaba Cloud Model Studio (Qwen-Image / Wan) con /hatch-config o image_config.py.',
        code: '/hatch-config provider=volcengine access_key=<ARK_KEY>\n# o: /hatch-config provider=aliyun model=qwen-image-3.0 access_key=<DASHSCOPE_API_KEY>',
        lang: 'text'
      },
      {
        tag: 'STEP 03',
        title: 'Describe tu mascota',
        desc: 'Usa /skill:hatch-pet en Pi Agent o describe la mascota con lenguaje natural en WorkBuddy. Puedes adjuntar una imagen de referencia.',
        code: '/skill:hatch-pet una belleza clásica china con peinado alto y horquillas doradas, hanfu crema y dorado con cuello de piel blanca, llamada Zhao Yining',
        lang: 'text'
      }
    ],
    facts: [
      'Requisitos: Python 3.11+, Pillow, numpy',
      'Carpeta de salida: ${CODEX_HOME:-~/.codex}/pets/<pet-id>/',
      'Límite de reparación: hasta 3 rondas automáticas y luego se informan las filas fallidas'
    ],
    copied: 'Copiado',
    copy: 'Copiar'
  },
  faq: {
    eyebrow: 'FAQ',
    title: 'Preguntas frecuentes',
    items: [
      { q: '¿Puedo usarlo sin clave de API?', a: 'Sí. Genera las imágenes con la extensión imagine de Pi Agent o con ImageGen / ImageEdit de WorkBuddy y regístralas con record_imagegen_result.py. Solo necesitas configurar un endpoint si generas imágenes desde la CLI run_imagegen.py.' },
      { q: '¿Qué clientes admite además de Pi Agent y WorkBuddy?', a: 'Cualquier cliente que siga la convención de directorios de Agent Skills. install_skill.py admite ~/.codebuddy/skills y ~/.agents/skills, o puedes copiar directamente el repositorio a tu carpeta de skills.' },
      { q: '¿Por qué usar clave de croma en lugar de generar transparencia directa?', a: 'Un fondo de color plano es más estable de generar y más fácil de desmezclar con alfa suave. El script evita el color dominante del personaje al elegir la clave y después elimina los halos con controles de derrame por fotograma y despill.' },
      { q: '¿Qué hago si la carrera parece deslizarse en el sitio?', a: 'Los prompts de carrera incluyen una zancada alterna de 8 fotogramas y inspect_frames.py comprueba métricas de movimiento de pies. Si una fila falla, queue_pet_repairs.py --note puede pedir una regeneración que insista en levantar los pies y dar un paso claro.' },
      { q: '¿Dónde se instala la mascota?', a: 'Por defecto en ${CODEX_HOME:-~/.codex}/pets/<pet-id>/ con pet.json y spritesheet.webp. pet.json guarda el sha256 de la hoja de sprites para verificarla fácilmente.' }
    ]
  },
  footer: {
    tagline: 'Empolla una mascota de escritorio instalable a partir de una frase descriptiva.',
    repo: 'Repositorio de GitHub',
    skill: 'SKILL.md',
    changelog: 'Registro de cambios',
    license: 'MIT License',
    note: 'Esta web es HTML / CSS / JS estático sin paso de compilación. Ejecuta just website para verla en local.',
    rights: 'Todos los derechos reservados.'
  }
};

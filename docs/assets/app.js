(function () {
  'use strict';

  var I18N = window.HATCH_I18N || {};
  var DEFAULT_LANG = 'zh-CN';
  var LANG_STORAGE = 'hatch-pet-lang';
  var THEME_STORAGE = 'hatch-pet-theme';
  var PET_STORAGE = 'hatch-pet-demo-pet';

  // Demo pets. Every sheet follows the same 8x9 contract (1536x1872, 57 frames).
  var PETS = [
    { id: 'zhaoyining', src: 'assets/demo-spritesheet-zhaoyining.webp?v=zhaoyining' },
    { id: 'sprout', src: 'assets/demo-spritesheet-sprout.webp?v=sprout' }
  ];
  PETS.forEach(function (pet) {
    pet.image = new Image();
    pet.image.src = pet.src;
  });

  var ROW_SPEC = [
    { id: 'idle', row: 0, frames: 6, ms: 165 },
    { id: 'running-right', row: 1, frames: 8, ms: 85 },
    { id: 'running-left', row: 2, frames: 8, ms: 85 },
    { id: 'waving', row: 3, frames: 4, ms: 140 },
    { id: 'jumping', row: 4, frames: 5, ms: 120 },
    { id: 'failed', row: 5, frames: 8, ms: 150 },
    { id: 'waiting', row: 6, frames: 6, ms: 170 },
    { id: 'running', row: 7, frames: 6, ms: 110 },
    { id: 'review', row: 8, frames: 6, ms: 170 }
  ];
  var HERO_IDS = ['idle', 'running-right', 'running-left', 'waving', 'jumping'];
  var FRAME_WORDS = { 'zh-CN': '帧', 'zh-TW': '幀', en: 'frames', ja: 'フレーム', es: 'fotogramas' };
  var FRAME_UNITS = { 'zh-CN': '帧', 'zh-TW': '幀', en: 'f', ja: 'コマ', es: 'fot.' };

  var FEATURE_ICONS = {
    prompt: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3c3.6 3.4 6 7.1 6 10.3A6 6 0 0 1 6 13.3C6 10.1 8.4 6.4 12 3Z"/><path d="M9.5 14.4h5M12 11.8v5.2"/></svg>',
    pipeline: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="6" cy="6" r="2.4"/><circle cx="18" cy="6" r="2.4"/><circle cx="6" cy="18" r="2.4"/><circle cx="18" cy="18" r="2.4"/><path d="M8.4 6h7.2M8.4 18h7.2M6 8.4v7.2M18 8.4v7.2"/></svg>',
    atlas: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3.2" y="3.2" width="7.4" height="7.4" rx="1.6"/><rect x="13.4" y="3.2" width="7.4" height="7.4" rx="1.6"/><rect x="3.2" y="13.4" width="7.4" height="7.4" rx="1.6"/><rect x="13.4" y="13.4" width="7.4" height="7.4" rx="1.6"/></svg>',
    sparkle: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M11 3.5l1.8 5.2 5.2 1.8-5.2 1.8L11 17.5l-1.8-5.2L4 10.5l5.2-1.8L11 3.5Z"/><path d="M18.5 15.5l.8 2.2 2.2.8-2.2.8-.8 2.2-.8-2.2-2.2-.8 2.2-.8.8-2.2Z"/></svg>',
    shield: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3l7 2.8v5.4c0 4.4-2.9 7.9-7 9.8-4.1-1.9-7-5.4-7-9.8V5.8L12 3Z"/><path d="M8.8 12.2l2.2 2.2 4.3-4.5"/></svg>',
    install: '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><rect x="3" y="4.2" width="18" height="15.6" rx="2.6"/><path d="M7.2 9.4l2.8 2.4-2.8 2.4M12.5 14.2h4.3"/></svg>'
  };

  function esc(value) {
    return String(value == null ? '' : value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function safeGet(key) {
    try { return window.localStorage.getItem(key); } catch (e) { return null; }
  }

  function safeSet(key, value) {
    try { window.localStorage.setItem(key, value); } catch (e) { /* ignore */ }
  }

  function getNested(obj, path) {
    return String(path).split('.').reduce(function (acc, part) {
      return acc && acc[part] != null ? acc[part] : undefined;
    }, obj);
  }

  function format(template, vars) {
    return String(template).replace(/\{(\w+)\}/g, function (_, key) {
      return vars && vars[key] != null ? vars[key] : '';
    });
  }

  function normalizeLang(input) {
    if (!input) return null;
    var s = String(input).toLowerCase();
    if (s === 'zh' || s === 'zh-cn' || s === 'zh-hans' || s.indexOf('zh-hans') === 0 || s.indexOf('zh-cn') === 0) return 'zh-CN';
    if (s === 'zh-tw' || s === 'zh-hant' || s.indexOf('zh-tw') === 0 || s.indexOf('zh-hk') === 0 || s.indexOf('zh-mo') === 0 || s.indexOf('zh-hant') === 0) return 'zh-TW';
    if (s === 'en' || s.indexOf('en-') === 0) return 'en';
    if (s === 'ja' || s.indexOf('ja-') === 0) return 'ja';
    if (s === 'es' || s.indexOf('es-') === 0) return 'es';
    return null;
  }

  function detectInitialLang() {
    var params = new URLSearchParams(window.location.search);
    var candidates = [params.get('lang'), safeGet(LANG_STORAGE), navigator.language].concat(navigator.languages || []);
    for (var i = 0; i < candidates.length; i += 1) {
      var mapped = normalizeLang(candidates[i]);
      if (mapped && I18N[mapped]) return mapped;
    }
    return DEFAULT_LANG;
  }

  var $ = function (sel) { return document.querySelector(sel); };

  var langSelect = $('#lang-select');
  var themeToggle = $('#theme-toggle');
  var navToggle = $('#nav-toggle');
  var navLinks = $('#nav-links');
  var heroStats = $('#hero-stats');
  var heroActions = $('#hero-actions');
  var heroCanvas = $('#hero-canvas');
  var clientList = $('#client-list');
  var featuresGrid = $('#features-grid');
  var pipelineList = $('#pipeline-list');
  var demoCanvas = $('#demo-canvas');
  var demoToggle = $('#demo-toggle');
  var demoCounter = $('#demo-counter');
  var demoInfoTitle = $('#demo-info-title');
  var demoInfoDesc = $('#demo-info-desc');
  var rowList = $('#row-list');
  var specList = $('#spec-list');
  var miniAtlas = $('#mini-atlas');
  var qaChecks = $('#qa-checks');
  var quickstartSteps = $('#quickstart-steps');
  var quickFacts = $('#quick-facts');
  var faqList = $('#faq-list');
  var heroPetTabs = $('#hero-pet-tabs');
  var demoPetTabs = $('#demo-pet-tabs');
  var petCardTitle = $('.pet-card-title');
  var visualHintEl = $('.visual-hint');

  var currentLang = DEFAULT_LANG;
  var t = I18N[DEFAULT_LANG];
  var heroUserPicked = false;
  var copiedTimer = null;
  var activePetId = detectInitialPet();

  function petById(id) {
    for (var i = 0; i < PETS.length; i += 1) {
      if (PETS[i].id === id) return PETS[i];
    }
    return null;
  }

  function detectInitialPet() {
    var params = new URLSearchParams(window.location.search);
    var candidates = [params.get('pet'), safeGet(PET_STORAGE)];
    for (var i = 0; i < candidates.length; i += 1) {
      var id = String(candidates[i] || '').toLowerCase();
      if (petById(id)) return petById(id).id;
    }
    return PETS[0].id;
  }

  function getActivePet() {
    return petById(activePetId) || PETS[0];
  }

  function getActiveSheet() {
    return getActivePet().image;
  }

  function localizedPet(id) {
    var list = (t && t.hero && t.hero.pets) || [];
    for (var i = 0; i < list.length; i += 1) {
      if (list[i].id === id) return list[i];
    }
    return { id: id, tab: id, title: id, hint: '' };
  }

  function specFor(id) {
    for (var i = 0; i < ROW_SPEC.length; i += 1) {
      if (ROW_SPEC[i].id === id) return ROW_SPEC[i];
    }
    return ROW_SPEC[0];
  }

  function rowText(id) {
    var rows = (t && t.animations && t.animations.rows) || [];
    for (var i = 0; i < rows.length; i += 1) {
      if (rows[i].id === id) return rows[i];
    }
    return { id: id, label: id, frames: specFor(id).frames, desc: '' };
  }

  function createPlayer(canvas, initialRow, opts) {
    opts = opts || {};
    var ctx = canvas.getContext('2d');
    ctx.imageSmoothingEnabled = false;
    var rowId = initialRow || 'idle';
    var frame = 0;
    var playing = true;
    var lastTs = 0;
    var rafId = null;

    function draw() {
      var image = getActiveSheet();
      if (!image || !image.complete || !image.naturalWidth) return;
      var spec = specFor(rowId);
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.imageSmoothingEnabled = false;
      ctx.drawImage(image, frame * 192, spec.row * 208, 192, 208, 0, 0, canvas.width, canvas.height);
    }

    function tick(ts) {
      rafId = window.requestAnimationFrame(tick);
      var image = getActiveSheet();
      if (!playing || !image || !image.complete || !image.naturalWidth) {
        lastTs = ts;
        return;
      }
      if (!lastTs) lastTs = ts;
      var spec = specFor(rowId);
      var elapsed = ts - lastTs;
      if (elapsed >= spec.ms) {
        var advance = Math.floor(elapsed / spec.ms);
        lastTs += advance * spec.ms;
        frame = (frame + advance) % spec.frames;
        draw();
        if (opts.onFrame) opts.onFrame(frame);
      }
    }

    return {
      start: function () {
        if (rafId == null) rafId = window.requestAnimationFrame(tick);
      },
      select: function (id) {
        if (!id || !specFor(id)) return;
        rowId = id;
        frame = 0;
        lastTs = 0;
        draw();
        if (opts.onFrame) opts.onFrame(0);
        if (opts.onSelect) opts.onSelect(id);
      },
      refresh: function () {
        draw();
        if (opts.onFrame) opts.onFrame(frame);
      },
      toggle: function () {
        playing = !playing;
        lastTs = 0;
        return playing;
      },
      isPlaying: function () { return playing; },
      getRow: function () { return rowId; },
      getFrame: function () { return frame; }
    };
  }

  var heroPlayer = createPlayer(heroCanvas, 'idle', {
    onSelect: function (id) {
      syncHeroChips(id);
    }
  });

  var demoPlayer = createPlayer(demoCanvas, 'idle', {
    onFrame: function (frame) {
      updateDemoCounter(frame);
    },
    onSelect: function (id) {
      demoRowSelected(id);
    }
  });

  function updateDemoCounter(frame) {
    var spec = specFor(demoPlayer.getRow());
    demoCounter.textContent = format(t.animations.frameLabel, { current: frame + 1, total: spec.frames });
  }

  function updateDemoToggle() {
    demoToggle.textContent = demoPlayer.isPlaying() ? t.animations.pause : t.animations.play;
  }

  function renderMiniAtlas() {
    var activeId = demoPlayer.getRow();
    var cells = [];
    ROW_SPEC.forEach(function (spec) {
      for (var c = 0; c < 8; c += 1) {
        var filled = c < spec.frames;
        var active = filled && spec.id === activeId;
        cells.push('<span class="' + (filled ? 'filled' : '') + (active ? ' active' : '') + '"></span>');
      }
    });
    miniAtlas.innerHTML = cells.join('');
  }

  function syncRowButtons() {
    var activeId = demoPlayer.getRow();
    Array.prototype.forEach.call(rowList.querySelectorAll('.row-btn'), function (btn) {
      var active = btn.dataset.row === activeId;
      btn.classList.toggle('active', active);
      btn.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
  }

  function updateDemoInfo() {
    var id = demoPlayer.getRow();
    var row = rowText(id);
    var spec = specFor(id);
    demoInfoTitle.textContent = row.label + ' · ' + spec.frames + ' ' + (FRAME_WORDS[currentLang] || 'frames');
    demoInfoDesc.textContent = row.desc;
    updateDemoCounter(demoPlayer.getFrame());
    updateDemoToggle();
  }

  function demoRowSelected() {
    syncRowButtons();
    renderMiniAtlas();
    updateDemoInfo();
  }

  function drawRowThumbs() {
    var image = getActiveSheet();
    if (!image || !image.complete || !image.naturalWidth) return;
    Array.prototype.forEach.call(document.querySelectorAll('.row-thumb'), function (canvas) {
      var ctx = canvas.getContext('2d');
      var row = Number(canvas.dataset.thumbRow);
      ctx.imageSmoothingEnabled = false;
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      ctx.drawImage(image, 0, row * 208, 192, 208, 0, 0, canvas.width, canvas.height);
    });
  }

  function refreshSheets() {
    heroPlayer.refresh();
    demoPlayer.refresh();
    drawRowThumbs();
  }

  PETS.forEach(function (pet) {
    pet.image.addEventListener('load', function () {
      if (pet.id === activePetId) refreshSheets();
    });
  });

  function renderPetTabs() {
    var html = PETS.map(function (pet) {
      var loc = localizedPet(pet.id);
      var active = pet.id === activePetId;
      return '<button class="pet-tab' + (active ? ' active' : '') + '" type="button" role="tab" data-pet-tab="' + esc(pet.id) + '" aria-selected="' + (active ? 'true' : 'false') + '">' + esc(loc.tab) + '</button>';
    }).join('');
    [heroPetTabs, demoPetTabs].forEach(function (el) {
      if (el) el.innerHTML = html;
    });
  }

  function syncPetCopy() {
    var loc = localizedPet(activePetId);
    if (petCardTitle) petCardTitle.textContent = loc.title;
    if (visualHintEl) visualHintEl.textContent = loc.hint;
  }

  function setActivePet(id) {
    var pet = petById(id);
    if (!pet || pet.id === activePetId) return;
    activePetId = pet.id;
    safeSet(PET_STORAGE, activePetId);
    renderPetTabs();
    syncPetCopy();
    heroPlayer.select(heroPlayer.getRow());
    demoPlayer.select(demoPlayer.getRow());
    drawRowThumbs();
    refreshSheets();
    updateDemoInfo();
  }

  /* ---------- Rendering ---------- */

  function renderHeroStats() {
    heroStats.innerHTML = t.hero.stats.map(function (item) {
      return '<div><dt>' + esc(item.value) + '</dt><dd>' + esc(item.label) + '</dd></div>';
    }).join('');
  }

  function renderClients() {
    clientList.innerHTML = t.clients.items.map(function (item) {
      return '<li><span class="client-mark">' + esc(item.mark) + '</span>' +
        '<span class="client-text"><strong>' + esc(item.name) + '</strong><span>' + esc(item.note) + '</span></span></li>';
    }).join('');
  }

  function renderFeatures() {
    featuresGrid.innerHTML = t.features.items.map(function (item) {
      var icon = FEATURE_ICONS[item.icon] || FEATURE_ICONS.prompt;
      return '<article class="feature-card"><span class="feature-icon">' + icon + '</span>' +
        '<h3>' + esc(item.title) + '</h3><p>' + esc(item.desc) + '</p></article>';
    }).join('');
  }

  function renderPipeline() {
    pipelineList.innerHTML = t.pipeline.steps.map(function (step) {
      return '<li class="pipeline-step"><span class="step-num">' + esc(step.num) + '</span>' +
        '<div class="step-body"><h3>' + esc(step.title) + '</h3>' +
        '<span class="step-cmd">' + esc(step.cmd) + '</span>' +
        '<p>' + esc(step.desc) + '</p></div></li>';
    }).join('');
  }

  function renderHeroActions() {
    var activeId = heroPlayer.getRow();
    heroActions.innerHTML = HERO_IDS.map(function (id) {
      var row = rowText(id);
      var active = id === activeId;
      return '<button class="chip' + (active ? ' active' : '') + '" type="button" data-row="' + id + '" aria-pressed="' + (active ? 'true' : 'false') + '">' +
        esc(row.label) + '</button>';
    }).join('');
  }

  function syncHeroChips(activeId) {
    Array.prototype.forEach.call(heroActions.querySelectorAll('.chip'), function (chip) {
      var active = chip.dataset.row === (activeId || heroPlayer.getRow());
      chip.classList.toggle('active', active);
      chip.setAttribute('aria-pressed', active ? 'true' : 'false');
    });
  }

  function renderRows() {
    var activeId = demoPlayer.getRow();
    rowList.innerHTML = ROW_SPEC.map(function (spec) {
      var row = rowText(spec.id);
      var active = spec.id === activeId;
      return '<button class="row-btn' + (active ? ' active' : '') + '" type="button" data-row="' + spec.id + '" aria-pressed="' + (active ? 'true' : 'false') + '">' +
        '<canvas class="row-thumb" width="48" height="52" data-thumb-row="' + spec.row + '" aria-hidden="true"></canvas>' +
        '<span class="row-btn-meta"><span class="row-btn-label">' + esc(row.label) + '</span>' +
        '<span class="row-btn-frames">' + spec.frames + ' ' + esc(FRAME_UNITS[currentLang] || 'f') + '</span></span></button>';
    }).join('');
    drawRowThumbs();
  }

  function renderSpecs() {
    specList.innerHTML = t.animations.specs.map(function (item) {
      return '<li><span>' + esc(item.label) + '</span><span>' + esc(item.value) + '</span></li>';
    }).join('');
  }

  function renderQa() {
    qaChecks.innerHTML = t.qa.checks.map(function (check) {
      return '<li>' + esc(check) + '</li>';
    }).join('');
  }

  function renderQuickstart() {
    quickstartSteps.innerHTML = t.quickstart.steps.map(function (step) {
      return '<article class="quick-card"><span class="quick-tag">' + esc(step.tag) + '</span>' +
        '<h3>' + esc(step.title) + '</h3><p>' + esc(step.desc) + '</p>' +
        '<div class="code-block"><pre><code>' + esc(step.code) + '</code></pre>' +
        '<button class="copy-btn" type="button" aria-label="' + esc(t.a11y.copy) + '">' + esc(t.quickstart.copy) + '</button></div></article>';
    }).join('');
    quickFacts.innerHTML = t.quickstart.facts.map(function (fact) {
      return '<li>' + esc(fact) + '</li>';
    }).join('');
  }

  function renderFaq() {
    faqList.innerHTML = t.faq.items.map(function (item) {
      return '<details class="faq-item"><summary><span>' + esc(item.q) + '</span><span class="faq-icon" aria-hidden="true">+</span></summary>' +
        '<div class="faq-body"><p>' + esc(item.a) + '</p></div></details>';
    }).join('');
  }

  function renderAll() {
    document.querySelectorAll('[data-i18n]').forEach(function (el) {
      var value = getNested(t, el.dataset.i18n);
      if (typeof value === 'string') el.textContent = value;
    });
    document.querySelectorAll('[data-i18n-html]').forEach(function (el) {
      var value = getNested(t, el.dataset.i18nHtml);
      if (typeof value === 'string') el.innerHTML = value;
    });
    document.querySelectorAll('[data-i18n-attr]').forEach(function (el) {
      String(el.dataset.i18nAttr).split(';').forEach(function (pair) {
        var bits = pair.split(':');
        if (bits.length < 2) return;
        var attr = bits[0].trim();
        var value = getNested(t, bits.slice(1).join(':').trim());
        if (typeof value === 'string') el.setAttribute(attr, value);
      });
    });

    renderHeroStats();
    renderClients();
    renderFeatures();
    renderPipeline();
    renderHeroActions();
    renderRows();
    renderSpecs();
    renderMiniAtlas();
    updateDemoInfo();
    renderPetTabs();
    syncPetCopy();
    renderQa();
    renderQuickstart();
    renderFaq();
  }

  function applyLanguage(lang, persist) {
    var next = I18N[lang] ? lang : DEFAULT_LANG;
    currentLang = next;
    t = I18N[currentLang];
    document.documentElement.lang = currentLang;
    document.title = t.meta.title;
    var metaDesc = document.querySelector('meta[name="description"]');
    if (metaDesc) metaDesc.setAttribute('content', t.meta.description);
    var ogTitle = document.querySelector('meta[property="og:title"]');
    if (ogTitle) ogTitle.setAttribute('content', t.meta.title);
    var ogDesc = document.querySelector('meta[property="og:description"]');
    if (ogDesc) ogDesc.setAttribute('content', t.meta.description);
    langSelect.value = currentLang;
    if (persist) safeSet(LANG_STORAGE, currentLang);
    renderAll();
  }

  /* ---------- Theme ---------- */

  function updateThemeMeta(theme) {
    var meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.setAttribute('content', theme === 'dark' ? '#08100c' : '#f7faf5');
  }

  function initTheme() {
    var theme = document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light';
    document.documentElement.dataset.theme = theme;
    updateThemeMeta(theme);
  }

  themeToggle.addEventListener('click', function () {
    var next = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    document.documentElement.dataset.theme = next;
    updateThemeMeta(next);
    safeSet(THEME_STORAGE, next);
  });

  /* ---------- Navigation ---------- */

  function closeNav() {
    navLinks.classList.remove('open');
    navToggle.setAttribute('aria-expanded', 'false');
  }

  navToggle.addEventListener('click', function () {
    var open = navLinks.classList.toggle('open');
    navToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
  });

  navLinks.addEventListener('click', function (e) {
    if (e.target.closest('a')) closeNav();
  });

  /* ---------- Copy buttons ---------- */

  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text).then(function () { return true; }, function () { return fallbackCopy(text); });
    }
    return Promise.resolve(fallbackCopy(text));
  }

  function fallbackCopy(text) {
    var ta = document.createElement('textarea');
    ta.value = text;
    ta.setAttribute('readonly', '');
    ta.style.position = 'fixed';
    ta.style.opacity = '0';
    document.body.appendChild(ta);
    ta.select();
    var ok = false;
    try { ok = document.execCommand('copy'); } catch (e) { ok = false; }
    document.body.removeChild(ta);
    return ok;
  }

  document.addEventListener('click', function (e) {
    var copyBtn = e.target.closest('.copy-btn');
    if (copyBtn) {
      var block = copyBtn.closest('.code-block');
      var code = block ? block.querySelector('code') : null;
      if (!code) return;
      copyText(code.textContent).then(function () {
        if (copiedTimer) window.clearTimeout(copiedTimer);
        copyBtn.classList.add('copied');
        copyBtn.textContent = t.quickstart.copied;
        copiedTimer = window.setTimeout(function () {
          copyBtn.classList.remove('copied');
          copyBtn.textContent = t.quickstart.copy;
        }, 1700);
      });
      return;
    }

    var petTab = e.target.closest('[data-pet-tab]');
    if (petTab) {
      setActivePet(petTab.dataset.petTab);
      return;
    }

    var rowBtn = e.target.closest('.row-btn');
    if (rowBtn && demoPlayer) {
      demoPlayer.select(rowBtn.dataset.row);
      return;
    }

    var chip = e.target.closest('#hero-actions .chip');
    if (chip && heroPlayer) {
      heroUserPicked = true;
      heroPlayer.select(chip.dataset.row);
      return;
    }

    if (!e.target.closest('.nav')) closeNav();
  });

  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeNav();
  });

  langSelect.addEventListener('change', function () {
    applyLanguage(langSelect.value, true);
  });

  demoToggle.addEventListener('click', function () {
    demoPlayer.toggle();
    updateDemoToggle();
  });

  /* ---------- Boot ---------- */

  initTheme();
  var yearEl = document.getElementById('year');
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());

  applyLanguage(detectInitialLang(), false);
  heroPlayer.start();
  demoPlayer.start();
  refreshSheets();

  var prefersReduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (!prefersReduced) {
    window.setInterval(function () {
      if (document.hidden || heroUserPicked) return;
      var idx = HERO_IDS.indexOf(heroPlayer.getRow());
      var next = HERO_IDS[(idx + 1) % HERO_IDS.length];
      if (next !== heroPlayer.getRow()) heroPlayer.select(next);
    }, 3400);
  }
})();

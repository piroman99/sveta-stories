// Зарянка — VN-эп1 «Пролог + Приёмная». Движок без зависимостей.
// Тумблеры: текст (подстрочник) ⇄ голос закадра ⇄ музыка — независимы.
// Навигация: → далее, ← назад, «Авто» — само листается; конец серии = экран, не авто-тизер.
// Голос — ПОСТРАНИЧНО (pg.vo), иначе 51 страница Приёмной не озвучивается.
(function () {
  const D = window.VN;
  const $ = (id) => document.getElementById(id);
  const bgA = $("bg-a"), bgB = $("bg-b"), bgv = $("bgv");
  const castEls = Array.from(document.querySelectorAll("#cast .sprite"));
  const propEl = document.querySelector("#props .prop");   // статичный предмет сцены (скамейка)
  const box = $("box"), nameEl = $("name"), textEl = $("text"), chapter = $("chapter");
  const chLabel = $("chlabel"), pageno = $("pageno");   // глава + номер страницы
  const hud = $("hud"), title = $("title"), vlayer = $("vlayer"), znak = $("znak"), vskip = $("vskip");
  const music = $("music"), voice = $("voice"), sfx = $("sfx");
  const cinema = $("cinema"), avm = $("avm"), skip = $("skip");
  const endScr = $("end"), prevBtn = $("prev"), nextBtn = $("next");
  const creditsEl = $("credits"), crList = $("crlist");   // титры (ролл)
  const crView = $("crview"), dedEl = $("ded");           // вьюпорт титров / посвящение
  const brk = $("brk");                     // акварельная перебивка между сценами
  const ovlEl = $("ovl");                    // титр-слой кадра (pg.ovl)
  const fxEl = $("fx");                      // эффекты КОДОМ поверх кадра (pg.fx): мигалки, свет
  const transEl = $("trans"), transLogo = $("translogo");  // долгий переход + лого
  const stage = $("stage");                 // корень сцены: сюда вешаются состояния (curt)
  // тизер: файл и его наличие задаёт content.js (D.avm). Кнопки «▶ Тизер»
  // прячутся, пока тизера нет — никаких чужих роликов и битых ссылок.
  const AVM = assetUrl(D.avm || "");

  const qp = new URLSearchParams(location.search);
  const OVL_OFF = qp.get("ovl") === "0";     // ?ovl=0 — кадр без титр-слоя (для пиксельных проверок)
  // ?pageno=0 — без номера страницы: нужно для съёмок кадров и тизера,
  // где цифра в углу лишняя. Кнопки в интерфейсе нет намеренно — Иван
  // 2026-12-11: «не знаю, стоит ли городить отключение» → не городим.
  const PAGENO_OFF = qp.get("pageno") === "0";
  const INSTANT = qp.get("instant") === "1";     // не печатать по буквам (для скриншотов)
  const SHOT = qp.has("node");
  // ?ovln=N — тест-хук: показать ровно N букв надписи; ?ovlp=P — показать срез прогресса P (0..1)
  const OVL_N = qp.has("ovln") ? Math.max(0, parseInt(qp.get("ovln"), 10) || 0) : null;
  const OVL_P = qp.has("ovlp") ? Math.min(1, Math.max(0, parseFloat(qp.get("ovlp")) || 0)) : null;

  let curBg = "", curVo = "";
  let bgActive = bgA, other = bgB, typing = null;
  let musicKey = "", cinemaOpen = false, started = false, curNode = -1;
  let textOn = qp.get("text") !== "0";
  let voiceOn = qp.get("voice") !== "0";
  let musicOn = qp.get("music") !== "0";
  // Авто-режим включён ПО УМОЛЧАНИЮ (Иван 2026-10-21: «запускаться надо … авто сразу»);
  // отключается тумблером или адресом ?auto=0.
  const AUTO_DEFAULT = qp.get("auto") !== "0";
  let autoOn = AUTO_DEFAULT;

  let autoTimer = null, playToken = 0;
  let paused = qp.get("pause") === "1";
  // титр-слой: строки ждут свою фразу и печатаются под озвучку (0 ₽, решение Ивана 2026-11-04)
  let OVL_SPANS = [], OVL_LINES = [], OVL_PLATES = [], OVL_TICK = null, OVL_VOD = 0;
  let ovlRun = 0, ovlLast = 0;
  let ty = null, tyPaused = false;
  // Сборник историй: обложка обязана показывать НАЗВАНИЕ рассказа, поэтому надписи
  // видны по умолчанию (в «Обычном дне Светы» было наоборот — Иван, 2026-10-21).
  // Скрыть для сравнения: ?titles=0.
  if (qp.get("titles") === "0") document.body.classList.add("notitles");
  // PACE = общий темп новеллы. 1.0 — как было, 0.8 = на 20% быстрее (решение Ивана 2026-10-19).
  // Для «Светы» 0.8 оказалось слишком быстро для прозы (жалоба 2026-11-29:
  // «слишком быстрый подстрочник») — по умолчанию 1.0, авто-пауза длиннее.
  // Можно переопределить из адреса: ?pace=0.9 — для сравнения на глаз.
  const PACE = (function () {
    const v = parseFloat(qp.get("pace"));
    return isFinite(v) && v >= 0.3 && v <= 2 ? v : 1.0;
  })();
  const AUTO_BASE = 700 * PACE, AUTO_PER_CHAR = 38 * PACE, AUTO_GAP = 800 * PACE;

  // ---------- скорость чтения (просьба Ивана, 2026-12-01) ----------
  // Кнопка 1× / 1.5× / 2×: ускоряет ПЕЧАТЬ, АВТО-ПАУЗУ и ГОЛОС (playbackRate),
  // музыку не трогает. Запоминается в localStorage; можно задать адресом ?rate=1.5
  const RATE_KEY = "stories.rate.v1";
  const RATES = [1, 1.5, 2];
  let rate = (function () {
    const v = parseFloat(qp.get("rate"));
    if (isFinite(v) && v >= 1 && v <= 2) return v;
    const s = parseFloat(localStorage.getItem(RATE_KEY));
    return RATES.indexOf(s) >= 0 ? s : 1;
  })();
  function rateLabel(r) { return (r === 1 ? "1" : String(r)) + "×"; }
  function typeMs() { return Math.max(4, Math.round(18 * PACE / rate)); }

  const NODES = D.nodes;
  // плоский список страниц всех сцен → единая навигация вперёд/назад
  const SCENES = [];
  NODES.forEach((nd, ni) => {
    if (nd.t === "scene") nd.pages.forEach((_, pi) => SCENES.push({ n: ni, p: pi }));
  });
  const scriptStart = {};
  SCENES.forEach((s, i) => { if (!(s.n in scriptStart)) scriptStart[s.n] = i; });
  // Узлы-финалы развилки (история 2): после последней страницы такого узла
  // серия кончается, в соседний финал читатель не проваливается.
  const FORK_END = new Set();
  NODES.forEach((nd) => (nd.fork || []).forEach((o) => FORK_END.add(o.node)));
  let pos = 0;

  // ---------- ПРОГРЕСС И ОГЛАВЛЕНИЕ ----------
  // Иван 2026-11-09: третья кнопка на заставке — оглавление «как в книге»:
  // главы с подпунктами, счёт страниц, первая фраза, метка «пройдено».
  // Пройденное помнит localStorage (раньше движок вообще не помнил, где ты).
  // Иван 2026-12-04: две истории живут на ОДНОМ origin (piroman99.github.io),
  // а ключ прогресса был один — дочитал одну, вторая считает себя пройденной.
  // Теперь ключ на историю: сборка кладёт D.story, адрес ?story= перекрывает.
  const STORY_ID = (function () {
    const q = String(qp.get("story") || "").replace(/[^A-Za-z0-9_.-]/g, "").slice(0, 32);
    return q || String(D.story || "sveta");
  })();
  const PROG_KEY = "sveta.progress.v2." + STORY_ID;
  function progLoad() {
    try {
      const v = JSON.parse(localStorage.getItem(PROG_KEY) || "null");
      if (v && typeof v.max === "number" && v.max >= 0) {
        return Math.min(Math.floor(v.max), SCENES.length - 1);
      }
    } catch (e) {}
    return -1;
  }
  function progSave() {
    try { localStorage.setItem(PROG_KEY, JSON.stringify({ max: progMax, at: Date.now() })); } catch (e) {}
  }
  let progMax = progLoad();        // дальний индекс SCENES, до которого дошли (-1 = ещё не начинали)
  let cheatFreeze = false;         // пасхалка «iddqd»: пока смотрим кадры, прогресс не пишем
  function progMark(i) {
    if (SHOT || cheatFreeze || i < 0) return;   // скриншоты и переход по пасхалке прогресс не трогают
    if (i > progMax) { progMax = i; progSave(); }
  }
  function pagesWord(n) {
    const a = Math.abs(n) % 100, b = a % 10;
    if (a > 10 && a < 20) return "страниц";
    if (b === 1) return "страница";
    if (b >= 2 && b <= 4) return "страницы";
    return "страниц";
  }

  // Структура оглавления: глава → узлы content.js.
  // Если content.js отдал D.chapters (главы с узлами), оглавление строится по нему;
  // иначе используется старая карта «Зарянки» (для её сборки).
  const TOC = (D.chapters && D.chapters.length) ? D.chapters.map((c) => ({
    t: c.t,
    items: (c.items || []).map((it) => [it[0], it[1] || ""]),
  })) : [
    { t: "Пролог", items: [
      ["s1", "Клич «Марс — дело общее»"],
      ["p6", "Вторая Марсианская"],
      ["p7", "Недостроенный корабль"],
      ["p8", "Стыковка у станции"],
      ["s3", "Зал · вопрос"],
      ["s4", "Ролик на скорую руку"],
      ["s5a", "Площадь · лозунг"],
      ["s5b", "Триумф"],
      ["s6", "Открытый конкурс"],
      ["s7", "Тысячи людей"],
    ] },
    { t: "Кабинет Старика", items: [["starik", ""]] },
    { t: "Приёмная", items: [["reception", ""]] },
    { t: "Аллея у ворот", items: [["steps", "Ступени"], ["alley", "У ворот"]] },
  ];

  function nodeById(id) {
    for (let i = 0; i < NODES.length; i++) if (NODES[i].id === id) return i;
    return -1;
  }
  function nodeStart(id) {                 // первая страница узла в SCENES
    const ni = nodeById(id);
    return ni < 0 ? -1 : (ni in scriptStart ? scriptStart[ni] : -1);
  }
  function nodePages(id) {
    const ni = nodeById(id);
    return ni < 0 ? 0 : ((NODES[ni].pages || []).length);
  }
  function nodeExcerpt(id) {               // первая фраза узла — как первая строка в книге
    const ni = nodeById(id);
    const pg = ni >= 0 && NODES[ni].pages && NODES[ni].pages[0];
    if (!pg || !pg.tx) return "";
    let s = String(pg.tx).split("\n")[0].trim();
    const m = s.match(/^[^.!?…]{14,}?[.!?…]/);
    if (m) s = m[0];
    if (s.length > 64) s = s.slice(0, 63).replace(/[\s,;:—–-]+$/, "") + "…";
    return s;
  }

  const tocEl = $("toc"), tocList = $("toclist"), tocNote = $("tocnote");
  let tocShown = false;
  function tocIsOpen() { return tocShown; }

  function renderToc() {
    if (!tocList) return;
    tocList.innerHTML = "";
    const hereId = (started && SCENES[pos]) ? NODES[SCENES[pos].n].id : null;
    TOC.forEach((ch) => {
      const st0 = nodeStart(ch.items[0][0]);
      const total = ch.items.reduce((s, it) => s + nodePages(it[0]), 0);
      const box = document.createElement("div");
      box.className = "toc-chap";
      // строка главы: сама кликабельна (ведёт на первую страницу главы)
      const head = document.createElement("button");
      head.type = "button";
      const lockedCh = !(st0 >= 0 && st0 <= progMax);
      head.className = "toc-row toc-chaprow" + (lockedCh ? " locked" : "") +
                       (st0 >= 0 && st0 <= progMax ? " done" : "") +
                       (ch.items.length === 1 && ch.items[0][0] === hereId ? " here" : "");
      head.disabled = lockedCh;
      const hn = document.createElement("span");
      hn.className = "n";
      hn.textContent = ch.t;
      const hp = document.createElement("span");
      hp.className = "pg";
      hp.textContent = total + " " + pagesWord(total);
      head.appendChild(hn);
      head.appendChild(hp);
      const ex = nodeExcerpt(ch.items[0][0]);
      if (ex) {
        const sn = document.createElement("span");
        sn.className = "sn";
        sn.textContent = ex;
        hn.appendChild(sn);
      }
      head.onclick = (e) => { e.stopPropagation(); if (!lockedCh) tocJump(st0); };
      box.appendChild(head);
      // подпункты — только там, где их реально несколько
      if (ch.items.length > 1) {
        ch.items.forEach((it) => {
          const id = it[0], label = it[1] || it[0];
          const st = nodeStart(id);
          if (st < 0) return;
          const cnt = nodePages(id);
          const locked = st > progMax;
          const b = document.createElement("button");
          b.type = "button";
          b.className = "toc-row" + (locked ? " locked" : "") +
                        (st <= progMax ? " done" : "") + (id === hereId ? " here" : "");
          b.disabled = locked;
          b.dataset.node = id;
          b.dataset.start = String(st);
          const n = document.createElement("span");
          n.className = "n";
          n.textContent = label;
          const p = document.createElement("span");
          p.className = "pg";
          p.textContent = cnt + " " + pagesWord(cnt);
          b.appendChild(n);
          b.appendChild(p);
          b.onclick = (e) => { e.stopPropagation(); if (!locked) tocJump(st); };
          const sub = document.createElement("div");
          sub.className = "toc-sub";
          sub.appendChild(b);
          box.appendChild(sub);
        });
      }
      tocList.appendChild(box);
    });
    if (tocNote) {
      const all = SCENES.length;
      tocNote.textContent = progMax < 0
        ? "ещё не начато · всего " + all + " " + pagesWord(all)
        : (progDone() ? "пройдено до конца · " + all + " " + pagesWord(all)
                      : "пройдено до стр. " + (progMax + 1) + " из " + all);
    }
  }

  function tocOpen() {
    if (!tocEl) return;
    renderToc();
    tocShown = true;
    tocEl.classList.add("show");
    tocEl.setAttribute("aria-hidden", "false");
    if (tocList) tocList.scrollTop = 0;
  }
  function tocClose() {
    if (!tocEl) return;
    tocShown = false;
    tocEl.classList.remove("show");
    tocEl.setAttribute("aria-hidden", "true");
  }
  function tocJump(i) {
    tocClose();
    const go = () => { if (started) enterPos(i, true); else beginAt(i); };
    if (PRELOAD_OFF) return go();               // предзагрузка выключена — без ожидания
    plWarm(i);                                   // тянем кадры выбранной главы
    const want = plUrls(i).filter((u) => !/\.mp3(\?|$)/.test(u));
    plWhen(want, 2500).then(go);                  // ждём кадр не дольше 2.5 с
  }
  // запуск сразу с выбранной страницы (значок и посвящение — только через «Начать»)
  function beginAt(i) {
    started = true; starting = false; pendingGo = null;
    plWarmAll();                       // весь эпизод догружаем в фоне
    const btn = $("start");
    if (btn) { btn.textContent = "Начать"; btn.title = ""; }
    hideScreens();
    tryFullscreen();
    wakeOn();
    if (music.src && musicOn) music.play().catch(() => {});
    enterPos(i, true);
    updateStartBtn();
  }

  // ---------- пасхалка «iddqd»: переход на страницу ----------
  // Нужна, чтобы смотреть кадры и спрайты, не правя адрес руками. Открывается
  // набором iddqd (ловится по e.code — раскладка не важна) или пятью тапами по
  // названию главы / логотипу (телефон, клавиатуры нет).
  const jumpEl = $("jump"), jumpIn = $("jump-in"), jumpForm = $("jump-form"),
        jumpHint = $("jump-hint");
  let jumpShown = false;
  // «alley» -> «Аллея у ворот · У ворот» — чтобы в подсказке было по-человечески
  const NODE_LABEL = (() => {
    const m = {};
    TOC.forEach((ch) => ch.items.forEach((it) => {
      m[it[0]] = it[1] ? ch.t + " · " + it[1] : ch.t;
    }));
    return m;
  })();

  function jumpWhere() {              // «где я сейчас» одной строкой
    const total = SCENES.length;
    if (!started || pos < 0 || pos >= total) {
      return "всего " + total + " " + pagesWord(total) + " · ещё не начато";
    }
    const s = SCENES[pos], id = NODES[s.n].id;
    return "всего " + total + " · сейчас " + (pos + 1) + " (" +
           (NODE_LABEL[id] || id) + ", стр. " + (s.p + 1) + ")";
  }

  function jumpOpen() {
    if (!jumpEl) return;
    jumpShown = true;
    jumpEl.classList.add("show");
    jumpEl.setAttribute("aria-hidden", "false");
    jumpHint.textContent = jumpWhere();
    jumpHint.classList.remove("bad");
    if (jumpIn) {
      jumpIn.value = (started && pos >= 0) ? String(pos + 1) : "";
      jumpIn.focus();
      jumpIn.select();
    }
  }
  function jumpClose() {
    if (!jumpEl) return;
    jumpShown = false;
    jumpEl.classList.remove("show");
    jumpEl.setAttribute("aria-hidden", "true");
    if (jumpIn) jumpIn.blur();
  }

  // «42» — абсолютная страница; «alley 4» / «alley:4» — узел и страница в нём;
  // «alley» — первая страница узла. Возвращает индекс в SCENES или -1.
  function jumpParse(raw) {
    const s = String(raw || "").trim().toLowerCase().replace(/[«»"'.,]/g, "");
    if (!s) return -1;
    const m = s.match(/^([a-zа-яё0-9_-]+)\s*[:\/ ]\s*(\d+)$/);
    if (m) {
      const ni = nodeById(m[1]);
      if (ni < 0) return -1;
      const cnt = (NODES[ni].pages || []).length;
      const p = parseInt(m[2], 10) - 1;
      if (!(p >= 0 && p < cnt)) return -1;
      return scriptStart[ni] + p;
    }
    const ni2 = nodeById(s);
    if (ni2 >= 0) return scriptStart[ni2];
    if (/^\d+$/.test(s)) {
      const n = parseInt(s, 10);
      if (n >= 1 && n <= SCENES.length) return n - 1;
    }
    return -1;
  }

  function jumpGo(raw) {
    const i = jumpParse(raw);
    if (i < 0) {
      jumpHint.textContent = "не понял: «" + String(raw || "").trim() + "» · нужно 1…" +
                             SCENES.length + " или «alley 4»";
      jumpHint.classList.add("bad");
      return;
    }
    cheatFreeze = true;               // с этого момента прогресс не пишем
    jumpClose();
    tocJump(i);                       // тот же путь, что из оглавления (включая старт с заставки)
  }

  // «Начать» превращается в «Продолжить», если уже что-то пройдено.
  // Если серия дойдена до конца — снова «Начать» (продолжать с последней
  // страницы бессмысленно), а галочки в оглавлении остаются.
  function progDone() {
    if (progMax < 0) return false;
    if (progMax >= SCENES.length - 1) return true;
    const s = SCENES[progMax];
    if (!s) return false;
    const nd = NODES[s.n];
    // дошли до конца финала развилки — серия пройдена, даже если в списке есть второй финал
    return !!nd && FORK_END.has(nd.id) && s.p === nd.pages.length - 1;
  }
  function updateStartBtn() {
    const btn = $("start");
    if (!btn || started || starting) return;
    if (progMax > 0 && !progDone()) {
      btn.textContent = "Продолжить";
      btn.title = "С " + (progMax + 1) + "-й страницы";
    } else {
      btn.textContent = "Начать";
      btn.title = progDone() ? "Серия пройдена — можно пересмотреть" : "";
    }
  }

  let resetArmed = false, resetT = null;
  function resetProg() {
    const b = $("toc-reset");
    if (!resetArmed) {                    // защита от случайного клика: два шага
      resetArmed = true;
      if (b) { b.classList.add("arm"); b.textContent = "Точно? Прогресс сотрётся"; }
      clearTimeout(resetT);
      resetT = setTimeout(() => {
        resetArmed = false;
        if (b) { b.classList.remove("arm"); b.textContent = "Сбросить прогресс"; }
      }, 4000);
      return;
    }
    clearTimeout(resetT);
    resetArmed = false;
    if (b) { b.classList.remove("arm"); b.textContent = "Сбросить прогресс"; }
    progMax = -1;
    try { localStorage.removeItem(PROG_KEY); } catch (e) {}
    renderToc();
    updateStartBtn();
  }

  // ---------- ПРЕДЗАГРУЗКА ----------
  // Кадры/голос качаются ЗАРАНЕЕ, чтобы не мигали во время просмотра.
  // Список берём из content.js (nd.bg / pg.cast / pg.vo / D.chars / D.music) —
  // ручной манифест не нужен, будущий контент подхватится сам.
  // ?preload=0 — выключить (и авто-отключка в режиме скриншотов ?node=N,
  // если явно не сказано ?node=N&preload=1).
  const PRELOAD_OFF = qp.get("preload") === "0" || (SHOT && qp.get("preload") !== "1");
  const PL_CONC = 4;                    // одновременных запросов (не душим канал)
  // --- ПАМЯТЬ: горячее окно вместо «весь эпизод в RAM» -------------------
  // Замер 2026-11-10 (_mem_probe.py): полная предзагрузка эп1 держала в памяти
  // 271 МБ декодированных битмапов (42 картинки 1080p × 8.3 МБ) + 13.6 МБ blob'ов.
  // На телефоне это гарантированная смерть вкладки. Теперь держим только окно
  // вокруг текущей страницы (PL_AHEAD вперёд, PL_BEHIND назад) и не больше
  // PL_CAP байт; остальное выкидываем — байты уже в HTTP-кеше браузера, повторный
  // запрос идёт с диска, а не из сети. ?plcap=32 — поменять потолок (МБ).
  const PL_CAP = Math.max(24, parseInt(qp.get("plcap") || "64", 10) || 64) * 1e6;
  const PL_AHEAD = 8, PL_BEHIND = 2, PL_MIN_KEEP = 4;
  const plImg = new Map();              // url -> HTMLImageElement (держит декод)
  const plBytes = new Map();            // url -> декодированные байты (W*H*4)
  const plKeep = new Set();             // url'ы, которые сейчас нужны — не трогать
  const plKeepOrder = [];               // они же от ближнего к дальнему
  const plAud = new Map();              // url -> blob: (мгновенный старт без сети)
  const plVid = new Map();
  const plMiss = new Set();             // 404 — второй раз не просим
  const plSeen = new Map();             // "kind|url" -> задача (чтобы не дублировать)
  let plQ = [], plActive = 0, plDone = 0, plTotal = 0, plSeq = 0;

  function plStat() {
    if (started) return;          // полоска живёт только на заставке: после старта
                                  // фоновая догрузка не должна её оживлять
    const el = $("pl"), bar = $("plbar"), txt = $("pltext");
    const pct = plTotal ? Math.round(plDone * 100 / plTotal) : 100;
    if (bar) bar.style.width = pct + "%";
    const fin = plTotal > 0 && plDone >= plTotal;
    if (txt) { txt.textContent = fin ? "" : (plTotal ? "загрузка " + pct + "%" : ""); txt.classList.toggle("done", fin); }
    if (el) el.classList.toggle("done", fin);
  }

  function plPush(url, kind, prio) {
    if (PRELOAD_OFF || !url) return;
    if (kind === "img" && (plImg.has(url) || plMiss.has(url))) return;
    const key = kind + "|" + url, ex = plSeen.get(key);
    if (ex) { if (prio < ex.prio) ex.prio = prio; return; }   // уже в очереди — только поднимаем приоритет
    const t = { url: url, kind: kind, prio: prio, seq: plSeq++ };
    plSeen.set(key, t); plQ.push(t); plTotal++; plStat(); plPump();
  }

  function plRun(t) {
    const url = t.url;
    if (t.kind === "img") {
      return new Promise((res) => {
        const im = new Image();
        plImg.set(url, im);
        im.decoding = "async";
        const fin = () => res();
        im.onload = () => {
          plBytes.set(url, (im.naturalWidth || 0) * (im.naturalHeight || 0) * 4);
          (im.decode ? im.decode() : Promise.resolve()).then(fin, fin);
        };
        im.onerror = () => { plImg.delete(url); plBytes.delete(url); plMiss.add(url); fin(); };
        im.src = url;
      });
    }
    const store = t.kind === "audio" ? plAud : plVid;
    if (store.has(url) || plMiss.has(url)) return Promise.resolve();
    return fetch(url, { cache: "force-cache" })
      .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(r.status))))
      .then((b) => { store.set(url, URL.createObjectURL(b)); })
      .catch(() => { plMiss.add(url); });
  }

  // сколько декодированных байт держим сейчас
  function plImgBytes() { let s = 0; plBytes.forEach((v) => { s += v; }); return s; }

  // выкинуть картинку из памяти (битмап освобождается, когда на него нет ссылок;
  // сам файл остаётся в HTTP-кеше — повторный plPush возьмёт его с диска)
  function plDrop(url) {
    if (!plImg.has(url)) return;
    const im = plImg.get(url);
    plImg.delete(url); plBytes.delete(url);
    plSeen.delete("img|" + url);       // можно попросить заново
    try { im.onload = im.onerror = null; im.removeAttribute("src"); } catch (e) {}
  }

  // держим не больше PL_CAP байт: лишнее выкидываем.
  // Сначала то, что вообще не в окне; если всё ещё много — с хвоста окна
  // (самые дальние страницы), но первые PL_MIN_KEEP url'ов не трогаем никогда:
  // это текущая страница.
  function plTrim() {
    if (PRELOAD_OFF) return;
    let bytes = plImgBytes();
    if (bytes <= PL_CAP) return;
    const keys = Array.from(plImg.keys());   // Map хранит порядок вставки — старые первыми
    for (let i = 0; i < keys.length && bytes > PL_CAP; i++) {
      const u = keys[i];
      if (plKeep.has(u)) continue;
      bytes -= (plBytes.get(u) || 0);
      plDrop(u);
    }
    for (let i = plKeepOrder.length - 1; i >= PL_MIN_KEEP && bytes > PL_CAP; i--) {
      const u = plKeepOrder[i];
      if (!plImg.has(u)) continue;
      bytes -= (plBytes.get(u) || 0);
      plDrop(u);
    }
  }

  // голос: blob'ы тоже не держим вечно — 318 файлов ≈ 25 МБ RAM, на телефоне
  // это лишние сотни мегабайт после перекодировки в память вкладки.
  // Музыку НЕ трогаем: она играет из своего blob'а, отзыв оборвал бы трек.
  function plDropAud(url) {
    if (url.indexOf("audio/vo/") !== 0) return;
    const b = plAud.get(url);
    plAud.delete(url);
    plSeen.delete("audio|" + url);       // можно попросить заново
    if (b) { try { URL.revokeObjectURL(b); } catch (e) {} }
  }
  function plTrimAud() {
    if (PRELOAD_OFF) return;
    plAud.forEach((_, url) => { if (!plKeep.has(url)) plDropAud(url); });
  }

  // фоновая догрузка ВСЕХ кадров эпизода — после входа в историю.
  // Замер: 18 картинок / 3.5 МБ на всю новеллу; держать их декодированными
  // нельзя (plTrim выкинет за PL_CAP), но в HTTP-кеше они остаются — листание
  // перестаёт мигать. Приоритет 5: очередь видимого окна всегда впереди.
  // фоновая догрузка КАДРОВ ТЕКУЩЕЙ ГЛАВЫ — после входа в историю.
  // Было: перебирались ВСЕ страницы серии (208 стр. = ~39 МБ кадров и голоса,
  // вместе с ОБОИМИ финалами) — на телефоне это минуты загрузки и трафик за то,
  // что читатель, может, и не откроет. Теперь только своя глава и только картинки:
  // голос и музыка тянутся окном вокруг страницы (plWarm). Приоритет 5: очередь
  // видимого окна всегда впереди.
  let plAllAt = 0;
  function plWarmAll() {
    if (PRELOAD_OFF || plAllAt) return;
    plAllAt = setTimeout(function () {
      const s = SCENES[pos] || SCENES[0];
      const nd = s && NODES[s.n];
      const first = nd ? scriptStart[s.n] : 0;
      const n = nd ? nd.pages.length : 0;
      for (let i = first; i < first + n; i++) plPage(i, 5, true);
      plAllAt = -1;
    }, 1500);
  }

  function plPump() {
    while (plActive < PL_CONC && plQ.length) {
      let bi = 0;
      for (let i = 1; i < plQ.length; i++) {
        const a = plQ[i], b = plQ[bi];
        if (a.prio < b.prio || (a.prio === b.prio && a.seq < b.seq)) bi = i;
      }
      const t = plQ.splice(bi, 1)[0];
      plActive++;
      plRun(t).then(() => {}, () => {}).then(() => { plActive--; plDone++; plStat(); plPump(); });
    }
    if (!plActive && !plQ.length) { plTrim(); plTrimAud(); }   // очередь пуста — лишнее отпускаем
  }

  function plPage(i, prio, imgOnly) {
    const s = SCENES[i]; if (!s) return;
    const nd = NODES[s.n], pg = nd.pages[s.p];
    if (s.p === 0) plPush(assetUrl(nd.bg), "img", prio);
    if (pg.bg) plPush(assetUrl(pg.bg), "img", prio);
    if (pg.cast) [pg.cast.l, pg.cast.r].forEach((c) => {
      if (!c) return;
      plPush(charUrl(c[0], c[1]), "img", prio);
      plPush(charUrl(c[0], "neutral"), "img", prio);
    });
    if (imgOnly) return;                  // фоновой догрузке главы звук не нужен
    // тема музыки этой страницы: тянем заранее, чтобы смена шла без паузы
    // (раньше все темы качались на заставке — 14 МБ до «Начать»)
    const mu = pageMusic(s);
    if (mu && D.music[mu]) plPush(assetUrl(D.music[mu]), "audio", prio + 2);
    voList(pg, nd).forEach((u) => plPush(u, "audio", prio));
  }
  // все url'ы страницы — одним списком (для plPage и для plKeep)
  function plUrls(i) {
    const s = SCENES[i]; if (!s) return [];
    const nd = NODES[s.n], pg = nd.pages[s.p], out = [];
    if (s.p === 0 && nd.bg) out.push(assetUrl(nd.bg));
    if (pg.bg) out.push(assetUrl(pg.bg));
    if (nd.prop && nd.prop.src) out.push(assetUrl(nd.prop.src));
    if (pg.cast) [pg.cast.l, pg.cast.r].forEach((c) => {
      if (!c) return;
      out.push(charUrl(c[0], c[1]));
      out.push(charUrl(c[0], "neutral"));
    });
    voList(pg, nd).forEach((u) => out.push(u));   // голос — тоже часть «окна»
    if (pg.sfx) out.push(assetUrl(pg.sfx));        // звук сцены — рядом, стартует сразу
    return out;
  }
  function plNode(ni, prio) {
    const nd = NODES[ni]; if (!nd || nd.t !== "scene") return;
    plPush(assetUrl(nd.bg), "img", prio);
    voList(null, nd).forEach((u) => plPush(u, "audio", prio));
  }

  // url значка перехода с версией файла (иначе Pages отдаёт старую картинку из кеша)
  function transLogoUrl() { return assetUrl("img/trans_logo.png"); }

  // стартовая предзагрузка: только то, что нужно для входа + голос/музыка.
  // Кадры остального эпизода тянутся по ходу чтения (plWarm), а не все 46 МБ сразу.
  function plBuild() {
    if (PRELOAD_OFF) return;
    plPush(assetUrl("img/logo.png"), "img", 0);
    // жетон долгого перехода есть только в «Зарянке» — в сборнике файла нет
    // (был лишний 404 на старте, 2026-12-10)
    if (NODES.some((nd) => nd.trans === "fade")) plPush(transLogoUrl(), "img", 0);
    NODES.forEach((nd) => { if (nd.t === "znak") plPush(assetUrl(nd.video), "video", 0); });
    // музыка: только тема, с которой начинается чтение. Раньше здесь тянулись ВСЕ
    // темы серии (4 файла ≈ 14 МБ) ещё до нажатия «Начать» — заставка ждала музыку,
    // которую читатель услышит через полчаса. Остальные качает plPage/plWarm по ходу.
    const firstMusic = SCENES.length ? pageMusic(SCENES[0]) : "";
    if (firstMusic && D.music[firstMusic]) plPush(assetUrl(D.music[firstMusic]), "audio", 0);
    Object.keys(D.chars || {}).forEach((w) => {       // спрайты — только база (нейтрал)
      const ch = D.chars[w];
      plPush(assetUrl(ch.base), "img", 60);
    });
    plWarm(progMax > 0 && !progDone() ? progMax : 0);   // первые страницы и окно
  }

  // при входе на страницу — держим окно вокруг неё: впереди PL_AHEAD страниц
  // предзагружены, позади PL_BEHIND ещё живы, остальное отпускаем
  function plWarm(from) {
    if (PRELOAD_OFF) return;
    const hi = Math.min(SCENES.length, from + PL_AHEAD);
    const lo = Math.max(0, from - PL_BEHIND);
    plKeep.clear(); plKeepOrder.length = 0;
    const keepPage = (i) => plUrls(i).forEach((u) => {
      if (!plKeep.has(u)) { plKeep.add(u); plKeepOrder.push(u); }
    });
    plKeep.add(assetUrl("img/logo.png")); plKeep.add(transLogoUrl());
    keepPage(from);                                       // текущая — первая в списке
    for (let i = from + 1; i < hi; i++) keepPage(i);       // потом вперёд
    for (let i = from - 1; i >= lo; i--) keepPage(i);      // и чуть назад
    const nd = SCENES[from] ? NODES[SCENES[from].n] : null;
    if (nd && nd.bg) plKeep.add(assetUrl(nd.bg));
    if (nd && nd.t === "znak") plKeep.add(assetUrl(nd.video));
    for (let i = from; i < hi; i++) plPage(i, i < from + 3 ? 0 : 1);   // очередь сети
    plTrim();                          // и сразу отпускаем то, что уехало за окно
    plTrimAud();
  }

  // ждём готовности конкретных url (только для старейшего запуска)
  function plWhen(list, ms) {
    const lim = Math.ceil((ms || 15000) / 100);
    return Promise.all(list.map((u) => new Promise((res) => {
      let n = 0;
      const tick = () => {
        if (plMiss.has(u)) return res();
        const im = plImg.get(u);
        if (im && im.complete && im.naturalWidth) return res();
        if (plAud.has(u) || plVid.has(u)) return res();
        if (n++ > lim) return res();   // не держим зрителя бесконечно
        setTimeout(tick, 100);
      };
      tick();
    })));
  }

  // ---------- версия файлов в адресе (кэш) ----------
  // Кадры, музыка и тизер лежат под постоянными именами: после пересъёмки или
  // замены трека браузер (и особенно Safari на iPhone) отдаёт СТАРЫЙ файл из
  // своего кеша, и правка «не видна» (жалоба Ивана 2026-12-10).
  // Сборка кладёт в content.js поле ver = хеш всех файлов сборки; здесь он
  // приклеивается к адресу. Озвучка версионируется отдельно (voVer — хеш сегментов).
  function assetUrl(u) {
    if (!u) return u;
    if (/[?&]v=/.test(u)) return u;
    const v = D.ver || D.voVer || 1;
    return u + (u.indexOf("?") >= 0 ? "&" : "?") + "v=" + v;
  }

  // ---------- фон / спрайт ----------
  // кадр ещё не декодирован? тогда НЕ гасим старый фон (иначе мелькнёт чёрный):
  // держим текущий кадр и меняем, когда новый готов (окно предзагрузки 2026-11-10)
  function plReady(url) {
    const im = plImg.get(url);
    return !!(im && im.complete && im.naturalWidth);
  }
  function setBg(url) {
    url = assetUrl(url);
    if (url === curBg) return;
    curBg = url;
    if (PRELOAD_OFF || !url || plReady(url)) return setBgNow(url);
    const want = url;
    plPush(want, "img", 0);
    plWhen([want], 2500).then(() => { if (curBg === want) setBgNow(want); });
  }
  function setBgNow(url) {
    clearCam();                         // при смене фона гасим наезд камеры
    other.style.backgroundImage = url ? `url("${url}")` : "none";
    other.classList.add("on");
    if (INSTANT) { other.style.transition = "none"; other.style.opacity = 1; }
    bgActive.classList.remove("on");
    if (INSTANT) bgActive.style.opacity = 0;
    [bgActive, other] = [other, bgActive];
  }

  // ---------- живой кадр (луп) ----------
  // Страница может задать pg.anim = "img/anim/<кадр>.webm": поверх статичного
  // кадра играет зацикленное видео (снег за стеклом, вспышки салюта). Грузится
  // только когда страница реально показана (preload="none"), поэтому на старте
  // лишних мегабайт нет. Не загрузилось/нет элемента — остаётся статичный кадр.
  let curAnim = "";
  const ANIM_OFF = !!(window.matchMedia
    && window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  function setAnim(url) {
    url = url ? assetUrl(url) : "";
    if (url === curAnim) return;
    curAnim = url;
    if (!bgv) return;
    if (!url || ANIM_OFF) {
      bgv.classList.remove("on");
      try { bgv.pause(); } catch (e) {}
      return;
    }
    const want = url;
    if (bgv.dataset.src !== want) {
      bgv.dataset.src = want;
      bgv.dataset.mp4 = "";
      bgv.classList.remove("on");
      bgv.src = want;
      try { bgv.load(); } catch (e) {}
    }
    const go = () => {
      if (curAnim !== want) return;
      bgv.classList.add("on");
      const p = bgv.play();
      if (p && p.catch) p.catch(() => {});
    };
    if (bgv.readyState >= 2) go();
    else bgv.addEventListener("loadeddata", go, { once: true });
  }
  // Safari без VP9: тот же луп лежит рядом в .mp4 — берём его, если webm не пошёл
  if (bgv) {
    bgv.addEventListener("error", () => {
      const u = bgv.dataset.src || "";
      if (!u || !/\.webm(\?|$)/.test(u) || bgv.dataset.mp4) return;
      bgv.dataset.mp4 = "1";
      bgv.src = u.replace(/\.webm(\?|$)/, ".mp4$1");
      try { bgv.load(); } catch (e) {}
      const p = bgv.play();
      if (p && p.catch) p.catch(() => {});
    });
  }

  // ---------- камера: «наезд» = ДВУХБИТ ОДНИМ КАДРОМ (широкий → врезка) ----------
  // pg.cam = {from,to,x,y,hold,dur}: start wide, then push in to (x,y) over dur s.
  let camTimer = null;
  function clearCam() {
    clearTimeout(camTimer); camTimer = null;
    [bgA, bgB].forEach((el) => {
      el.style.transition = ""; el.style.transform = ""; el.style.transformOrigin = "";
    });
  }
  function applyCam(pg) {
    clearTimeout(camTimer); camTimer = null;
    const el = bgActive; if (!el) return;
    const c = pg && pg.cam;
    if (!c) { el.style.transition = ""; el.style.transform = ""; el.style.transformOrigin = ""; return; }
    const x = (c.x != null ? c.x : 0.5) * 100, y = (c.y != null ? c.y : 0.5) * 100;
    const from = (c.from != null ? c.from : 1), to = (c.to != null ? c.to : 1.4);
    el.style.transition = "none";
    el.style.transformOrigin = x + "% " + y + "%";
    el.style.transform = "scale(" + from + ")";
    void el.offsetWidth;                 // зафиксировать «широкий» кадр (бит 1)
    if (INSTANT) { el.style.transform = "scale(" + to + ")"; return; }
    const hold = (c.hold != null ? c.hold : 0.9) * 1000 * PACE,
          dur = (c.dur != null ? c.dur : 3.4) * PACE;
    camTimer = setTimeout(() => {        // бит 2: плавный наезд
      el.style.transition = "opacity .6s ease, transform " + dur + "s ease-in-out";
      el.style.transform = "scale(" + to + ")";
    }, hold);
  }
  // ---------- персонажи: ДВА слота, эмоции, кроссфейд, говорящий ярко ----------
  // Слот 0 = левый, слот 1 = правый. Кто на сцене — из pg.cast {l,r,speak},
  // его пишет _vn2_build.py. Эмоции — из D.chars[who].emos (нейтр. = база).
  function charUrl(who, emo) {
    const ch = D.chars && D.chars[who];
    if (!ch) return null;
    return assetUrl((ch.emos && (ch.emos[emo] || ch.emos.neutral)) || ch.base || null);
  }
  // Предмет сцены (скамейка): ставится по УЗЛУ (nd.prop) и НИЧЕГО не анимирует.
  // Пустое значение = убрать (например, на странице CG, где кадр рисуется целиком).
  function applyProp(p) {
    if (!propEl) return;
    if (!p || !p.src) { propEl.classList.remove("on"); propEl.removeAttribute("src"); return; }
    const src = assetUrl(p.src);
    if (propEl.getAttribute("src") !== src) propEl.src = src;
    propEl.style.left = p.left || "50%";
    propEl.style.bottom = p.bottom || "-3%";
    propEl.style.height = p.h || "40%";
    propEl.classList.add("on");
  }
  function applySlot(i, who, emo) {
    const el = castEls[i]; if (!el) return;
    // сброс инлайновой opacity: в режиме скриншота (INSTANT) она ставится в 1 и
    // иначе переживает снятие класса .on — спрайт остаётся видимым на CG-странице
    if (!who) { el.classList.remove("on", "dim", "breathe"); el.style.opacity = ""; return; }
    const url = charUrl(who, emo);
    if (!url) { el.classList.remove("on", "dim", "breathe"); el.style.opacity = ""; return; }
    el.dataset.base = charUrl(who, "neutral") || url;
    if (el.getAttribute("src") !== url) el.src = url;
    el.classList.toggle("seated", !!(D.chars && D.chars[who] && D.chars[who].seated));
    el.classList.add("on", "breathe");
    if (INSTANT) { el.style.transition = "none"; el.style.opacity = 1; }
  }
  function renderCast(c) {
    c = c || {};
    const l = c.l, r = c.r, sp = c.speak;
    applySlot(0, l && l[0], l && l[1]);
    applySlot(1, r && r[0], r && r[1]);
    // Сидящего НЕ центруем, когда он остался один (правка 2026-11-05, сцена «аллея»):
    // скамейка-проп стоит на месте, и от центровки фигура уезжала бы с неё.
    const seated = (who) => !!(who && D.chars && D.chars[who] && D.chars[who].seated);
    const solo = !(l && r) && !seated(l && l[0]) && !seated(r && r[0]);
    castEls[0].classList.toggle("solo", solo);
    castEls[1].classList.toggle("solo", solo);
    castEls[0].classList.toggle("dim", !!(l && r && sp && l[0] !== sp));
    castEls[1].classList.toggle("dim", !!(l && r && sp && r[0] !== sp));
  }
  function clearCast() { castEls.forEach((el) => el.classList.remove("on", "dim", "breathe", "solo", "seated")); }
  // нет файла эмоции -> откат на базовый спрайт (движок готов к доб. эмоциям)
  castEls.forEach((el) => el.addEventListener("error", () => {
    if (el.dataset.base && el.getAttribute("src") !== el.dataset.base) el.src = el.dataset.base;
  }));

  // ---------- музыка ----------
  // Смена трека = короткий фейд-аут → подмена источника → фейд-ин.
  // Без этого переход пролог→кабинет Старика начинался с резкого обрыва трека.
  let fadeT = null;
  // Громкость, к которой стремится музыка. 1 = обычная; меньше — приглушение на
  // долгом переходе (флешбэк в кабинет). Нужна именно цель, а не разовый fade:
  // на стыке пролог→кабинет трек ещё и подменяется (setMusic), и без общей цели
  // фейд-ин подмены возвращал бы полную громкость прямо в затемнении.
  let duck = 1;
  function fadeTo(v, ms, done) {
    clearInterval(fadeT);
    const from = music.volume, t0 = performance.now();
    fadeT = setInterval(() => {
      const k = Math.min(1, (performance.now() - t0) / Math.max(1, ms));
      music.volume = from + (v - from) * k;
      if (k >= 1) { clearInterval(fadeT); music.volume = v; if (done) done(); }
    }, 30);
  }
  // приглушить/вернуть музыку (только если она вообще играет)
  function duckTo(v, ms) {
    duck = v;
    if (musicOn && started && !music.paused) fadeTo(v, ms);
  }
  // тема для страницы s: последняя @music НАЗАД от неё в своём узле, иначе тема узла
  function pageMusic(s) {
    const nd = NODES[s.n];
    if (!nd) return "";
    for (let j = s.p; j >= 0; j--) {
      const pg = nd.pages[j];
      if (pg && pg.music) return pg.music;
    }
    return nd.music || "";
  }
  // msOut/msIn — длина фейда; по умолчанию короткий (смена темы внутри сцены),
  // на стыке «картинка -> титры» передаётся длинный (Иван 2026-12-13: «через fade»).
  function setMusic(key, msOut, msIn) {
    if (key === musicKey) return;
    musicKey = key;
    // Фон закольцован всегда, а тема титров на время ролла идёт ОДИН раз:
    // повтор ей включает crMusicEnd() уже на экране конца серии.
    // (до 2026-12-17 здесь стояло !! и фон вставал через 161–165 с)
    music.loop = !(D.crMusic && key === D.crMusic);
    const src = assetUrl(D.music[key]);
    if (!src) return;
    const swap = () => {
      music.src = plAud.get(src) || src;   // предзагруженный blob — стартует мгновенно
      music.volume = 0;
      if (musicOn && started) music.play().catch(() => {});
      fadeTo(duck, msIn || 700);
    };
    if (musicOn && started && !music.paused) fadeTo(0, msOut || PACE * 380, swap);
    else { swap(); music.volume = 1; }
  }

  // ---------- звуки сцены (@sfx) ----------
  // Второй канал: короткий звук на страницу (выстрелы, щелчок, дверь). Один
  // <audio> на все, звуки не накладываются: новая страница = новый звук.
  // Музыка под звуком уходит до 30 % и возвращается сама — иначе выстрел
  // звучит «из-за стены» (музыка −17.8 LUFS против пика −1.3 у звука).
  const SFX_DUCK = 0.30;
  const SFX_DUCK_IN = 250;
  const SFX_DUCK_OUT = 900;
  let sfxDucked = false;
  let sfxName = "";      // какой звук играет сейчас — чтобы продолжать его на след. странице
  function sfxRestore() {
    if (!sfxDucked) return;
    sfxDucked = false;
    duckTo(1, SFX_DUCK_OUT);
  }
  function stopSfx() {
    if (!sfx.paused) sfx.pause();
    sfx.removeAttribute("src");
    sfx.onended = null;
    sfxName = "";
    sfxRestore();
  }
  function playSfx(pg) {
    const src = pg && pg.sfx ? assetUrl(pg.sfx) : "";
    // Тот же звук на следующей странице — продолжаем с того же места, а не
    // начинаем заново: сирена звучит две страницы подряд (@sfx на каждой).
    if (src && src === sfxName && !sfx.paused && voiceOn) return;
    stopSfx();
    if (!src || !voiceOn) return;   // выключен «Голос» — сцена без звуков
    sfxName = src;
    sfx.src = plAud.get(src) || src;
    sfx.volume = 1.0;
    // Уровень приглушения — на страницу: @sfx sirena_skoraya 0.72 оставляет музыку
    // почти на месте (тихий фон за стеной), выстрел по умолчанию валит её до 30 %.
    const duck = pg.sfxDuck ? pg.sfxDuck : SFX_DUCK;
    sfxDucked = true;
    duckTo(duck, SFX_DUCK_IN);
    sfx.play().catch(sfxRestore);
    sfx.onended = sfxRestore;
  }

  // ---------- голос (постранично, может быть НЕСКОЛЬКО сегментов) ----------
  // Обычно страница озвучена одним файлом. Но склеенная страница
  // «— Спасибо, — от улыбки…» имеет ДВА голоса: реплику читает персонаж,
  // авторскую вставку — закадр. Тогда pg.vo = [файл, файл], pg.vwho = [кто, кто].
  // Играем их подряд одним потоком.
  let voQ = [];
  // Отложенный старт голоса на длинном переходе: картинка гаснет, показывается жетон,
  // и только когда снова светло — начинается речь новой сцены. Без этого голос кабинета
  // читал ПОД тёмным экраном и паузы-тишины не было
  // (Иван 2026-10-21: «пауза между прологом и кабинетом не тормозит голос, почти нет тишины»).
  let voDelay = 0;        // мс: сколько ждать (ставит sceneTrans, съедает playVoice)
  // Задержка ПЕЧАТИ первой страницы после входа из меню (см. startCurtain).
  let tyDelay = 0;
  let voTimer = null;     // таймер отложенного старта
  let voWaitMs = 0;       // сколько ещё ждать — чтобы автолист не уехал вперёд
  // Версия озвучки в адресе (?v=N): иначе браузер и GitHub Pages отдают старый
  // mp3 из кеша даже после Ctrl+F5 — force-cache в предзагрузке перезагрузка не отменяет.
  function voUrl(u) { return D.voVer ? u + "?v=" + D.voVer : u; }
  function voList(pg, nd) {
    let l = [];
    if (pg && pg.vo) l = Array.isArray(pg.vo) ? pg.vo.slice() : [pg.vo];
    else if (nd && nd.vo) l = [nd.vo];
    return l.map(voUrl);
  }
  function stopVoice() {
    clearTimeout(voTimer); voTimer = null; voWaitMs = 0; voDelay = 0;
    voice.pause();
    voice.removeAttribute("src");
    curVo = "";
    voQ = [];
  }
  function playVoice(pg, nd) {
    const d = voDelay;                    // забрать ДО stopVoice: он обнуляет задержку
    stopVoice();
    voCur = ""; voRetry = 0;              // новая страница — свой счётчик повторов
    if (!voiceOn) return;
    voQ = voList(pg, nd);                 // страница → узел (совместимость)
    if (!voQ.length) return;
    curVo = voQ.join("|");
    if (d > 0) {
      voWaitMs = d;
      voTimer = setTimeout(() => {
        voTimer = null; voWaitMs = 0;
        playVoNext();
        if (autoOn && typingDone()) scheduleAuto();   // автолист ждал голоса
      }, d);
      return;
    }
    playVoNext();
  }
  // Сеть отдала страницу с голосом не с первого раза (локальный сервер, Pages,
  // сотовый интернет) — элемент молчал и листание шло дальше пустым. Один повтор
  // с сети, минуя blob и «мисс»-кэш предзагрузки: второй раз молчим, но очередь
  // сегментов не рвём (Иван 2026-12-17: «на 36 странице озвучка пропала»).
  let voCur = "";      // сетевой url текущего сегмента (без blob)
  let voRetry = 0;
  voice.addEventListener("error", () => {
    if (!voCur || !voiceOn) return;
    plMiss.delete(voCur);
    plAud.delete(voCur);
    if (voRetry >= 1) {                     // второй сбой — переходим к следующему
      voRetry = 0;
      if (voQ.length) { playVoNext(); return; }
      if (autoOn && !cinemaOpen) scheduleAuto();
      return;
    }
    voRetry++;
    voice.src = voCur + (voCur.indexOf("?") >= 0 ? "&" : "?") + "r=1";
    voice.volume = 1.0;
    voice.playbackRate = rate;
    voice.play().catch(() => {});
  });
  function playVoNext() {
    if (!voQ.length) return;
    const src = voQ.shift();
    voCur = src;
    voice.src = plAud.get(src) || src;    // предзагруженный blob — без сетевой паузы
    voice.volume = 1.0;
    voice.playbackRate = rate;            // новая дорожка сбрасывает скорость — ставим заново
    voice.play().catch(() => {});
  }

  // ---------- печать ----------
  // LETTERS: каждая буква — <span> со своей анимацией (проявляется из размытия и оседает).
  // Это не PNG-спрайты букв: вес нулевой, чётко на любом экране, работает с подстрочником.
  // Отключается адресом: ?letters=0
  const LETTERS = qp.get("letters") !== "0";

  // Задержка печати: вход из меню идёт через темноту, и первые буквы не должны
  // ползти под затемнением (Иван 2026-12-11: «глотается часть слова седьмого»).
  let tyHoldUntil = 0;

  function typeText(s, cb) {
    clearInterval(typing);
    ty = { full: s, i: 0, cb: cb };
    tyPaused = false;
    textEl.textContent = "";
    tyHoldUntil = tyDelay > 0 ? performance.now() + tyDelay : 0;
    tyDelay = 0;
    if (INSTANT) { textEl.textContent = s; ty.i = s.length; typing = null; ovlSync(); if (cb) cb(); return; }
    typing = setInterval(typeTick, typeMs());
  }
  function typeTick() {
    if (tyPaused || !ty) return;
    if (tyHoldUntil && performance.now() < tyHoldUntil) return;   // ждём свет
    const ch = ty.full[ty.i++];
    if (LETTERS && ch !== " ") {
      const sp = document.createElement("span");
      sp.className = "ch";
      sp.textContent = ch;
      textEl.appendChild(sp);
    } else {
      textEl.appendChild(document.createTextNode(ch));
    }
    ovlSync();                        // буквы надписи идут следом за подстрочником
    if (ty.i >= ty.full.length) { clearInterval(typing); typing = null; ovlSync(); if (ty.cb) ty.cb(); }
  }
  function typingDone() { return !ty || ty.i >= ty.full.length; }
  function skipTyping() {
    if (ty && ty.i < ty.full.length) {
      clearInterval(typing); typing = null; textEl.textContent = ty.full; ty.i = ty.full.length;
      ovlSync();
    }
  }

  // ---------- рендер ----------
  function showHud(on) {
    hud.style.opacity = on ? "" : 0; hud.classList.toggle("on", on);
    // книжка-оглавление нужна только в игре: на заставке есть большая кнопка
    const tt = $("t-toc");
    if (tt) tt.style.display = on ? "" : "none";
  }
  function hideScreens() {
    title.classList.remove("show"); endScr.classList.remove("show"); vlayer.hidden = true;
    forkReset();
  }

  // ---------- перебивка между сценами ----------
  // Смена узла (пролог → кабинет Старика → приёмная) больше не рывок: фон уходит под
  // акварельную «промокашку», под ней же меняются фон/каст/музыка, потом заливка тает.
  let inBreak = false, brkT = null, brkCb = null;
  function sceneBreak(cb) {
    if (!brk) { cb(); return; }
    brkCb = cb;
    clearTimeout(brkT);
    brk.classList.add("on");
    brkT = setTimeout(() => {
      const f = brkCb; brkCb = null;
      if (f) f();
      brkT = setTimeout(() => brk.classList.remove("on"), 120);
    }, PACE * 220);
  }
  // Долгий переход «в кабинет Старика» (узел trans:"fade"):
  // затемнение → жетон в темноте → осветление → и только потом речь.
  // Иван 2026-10-21: «переход с проходной на кабинет должен быть чуть подольше,
  // затемнением, а потом осветлением; может даже лого показать» → потом «слишком
  // короткая пауза, сделай общую длину 4 секунды».
  // Тайминги заданы так, чтобы СУММА (включая тишину после света) была ровно 4000 мс:
  // 750 + 80 + 580 + 920 + 420 + 1100 = 3850 видимая часть, + 150 тишины = 4000.
  const TR = { dark: 750, gap: 80, logoIn: 580, hold: 920, logoOut: 420, light: 1100 };
  const TR_DUCK = 0.32;              // музыка в темноте перехода — тише втрое
  const TR_VIS = TR.dark + TR.gap + TR.logoIn + TR.hold + TR.logoOut + TR.light;
  const TR_TOTAL = 4000;             // полная тишина от клика до первого слова
  const TR_SILENCE = TR_TOTAL - TR_VIS;   // тишина после того, как стало светло
  let transT = [], transActive = false;
  // погасить переход сейчас: снять затемнение/жетон, вернуть музыку
  function endTrans(quick) {
    transT.forEach(clearTimeout); transT = [];
    transActive = false;
    if (transEl) {
      transEl.classList.remove("on");
      transEl.classList.remove("curt");
      transEl.classList.remove("up");
    }
    if (transLogo) transLogo.classList.remove("on");
    stage.classList.remove("curt");
    if (duck !== 1) duckTo(1, quick ? 260 : 760);
  }
  function sceneTrans(cb) {
    if (!transEl) { cb(); return; }
    brkCb = cb;
    clearTimeout(brkT);
    transT.forEach(clearTimeout); transT = [];
    transActive = true;
    const at = (ms, fn) => transT.push(setTimeout(fn, ms));
    duckTo(TR_DUCK, 340);                              // музыка уходит вместе с кадром
    stopVoice();                                       // и голос тоже — вот она, тишина
    transEl.classList.add("on");                       // затемнение
    at(TR.dark, () => {
      // сцена меняется в темноте, но ГОЛОС молчит до конца перехода:
      // речь стартует через (остаток видимой части + хвост тишины) = TR_TOTAL - TR.dark
      voDelay = (TR_VIS - TR.dark) + TR_SILENCE;
      const f = brkCb; brkCb = null; if (f) f();
    });
    at(TR.dark + TR.gap, () => transLogo && transLogo.classList.add("on"));
    at(TR.dark + TR.gap + TR.logoIn + TR.hold,
       () => transLogo && transLogo.classList.remove("on"));
    at(TR.dark + TR.gap + TR.logoIn + TR.hold + TR.logoOut, () => endTrans(false));
  }
  // клик во время перебивки = сразу пройти её (иначе на стыке сцен теряются нажатия).
  // Работает и когда сцена уже сменилась в темноте — тогда сразу догоняем отложенный голос.
  function finishBreak() {
    if (!brkCb && !transActive) return;
    const f = brkCb; brkCb = null;
    clearTimeout(brkT);
    if (brk) brk.classList.remove("on");
    endTrans(true);
    inBreak = false;
    voDelay = 0;                         // голос не ждать: пользователь уже прошёл
    tyHoldUntil = 0;                     // и печать тоже
    if (f) { f(); return; }
    if (voWaitMs > 0) {                  // сцена уже стоит, ждём только голос
      clearTimeout(voTimer); voTimer = null; voWaitMs = 0;
      playVoNext();
      if (autoOn && typingDone()) scheduleAuto();
    }
  }

  // ---------- титр-слой кадра (pg.ovl) ----------
  // Надписи кадров пролога до 2026-11-01 вжигались в PNG и висели весь кадр. Теперь это
  // DOM-слой ПОВЕРХ кадра. Строка приходит НА СВОЕЙ ФРАЗЕ: у каждой строки в content.js
  // есть `at` — доля текста страницы, на которой эта фраза звучит (Иван 2026-11-04:
  // «я думал под озвучку… появляется вместе с фразой»). Часы берём у ОЗВУЧКИ
  // (voice.currentTime/duration), а если голоса нет — у длительности записи (pg.vod)
  // или у печати подстрочника. Буквы внутри строки идут очередью LINE_MS.
  // Координаты и кегли — в пространстве 2400x1350 (как было в _prolog_finals.py).
  // Элемент: {t,f,s,c,x,y,a,at} — текст; {b:[x0,y0,x1,y1],c,a,bl} — скрим/плашка.
  const LINE_MS = Math.max(12, Math.round(24 * PACE));   // одна буква строки

  function applyOvl(pg) {
    if (!ovlEl) return;
    ovlEl.textContent = "";
    OVL_SPANS = []; OVL_LINES = []; OVL_PLATES = []; OVL_VOD = 0;
    ovlRun = 0; ovlLast = performance.now();
    clearInterval(OVL_TICK); OVL_TICK = null;
    if (OVL_OFF) { ovlEl.classList.remove("on"); return; }   // ?ovl=0 — снимок кадра без слоя (проверки)
    const list = (pg && pg.ovl) || null;
    if (!list || !list.length) { ovlEl.classList.remove("on"); return; }
    OVL_VOD = (pg && pg.vod) || 0;             // длительность озвучки страницы, сек
    const E = 2400;
    const px = ovlEl.clientWidth || 2400;
    ovlEl.style.fontSize = px + "px";       // 1em = ширина кадра
    list.forEach(function (it) {
      if (it.b) {                            // мягкая плашка/скрим под текст
        const b = it.b, el = document.createElement("i");
        el.style.left = b[0] / E * 100 + "%";
        el.style.top = b[1] / 1350 * 100 + "%";
        el.style.width = (b[2] - b[0]) / E * 100 + "%";
        el.style.height = (b[3] - b[1]) / 1350 * 100 + "%";
        el.style.borderRadius = 20 / E + "em";
        el.style.background = "rgba(" + (it.c || [6, 8, 14]).join(",") + "," +
          ((it.a == null ? 150 : it.a) / 255).toFixed(3) + ")";
        if (it.bl) el.style.filter = "blur(" + (it.bl / E) + "em)";
        el.style.opacity = 0;                // плашка выезжает вместе с первой строкой, а не пустым прямоугольником
        ovlEl.appendChild(el);
        OVL_PLATES.push(el);
        return;
      }
      const el = document.createElement("b");
      const spans = [];
      // буквы кладём span'ами СРАЗУ (ширина строки и её центровка не пляшут при наборе),
      // видимыми они станут по очереди — см. ovlTick(). Пробелы — обычные текстовые узлы.
      Array.prototype.forEach.call(String(it.t), function (c) {
        if (c === " ") { el.appendChild(document.createTextNode(c)); return; }
        const sp = document.createElement("span");
        sp.textContent = c;
        el.appendChild(sp);
        OVL_SPANS.push(sp);
        spans.push(sp);
      });
      el.style.fontSize = (it.s || 48) / E + "em";
      el.style.fontFamily = (it.f === "l" ? "LatoBold" : "URWGothicDemi") + ",sans-serif";
      el.style.color = it.c || "#f6eede";
      // ВАЖНО: left/top — в ПРОЦЕНТАХ кадра, а не в em. У строки свой font-size (кегль),
      // и em в left/top считается от него, а не от ширины кадра: из-за этого все надписи
      // уезжали в левый верхний угол и обрезались (баг найден 2026-11-04).
      el.style.left = ((it.x == null ? 1200 : it.x) / E * 100) + "%";
      el.style.top = ((it.y == null ? 675 : it.y) / 1350 * 100) + "%";
      const a = it.a || "mm";
      el.style.transform = (a === "mm") ? "translate(-50%,-50%)"
                         : (a === "lt" ? "none" : "translateX(-50%)");
      ovlEl.appendChild(el);
      OVL_LINES.push({ spans: spans, at: (it.at == null ? 0 : it.at), i: 0, t0: -1 });
    });
    ovlEl.classList.add("on");
    if (INSTANT || !LETTERS || OVL_N !== null || OVL_P !== null) {
      ovlTestReveal();                        // снимки/проверки — без ожидания фраз
    } else {
      ovlTick();                              // первая строка ставится сразу (at=0)
      OVL_TICK = setInterval(ovlTick, 40);
    }
  }

  // ---------- эффекты кадра КОДОМ (pg.fx) ----------
  // Мигалки милиции по снегу и тёплый свет в конце коридора генерацией не рисуем —
  // это CSS-анимация поверх кадра (Иван 2026-12-05: «мигалки и свет — кодом»).
  // Ключ живёт на странице (pg.fx из строки «@fx ключ») и снимается на странице без него.
  function applyFx(pg) {
    if (!fxEl) return;
    const k = (pg && pg.fx) || "";
    if (fxEl.dataset.k === k) return;        // тот же эффект — не перезапускаем анимацию
    fxEl.dataset.k = k;
    fxEl.className = "";
    if (!k) return;
    void fxEl.offsetWidth;                   // reflow: анимация начинается с начала
    fxEl.className = "on fx-" + k;
  }

  // ---------- набор букв титр-слоя ----------
  // Одна буква — один span. Строка ждёт свою фразу (`at`), затем пишется очередью LINE_MS.
  // Часы слоя (ovlRun) стоят на паузе/при скрытом тексте — буквы тоже стоят.
  function ovlShow(sp) {
    if (!sp || sp.dataset.on) return;
    sp.dataset.on = "1";
    // ?instant=1 / ?letters=0 — без анимации: в headless-снимках CSS-анимация под
    // виртуальным временем замирает на кадре opacity:0 и кадр «без надписей».
    sp.classList.add(LETTERS && !INSTANT ? "in" : "plain");
  }
  function ovlClock() {                     // накопленное «игровое» время слоя, сек
    const now = performance.now();
    if (!paused && !tyPaused && started) ovlRun += (now - ovlLast) / 1000;
    ovlLast = now;
    return ovlRun;
  }
  function ovlProgress() {
    if (OVL_P !== null) return OVL_P;                     // тест-хук ?ovlp=0.4
    if (INSTANT) return 1;
    if (voiceOn && curVo && !voice.paused && isFinite(voice.duration) && voice.duration > 0.2) {
      return Math.min(1, voice.currentTime / voice.duration);   // часы озвучки — главные
    }
    if (OVL_VOD > 0.2 && !typing && !ty) return Math.min(1, ovlClock() / OVL_VOD);  // голоса нет и печати нет
    if (ty && ty.full && ty.full.length) return ty.i / ty.full.length;   // голос выключен — по печати
    return 1;
  }
  function ovlTestReveal() {                // режимы снимков: ?instant / ?letters=0 / ?ovln / ?ovlp
    OVL_LINES.forEach(function (L) {
      if (OVL_P !== null && L.at > OVL_P) return;
      if (OVL_N !== null) {
        const room = OVL_N - OVL_SPANS.filter(function (s) { return s.dataset.on; }).length;
        L.spans.slice(0, Math.max(0, room)).forEach(ovlShow);
        return;
      }
      L.spans.forEach(ovlShow);
    });
    if (OVL_LINES.length && OVL_LINES.some(function (L) { return L.spans[0] && L.spans[0].dataset.on; })) {
      ovlPlateOn();
    }
  }
  function ovlPlateOn() {                    // плашка = часть надписи: ждёт первую строку
    OVL_PLATES.forEach(function (el) { el.style.opacity = ""; });
  }
  function ovlTick() {
    if (!OVL_LINES.length) { clearInterval(OVL_TICK); OVL_TICK = null; return; }
    if (OVL_N !== null || OVL_P !== null || INSTANT) return;
    const t = ovlClock(), p = ovlProgress();
    let pending = false;
    OVL_LINES.forEach(function (L) {
      if (L.i >= L.spans.length) return;               // строка дописана
      if (p < L.at) { pending = true; return; }        // её фраза ещё не звучит
      if (L.t0 < 0) L.t0 = t;                          // фраза пошла — строка пишется
      ovlPlateOn();                                    // и плашка появляется вместе с ней
      const k = Math.floor((t - L.t0) * 1000 / LINE_MS);
      while (L.i < L.spans.length && L.i < k) ovlShow(L.spans[L.i++]);
      if (L.i < L.spans.length) pending = true;
    });
    if (!pending) { clearInterval(OVL_TICK); OVL_TICK = null; }
  }
  function ovlSync() { ovlTick(); }          // совместимость: тик печати тоже подталкивает слой

  function enterPos(i, skipBreak) {
    if (i < 0) i = 0;
    if (i > SCENES.length - 1) return enterEnd();
    const s0 = SCENES[i];
    if (!skipBreak && s0.n !== curNode && curNode >= 0 && !INSTANT && !inBreak) {
      clearTimeout(autoTimer);
      playToken++;                       // гасим отложенный автолист
      inBreak = true;
      const long = NODES[s0.n] && NODES[s0.n].trans === "fade";
      (long ? sceneTrans : sceneBreak)(() => { inBreak = false; enterPos(i, true); });
      return;
    }
    inBreak = false;
    playToken++;
    pos = i;
    if (forkShown) forkReset();      // на новой странице кнопок выбора быть не должно
    progMark(i);                     // помним, докуда дошли — для «Продолжить» и замков в оглавлении
    const s = SCENES[i], nd = NODES[s.n], pg = nd.pages[s.p];
    clearTimeout(autoTimer);
    showHud(true);
    hideScreens();
    chLabel.textContent = nd.label ? nd.label : D.episode;
    // номер страницы — БЕЗ общего числа (Иван 2026-12-11: «число страниц в главе
    // не надо, интригу убивает»): «66», а не «66 / 208».
    pageno.textContent = PAGENO_OFF ? "" : String(i + 1);
    pageno.style.display = PAGENO_OFF ? "none" : "";
    // сменили главу — догружаем кадры уже НОВОЙ главы, а не той, с которой начали
    if (curNode !== s.n) { curNode = s.n; plAllAt = 0; plWarmAll(); }
    // Тема музыки: страница может переопределить тему узла (pg.music) — нужно там,
    // где одна сцена делится на два настроения. Ищем последнюю @music НАЗАД от текущей
    // страницы: иначе возврат «назад» через точку смены возвращал бы чужую тему.
    const wantMusic = pageMusic(s) || musicKey;
    if (wantMusic !== musicKey) setMusic(wantMusic);
    // страницу можно перекрыть своим кадром (CG): pg.bg важнее фона сцены
    const wantBg = pg.bg || nd.bg;
    if (wantBg !== curBg) setBg(wantBg);
    setAnim(pg.anim);                // живой кадр (луп) — только если он есть у страницы
    applyProp(pg.cg ? null : nd.prop);   // CG = кадр целиком, предмет сцены не нужен
    renderCast(pg.cast);
    applyCam(pg);
    applyOvl(pg);                    // надписи кадра — по страницам (было вожжено в PNG)
    applyFx(pg);                     // эффекты кодом: мигалки милиции, свет в конце
    plWarm(i);                       // заранее тянем следующие страницы
    if (pg.name) { nameEl.style.visibility = "visible"; nameEl.textContent = pg.name; }
    else nameEl.style.visibility = "hidden";
    playVoice(pg, nd);
    playSfx(pg);
    const lastOfNode = (s.p === nd.pages.length - 1);
    typeText(pg.tx, function () {
      scheduleAuto();
      if (lastOfNode && nd.fork) forkSchedule(nd);   // текст дописан — пауза, потом выбор
    });
    prevBtn.disabled = (pos === 0);
  }

  // ---------- авто-режим ----------
  function scheduleAuto() {
    clearTimeout(autoTimer);
    if (!autoOn || paused || cinemaOpen || !started) return;
    // голос новой сцены ещё ждёт конца перехода — не считаем время, стартуем после него
    if (voWaitMs > 0) return;
    const s = SCENES[pos]; if (!s) return;
    const nd = NODES[s.n], pg = nd.pages[s.p];
    const t = playToken;
    let delay = AUTO_BASE + Math.min(3400, pg.tx.length * AUTO_PER_CHAR);
    if (voiceOn && curVo && !voice.paused && isFinite(voice.duration)) {
      const remain = Math.max(0, (voice.duration - voice.currentTime)) * 1000;
      delay = Math.max(delay, remain + AUTO_GAP);
    }
    autoTimer = setTimeout(() => {
      if (t !== playToken || !autoOn) return;
      // страница ещё говорит (второй сегмент в очереди или голос не дочитал) — не листаем
      const speaking = voQ.length || (voiceOn && curVo && !voice.paused
        && isFinite(voice.duration) && voice.currentTime < voice.duration - 0.08);
      if (speaking) { scheduleAuto(); return; }
      next();
    }, Math.round(delay / rate));
  }

  // ---------- развилка: выбор в конце узла (история 2, вариант 1A Ивана) ----------
  // На последней странице узла с nd.fork появляются кнопки («Остаться» / «Уйти»).
  // Что за ними — видно только после нажатия; в оглавлении финалов нет.
  const forkEl = $("fork"), forkList = $("forklist");
  // Пауза перед выбором (Иван 2026-12-05: «выбор появляется не сразу»): после последней
  // страницы «Света в конце» проходит почти две секунды тишины, и только потом кнопки.
  const FORK_DELAY = INSTANT ? 0 : 1800;
  let forkShown = false, forkTimer = 0;
  function forkReset() {
    if (!forkEl) return;
    clearTimeout(forkTimer); forkTimer = 0;
    forkShown = false;
    forkEl.classList.remove("show");
    forkEl.setAttribute("aria-hidden", "true");
  }
  function forkSchedule(nd) {                 // тишина, потом кнопки
    if (!forkEl || !nd || !nd.fork || forkShown) return;
    clearTimeout(forkTimer);
    forkTimer = setTimeout(function () { forkOpen(nd); }, FORK_DELAY);
  }
  function forkOpen(nd) {
    if (!forkEl || !nd || !nd.fork || forkShown) return;
    forkShown = true;
    forkList.innerHTML = "";
    nd.fork.forEach((o) => {
      const b = document.createElement("button");
      b.type = "button";
      b.className = "fork-b";
      b.textContent = o.t;
      b.onclick = (e) => { e.stopPropagation(); forkPick(o.node); };
      forkList.appendChild(b);
    });
    forkEl.classList.add("show");
    forkEl.setAttribute("aria-hidden", "false");
  }
  function forkPick(id) {
    const i = nodeStart(id);
    forkReset();
    if (i >= 0) tocJump(i);
  }

  // ---------- навигация ----------
  function next() {
    clearTimeout(autoTimer);
    if (!started) return;                 // титул/меню: листать нечего
    if (inBreak) { finishBreak(); return; }
    if (!vlayer.hidden) { vskip.click(); return; }   // идёт интро-значок → пропустить
    if (paused) { paused = false; tyPaused = false; syncToggles(); }
    if (!typingDone()) {                      // сперва дописать страницу
      const s = SCENES[pos]; const pg = NODES[s.n].pages[s.p];
      skipTyping(); textEl.textContent = pg.tx;
      if (autoOn) scheduleAuto();
      return;
    }
    const s0 = SCENES[pos], nd0 = NODES[s0.n];
    const lastOfNode = nd0 && s0.p === nd0.pages.length - 1;
    if (lastOfNode && nd0.fork) { forkOpen(nd0); return; }      // ждём выбора
    if (lastOfNode && FORK_END.has(nd0.id)) return enterEnd();  // финал кончился
    enterPos(pos + 1);
  }
  function prev() {
    clearTimeout(autoTimer);
    if (!started) return;
    if (inBreak) { finishBreak(); return; }
    if (cinemaOpen) return;
    if (!vlayer.hidden) return;
    if (forkShown) forkReset();                // выбор закрывается, листаем назад
    if (paused) { paused = false; tyPaused = false; syncToggles(); }
    if (pos > 0) enterPos(pos - 1);
  }

  function enterEnd() {
    clearTimeout(autoTimer);
    playToken++;
    stopSfx();              // звук сцены не тянем на финальный экран
    const kick = $("e-kicker");
    if (kick && D.endKicker) kick.textContent = D.endKicker;
    const nx = $("e-next");
    if (nx) { nx.textContent = D.nextLine || ""; nx.hidden = !D.nextLine; }
    curNode = -1;
    clearCast();
    applyProp(null);        // предмет сцены не должен висеть над финальным экраном
    clearCam();
    paused = false; tyPaused = false;
    showHud(false);
    vlayer.hidden = true;
    title.classList.remove("show");
    prevBtn.disabled = true;
    voice.pause();
    wakeOff();                       // серия закончилась — экран может гаснуть
    // титры в конце показываются САМИ (Иван 2026-10-24); после них — экран конца
    // серии. Отключить для снимка экрана «Конец»: ?credits=0
    endScr.classList.add("show");
    if (qp.get("credits") !== "0" && !crOpen()) openCredits();  // openCredits убирает экран конца
  }
  // Возврат в меню = сброс к «первому запуску». Без сброса started/starting
  // кнопка «Начать» после прохождения молчала (start() упирался в started=true),
  // работал только «Тизер».
  function goMenu() {
    clearTimeout(autoTimer);
    closeCredits();
    dedShown = false; clearTimeout(dedT); dedT = null;
    if (dedEl) { dedEl.classList.remove("show"); dedEl.setAttribute("aria-hidden", "true"); }
    wakeOff();
    clearTimeout(brkT); brkCb = null; inBreak = false;
    transT.forEach(clearTimeout); transT = [];
    if (brk) brk.classList.remove("on");
    if (transEl) transEl.classList.remove("on");
    if (transLogo) transLogo.classList.remove("on");
    duck = 1;                       // в меню музыка не должна остаться приглушённой
    playToken++;
    curNode = -1;
    clearCast();
    applyProp(null);
    clearCam();
    paused = false; tyPaused = false;
    pos = 0;
    started = false; starting = false; pendingGo = null;
    updateStartBtn();                // «Продолжить», если прогресс есть (или «Начать» после сброса)
    plStat();                        // вернуть полосу загрузки в актуальное состояние
    try { znak.onended = null; znak.pause(); } catch (err) {}
    showHud(false); hideScreens();
    setBg("");
    music.pause(); stopVoice();
    music.loop = false;              // закольцованная тема титров не должна тянуться в меню
    musicKey = null;                 // иначе setMusic() на рестарте решит «уже играет»
    title.classList.add("show");
    autoOn = AUTO_DEFAULT; syncToggles();
  }

  // ---------- титул / значок ----------
  function enterTitle() {
    showHud(false); hideScreens(); music.pause(); voice.pause();
    title.classList.add("show");
  }
  function enterZnak(nd) {
    showHud(false); hideScreens();
    setMusic("prolog");
    vlayer.hidden = false;
    znak.src = plVid.get(assetUrl(nd.video)) || assetUrl(nd.video);   // предзагруженный blob — без чёрного кадра
    znak.currentTime = 0;
    znak.play().catch(() => {});
    const done = () => { vlayer.hidden = true; try { znak.pause(); } catch (e) {} znak.onended = null; enterDed(); };
    znak.onended = done;
    vskip.onclick = (e) => { e.stopPropagation(); done(); };
  }

  // ---------- посвящение (сразу после лого-значка, до пролога) ----------
  // Текст — дословно из рассказа (story.txt, строки 1 и 3), берётся из content.js.
  const DED = NODES.find((n) => n.t === "ded");
  const DED_MS = 7000;                     // сколько висеть, если не кликнули
  let dedShown = false, dedT = null;
  function dedOpen() { return dedShown; }
  function enterDed() {
    clearTimeout(autoTimer);
    if (!DED) return enterPos(0);
    showHud(false); hideScreens();
    $("ded-l1").textContent = DED.l1 || "";
    $("ded-l2").textContent = DED.l2 || "";
    dedShown = true;
    dedEl.classList.add("show");
    dedEl.setAttribute("aria-hidden", "false");
    clearTimeout(dedT); dedT = null;
    if (autoOn) dedT = setTimeout(leaveDed, DED_MS);   // в ручном режиме ждёт клика
  }
  function leaveDed() {
    if (!dedShown) return;
    dedShown = false; clearTimeout(dedT); dedT = null;
    dedEl.classList.remove("show");
    dedEl.setAttribute("aria-hidden", "true");
    if (started) enterPos(0);
  }

  let starting = false, pendingGo = null;
  // ---------- вход из меню: сначала в темноту, потом в свет ----------
  // Иван 2026-12-11 (страница 1 «Седьмого ноября»): «слишком быстро грузится,
  // глотается часть слова седьмого… паузу секунды 2 с фейд-ином… а может даже
  // сначала в темноту из меню, а из неё в свет».
  // Темнота идёт ПОВЕРХ заставки (меню уходит в темноту), сцена ставится в темноте,
  // потом медленно приходит свет — и только тогда начинаются текст и голос.
  // Сумма от клика до первого слова: 520 + 350 + 880 = 1.75 с, голос — 2.00 с
  // (Иван 2026-12-11: «паузу секунды 2 с фейд-ином»). Печать стартует только когда
  // свет уже почти пришёл, а голос — на четверть секунды позже текста: тогда первые
  // буквы «Седьмого» видны ДО речи (жалоба «глотается часть слова»).
  const CT = { dark: 520, hold: 350, light: 1000, type: 880, vo: 1130 };
  function startCurtain(enter) {
    if (INSTANT || SHOT || !transEl) { enter(); return; }
    transT.forEach(clearTimeout); transT = [];
    transActive = true;                    // тап по экрану пропустит переход (finishBreak)
    const at = (ms, fn) => transT.push(setTimeout(fn, ms));
    stopVoice();
    hideScreens();                         // меню уходит в темноту (свой фейд .5 с)
    stage.classList.add("curt");           // тулбар тоже гаснет
    transEl.classList.add("curt");
    transEl.classList.add("on");            // заставка уходит в темноту
    // Тап по экрану во время входа = сразу в свет (finishBreak): сцену всё равно
    // надо поставить, иначе игра осталась бы без кадра.
    let entered = false;
    const put = () => {
      if (entered) return;
      entered = true;
      brkCb = null;
      enter();
    };
    brkCb = put;
    at(CT.dark, () => {
      tyDelay = CT.hold + CT.type;          // текст ждёт свет
      voDelay = CT.hold + CT.vo;            // и голос тоже
      put();
    });
    at(CT.dark + CT.hold, () => {
      stage.classList.remove("curt");       // кнопки возвращаются вместе со светом
      transEl.classList.add("up");          // свет приходит медленно
      transEl.classList.remove("on");
    });
    at(CT.dark + CT.hold + CT.light + 80, () => {
      transEl.classList.remove("up");
      transEl.classList.remove("curt");
      transActive = false;
      transT = [];
    });
  }

  function start() {
    if (started) return;
    if (starting) {                       // повторный клик — не ждать загрузку
      const g = pendingGo; pendingGo = null; starting = false;
      if (g) g();
      return;
    }
    starting = true;
    const btn = $("start");
    const go = () => {
      if (started) return;
      started = true; starting = false; pendingGo = null;
      btn.textContent = "Начать";
      tryFullscreen();                 // клик = жест: можно сразу во весь экран
      wakeOn();                        // и экран больше не гаснет
      if (music.src && musicOn) music.play().catch(() => {});
      const resume = progMax > 0 && !progDone();
      const zn = NODES.findIndex((n) => n && n.t === "znak");
      const enter = () => {
        if (resume) { enterPos(progMax, true); return; }   // «Продолжить» — туда, где остановились
        if (zn >= 0) enterZnak(NODES[zn]); else enterPos(0);   // без видео-значка сразу первая страница
      };
      // видео-значок сам служит входом — темноту поверх него не кладём
      if (zn >= 0 && !resume) { hideScreens(); enter(); } else startCurtain(enter);
    };
    if (PRELOAD_OFF) return go();
    // ждём только КРИТИЧНОЕ (значок + S1 + его голос), не весь эп1
    const crit = [];
    NODES.forEach((nd) => { if (nd.t === "znak") crit.push(assetUrl(nd.video)); });
    const first = SCENES[(progMax > 0 && !progDone()) ? progMax : 0];
    if (first) {
      const nd = NODES[first.n];
      crit.push(assetUrl(nd.bg));
      // голос первой страницы: в сборнике страница может быть склеена из НЕСКОЛЬКИХ
      // сегментов (pg.vo = [файл, файл]) — берём их все через voList().
      // Раньше сюда клали сам массив: plWhen не узнавал такой url и держал
      // «Загрузка…» все 12 секунд — старт залипал (нашлось 2026-12-10).
      voList(nd.pages[first.p], nd).forEach((u) => crit.push(u));
    }
    pendingGo = go;
    btn.textContent = "Загрузка…";
    btn.title = "Клик — начать, не дожидаясь загрузки";
    plWhen(crit.filter(Boolean), 12000).then(() => { if (pendingGo) pendingGo(); });
  }

  // ---------- кинозал ----------
  // Плашка 18+ перед тизером (ФЗ-436): заявляем 18+ — значит и сам ролик идёт
  // со знаком и описанием, а не только экран входа. Живёт в кинозале, поверх
  // кадра; «Смотреть» играет, «Уйти» закрывает зал. Текст берётся из age.js
  // (window.AGE_NOTE — своё описание на каждую историю).
  let cageEl = null;
  function cinemaAge(start, exit) {
    if (!cageEl) {
      cageEl = document.createElement("div");
      cageEl.id = "cage";
      cageEl.innerHTML =
        '<div class="cage-box">' +
          '<div class="cage-badge">18+</div>' +
          '<p class="cage-note"></p>' +
          '<p class="cage-note2">Не предназначено для лиц, не достигших 18 лет.</p>' +
          '<div class="cage-btns">' +
            '<button class="cage-go">Смотреть ▸</button>' +
            '<button class="cage-no">Уйти</button>' +
          '</div>' +
        '</div>';
      cinema.appendChild(cageEl);
      cageEl.addEventListener("click", (e) => e.stopPropagation());
    }
    cageEl.querySelector(".cage-note").textContent = window.AGE_NOTE ||
      "Сцены курения табака и употребления алкоголя, упоминания интимных отношений.";
    cageEl.querySelector(".cage-go").onclick = (e) => {
      e.stopPropagation(); cinema.classList.remove("cage-on");
      document.body.classList.remove("cage-on");
      cageEl.classList.remove("on"); start();
    };
    cageEl.querySelector(".cage-no").onclick = (e) => {
      e.stopPropagation(); cinema.classList.remove("cage-on");
      document.body.classList.remove("cage-on");
      cageEl.classList.remove("on"); exit();
    };
    cinema.classList.add("cage-on");
    document.body.classList.add("cage-on");   // тумблеры прячутся, пока идёт маркировка
    requestAnimationFrame(() => cageEl.classList.add("on"));
  }

  function playCinema(src) {
    clearTimeout(autoTimer);
    cinemaOpen = true;
    avm.src = plVid.get(src) || src; cinema.hidden = false;
    requestAnimationFrame(() => cinema.classList.add("on"));
    music.pause();
    const done = () => {
      cinemaOpen = false; cinema.classList.remove("on");
      cinema.classList.remove("cage-on");
      document.body.classList.remove("cage-on");
      if (cageEl) cageEl.classList.remove("on");
      avm.pause(); avm.removeAttribute("src"); avm.load();
      setTimeout(() => { cinema.hidden = true; }, 400);
      if (started && musicOn && !endScr.classList.contains("show")) music.play().catch(() => {});
      if (autoOn && !endScr.classList.contains("show")) scheduleAuto();
    };
    avm.onended = done;
    skip.onclick = (e) => { e.stopPropagation(); done(); };
    cinema.onclick = done;
    // сначала знак 18+, потом ролик: тизер идёт отдельной витриной
    cinemaAge(() => { avm.play().catch(() => {}); }, done);
  }

  // ---------- тумблеры ----------
  function syncToggles() {
    $("t-text").classList.toggle("off", !textOn);
    $("t-voice").classList.toggle("off", !voiceOn);
    $("t-music").classList.toggle("off", !musicOn);
    const au = $("t-auto");
    au.classList.toggle("on", autoOn && !paused);
    au.classList.toggle("pause", autoOn && paused);
    au.classList.toggle("off", !autoOn);
    $("t-pause").hidden = !autoOn;
    $("t-pause").textContent = paused ? "▶" : "⏸";
    $("t-pause").classList.toggle("on", paused);
    const tr = $("t-rate");
    if (tr) { tr.textContent = rateLabel(rate); tr.classList.toggle("on", rate > 1); }
    document.getElementById("stage").classList.toggle("notext", !textOn);
    document.getElementById("stage").classList.toggle("paused", paused);
  }
  $("t-text").onclick = (e) => { e.stopPropagation(); textOn = !textOn; syncToggles(); };
  $("t-voice").onclick = (e) => {
    e.stopPropagation(); voiceOn = !voiceOn; syncToggles();
    if (!voiceOn) { voice.pause(); stopSfx(); }
    else { const s = SCENES[pos]; if (s) { const nd = NODES[s.n]; playVoice(nd.pages[s.p], nd); playSfx(nd.pages[s.p]); } }
    if (autoOn) scheduleAuto();
  };
  $("t-music").onclick = (e) => {
    e.stopPropagation(); musicOn = !musicOn; syncToggles();
    if (!musicOn) { clearInterval(fadeT); music.volume = 1; music.pause(); }
    else if (started) music.play().catch(() => {});
  };
  $("t-auto").onclick = (e) => {
    e.stopPropagation();
    autoOn = !autoOn;
    if (!autoOn) { paused = false; tyPaused = false; clearTimeout(autoTimer); }
    syncToggles();
    // В МЕНЮ таймер не запускаем: иначе «Авто» на титуле сразу перелистывал
    // новеллу и проглатывал видео с жетоном (баг, найден Иваном 2026-10-21).
    if (autoOn && started && !paused && typingDone()) scheduleAuto();
  };
  $("t-pause").onclick = (e) => { e.stopPropagation(); togglePause(); };
  // скорость: 1× → 1.5× → 2× → 1×. Печать и авто-таймер меняются на ходу.
  function applyRate() {
    try { voice.defaultPlaybackRate = rate; voice.playbackRate = rate; } catch (e) {}
    try { localStorage.setItem(RATE_KEY, String(rate)); } catch (e) {}
    const tr = $("t-rate");
    if (tr) { tr.textContent = rateLabel(rate); tr.classList.toggle("on", rate > 1); }
  }
  const tRateBtn = $("t-rate");
  if (tRateBtn) tRateBtn.onclick = (e) => {
    e.stopPropagation();
    rate = RATES[(RATES.indexOf(rate) + 1) % RATES.length] || 1;
    applyRate();
    if (autoOn && typingDone()) scheduleAuto();
    toast("Скорость: " + rateLabel(rate));
  };

  // ---------- сворачиваемый тулбар (любая ориентация) ----------
  // В портрете ряд из шести кнопок наезжал на кадр, поэтому он живёт за ☰.
  // С 2026-12-10 ☰ есть и в альбомной (просьба Ивана: «в горизонтальном сделать
  // сворачивание меню») — по умолчанию там ряд открыт, в портрете свёрнут.
  // Выбор читателя помним в localStorage.
  const tools = $("tools"), tMenu = $("t-menu");
  const MENU_KEY = "stories.menu.v1";
  function isPortrait() { return matchMedia("(max-aspect-ratio:1/1)").matches; }
  function setToolsOpen(on, save) {
    tools.classList.toggle("open", !!on);
    tMenu.textContent = on ? "✕" : "☰";
    tMenu.setAttribute("aria-expanded", on ? "true" : "false");
    tMenu.title = on ? "Скрыть кнопки" : "Кнопки: авто, скорость, текст, голос, музыка, экран";
    if (save) { try { localStorage.setItem(MENU_KEY, on ? "1" : "0"); } catch (e) {} }
  }
  tMenu.onclick = (e) => { e.stopPropagation(); setToolsOpen(!tools.classList.contains("open"), true); };
  // Ряд НЕ сворачивается сам после нажатия (вариант B, Иван 2026-11-09): висит
  // открытым, пока не нажмёшь ✕ — так удобнее щёлкать два тумблера подряд.
  let menuPref = null;
  try { menuPref = localStorage.getItem(MENU_KEY); } catch (e) {}
  setToolsOpen(menuPref === null ? !isPortrait() : menuPref === "1", false);

  // пауза: замораживает таймер + голос + печать (резюм с того же места)
  function togglePause() {
    if (!autoOn) return;
    if (!paused) {
      paused = true;
      clearTimeout(autoTimer);
      tyPaused = true;
      if (!voice.paused) voice.pause();
    } else {
      paused = false;
      tyPaused = false;
      if (voiceOn && curVo && voice.currentTime > 0 && voice.currentTime < voice.duration) {
        voice.play().catch(() => {});
      }
      scheduleAuto();
    }
    stage.classList.toggle("paused", paused);   // замораживает анимацию букв
    syncToggles();
  }

  // ---------- титры: кинематографический ролл ----------
  // Появляются в конце серии САМИ (Иван 2026-10-24), вручную — кнопкой «Титры»
  // на экране конца серии. Крутятся снизу вверх; скорость считается от высоты
  // ролла, чтобы длинные титры не пролетали мимо глаз за пяток секунд.
  const CR_SPEED = 44;                            // px/сек (было 52 — титры стали тише, «грустнее»)
  const CR_POS = parseFloat(qp.get("crpos"));     // ?crpos=0.45 — замер кадра для скриншота
  let crT = null;
  function crOpen() { return creditsEl.classList.contains("show"); }
  function crEl(tag, cls, txt) {
    const n = document.createElement(tag);
    if (cls) n.className = cls;
    if (txt != null) n.textContent = txt;
    return n;
  }
  function renderCredits() {
    if (!crList || crList.dataset.done === "1") return;
    const hero = crEl("div", "cr-hero");
    const emb = crEl("img", "cr-emb");            // жетон-значок над названием
    emb.src = "img/trans_logo.png?v=" + (D.emblemVer || D.voVer || 1);
    emb.alt = "";
    hero.appendChild(emb);
    hero.appendChild(crEl("p", "cr-title", D.title || "ЗАРЯНКА"));
    if (D.episode) hero.appendChild(crEl("p", "cr-ep", D.episode));
    if (D.byline) hero.appendChild(crEl("p", "cr-by", D.byline));
    crList.appendChild(hero);
    (D.credits || []).forEach(function (g) {
      const blk = crEl("div", "crgrp");
      if (g.h) blk.appendChild(crEl("p", "crh", g.h));
      (g.rows || []).forEach(function (r) {
        const p = crEl("div", "crrow");
        const cut = r.indexOf("|");
        if (cut > 0) {                       // «роль|исполнитель» → роль над именем
          p.appendChild(crEl("span", "crrole", r.slice(0, cut).trim()));
          p.appendChild(crEl("span", "crname", r.slice(cut + 1).trim()));
        } else {
          p.appendChild(crEl("span", "crname", r));
        }
        blk.appendChild(p);
      });
      (g.notes || []).forEach(function (n) { blk.appendChild(crEl("p", "crnote", n)); });
      crList.appendChild(blk);
    });
    const fin = crEl("div", "crfin");
    if (D.qr) {                                  // QR на репозиторий — только если файл есть
      const qb = crEl("div", "crqr");
      const qimg = crEl("img");
      qimg.src = D.qr;
      qimg.alt = "QR: " + (D.qrUrl || "");
      qb.appendChild(qimg);
      qb.appendChild(crEl("p", "crqr-note", D.qrNote || ""));
      crList.appendChild(qb);
    }
    fin.appendChild(crEl("p", "crfin-ttl", D.title || "ЗАРЯНКА"));
    // Строка «Ждите следующих серий» — из данных (D.nextLine); пусто = не выводим
    // (Иван 2026-12-31: «фразу ждите следующих серий убери, серий больше не будет»).
    if (D.nextLine) fin.appendChild(crEl("p", "crfin-line", D.nextLine));
    crList.appendChild(fin);
    crList.dataset.done = "1";
  }
  function runRoll() {
    if (!crList || !crView) return;
    clearTimeout(crT); crT = null;
    crList.classList.remove("run");
    crList.style.animationDelay = "";
    crList.style.animationPlayState = "";
    const h = crList.offsetHeight || crList.scrollHeight || 0;
    const vh = crView.clientHeight || window.innerHeight || 0;
    const dur = Math.min(90, Math.max(10, (vh + h) / CR_SPEED));
    crList.style.setProperty("--cr-dur", dur.toFixed(2) + "s");
    void crList.offsetWidth;                 // рестарт анимации с начала
    crList.classList.add("run");
    if (isFinite(CR_POS)) {                  // режим скриншота: замер на доле пути
      crList.style.animationDelay = (-CR_POS * dur).toFixed(2) + "s";
      crList.style.animationPlayState = "paused";
      return;
    }
    crT = setTimeout(finishCredits, dur * 1000 + 350);   // страховка, если animationend не придёт
  }
  function stopRoll() {
    clearTimeout(crT); crT = null;
    if (!crList) return;
    crList.classList.remove("run");
    crList.style.animationDelay = "";
    crList.style.animationPlayState = "";
  }
  // ---------- музыка титров ----------
  // Ролл идёт со СВОЕЙ темой — музыка тизера (ключ D.crMusic в D.music), а не с
  // темой последней страницы (Иван 2026-12-13: «звучащую музыку добавим в титры»).
  // Нет D.crMusic (история 1) — титры идут как раньше, под тему сцены.
  // Стык последняя страница -> титры делается ДЛИННЫМ фейдом: картинка уходит в
  // чёрное, музыка гаснет вместе с ней (1.6 с), тема тизера входит из тишины
  // (1.8 с). Короткий фейд 0.38/0.7 с читался как обрыв (Иван 2026-12-13).
  const CR_FADE_OUT = 1600;
  const CR_FADE_IN = 1800;
  let crMusicOn = false;
  function crMusicStart() {
    if (!D.crMusic || !started || !musicOn || crMusicOn) return;
    if (!D.music || !D.music[D.crMusic]) return;
    crMusicOn = true;
    duckTo(1, 200);                 // титры — без приглушения от сцены
    setMusic(D.crMusic, CR_FADE_OUT, CR_FADE_IN);
    if (music.paused) music.play().catch(() => {});
  }
  function crMusicEnd() {
    // Обратно на тему сцены НЕ возвращаемся: тема тизера закольцована и живёт
    // на экране конца серии (Иван 2026-12-13: «надо бы закольцевать музыку»).
    if (!crMusicOn) return;
    crMusicOn = false;
    if (D.crMusic && musicKey === D.crMusic) music.loop = true;
  }
  // ---------- новогоднее убранство титров: гирлянда и салют ----------
  // Иван 2026-12-31: «гирлянда лампочек хватить. Может еще салют». Оба слоя живут
  // только пока открыты титры (openCredits/closeCredits). Салют — 2D canvas,
  // гирлянда — 27 лампочек на SVG-нити; оба уважают prefers-reduced-motion.
  const LAMP_COLS = [["#ffd27a", "#a8640f"], ["#ff7a66", "#8d1f17"],
                     ["#8ff0a0", "#1f7a3c"], ["#8fd2ff", "#1a5a94"],
                     ["#ffe9a8", "#9c7318"]];
  function crMotionOk() {
    return !(window.matchMedia &&
             window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  }
  function crGarland() {
    const host = $("crgarland");
    if (!host) return;
    host.innerHTML = "";
    const bays = 3, per = 9;                   // три фестона по 9 лампочек
    const VBH = 86;                            // высота вьюбокса = px высоты слоя
    const NS = "http://www.w3.org/2000/svg";
    const svg = document.createElementNS(NS, "svg");
    svg.setAttribute("viewBox", "0 0 100 " + VBH);
    svg.setAttribute("preserveAspectRatio", "none");
    let d = "M 0 4";
    for (let b = 0; b < bays; b++) {
      const x0 = b * 100 / bays, x1 = (b + 1) * 100 / bays, dx = x1 - x0;
      d += " C " + (x0 + dx * 0.24).toFixed(2) + " 70, " +
           (x1 - dx * 0.24).toFixed(2) + " 70, " + x1.toFixed(2) + " 4";
    }
    const path = document.createElementNS(NS, "path");
    path.setAttribute("d", d);
    path.setAttribute("fill", "none");
    path.setAttribute("stroke", "rgba(150,165,190,.40)");
    path.setAttribute("stroke-width", "1.2");
    path.setAttribute("vector-effect", "non-scaling-stroke");
    svg.appendChild(path);
    host.appendChild(svg);
    const hh = host.clientHeight || VBH, sx = 1, sy = hh / VBH;
    let n = 0;
    for (let b = 0; b < bays; b++) {
      const x0 = b * 100 / bays, dx = 100 / bays;
      for (let k = 1; k <= per; k++) {
        const t = k / (per + 1), u = 1 - t;
        // кубическая Безье с теми же контрольными точками, что у нити
        const yv = u * u * u * 4 + 3 * u * u * t * 70 + 3 * u * t * t * 70 + t * t * t * 4;
        const lp = crEl("span", "lp");
        const col = LAMP_COLS[n % LAMP_COLS.length];
        lp.style.left = (x0 + t * dx).toFixed(2) + "%";
        lp.style.top = (yv * sy * sx).toFixed(1) + "px";
        lp.style.setProperty("--c", col[0]);
        lp.style.setProperty("--c2", col[1]);
        lp.style.animationDelay = (n * 0.13).toFixed(2) + "s";
        host.appendChild(lp);
        n += 1;
      }
    }
  }
  const SAL = { on: false, raf: 0, parts: [], flash: [], next: 0, last: 0,
                cv: null, ctx: null, w: 0, h: 0, dpr: 1, tick: 0 };
  function salSize() {
    const cv = SAL.cv;
    if (!cv || !SAL.ctx) return;
    const dpr = Math.min(2, window.devicePixelRatio || 1);
    const w = creditsEl.clientWidth || window.innerWidth;
    const h = creditsEl.clientHeight || window.innerHeight;
    if (SAL.w === w && SAL.h === h && SAL.dpr === dpr) return;
    SAL.w = w; SAL.h = h; SAL.dpr = dpr;
    cv.width = Math.round(w * dpr); cv.height = Math.round(h * dpr);
    SAL.ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  function salBurst() {
    const w = SAL.w, h = SAL.h;
    const cx = w * (0.12 + Math.random() * 0.76);
    const cy = h * (0.10 + Math.random() * 0.34);
    const hues = [45, 0, 130, 200, 320, 60];
    const hue = hues[Math.floor(Math.random() * hues.length)];
    const n = 46 + Math.floor(Math.random() * 28);
    const sp = h * (0.15 + Math.random() * 0.15);
    SAL.flash.push({ x: cx, y: cy, life: 0, max: 0.32, hue: hue, r: h * 0.075 });
    for (let i = 0; i < n; i++) {
      const a = (i / n) * Math.PI * 2 + Math.random() * 0.14;
      const r = sp * (0.55 + Math.random() * 0.55);
      SAL.parts.push({ x: cx, y: cy, px: cx, py: cy,
        vx: Math.cos(a) * r, vy: Math.sin(a) * r,
        life: 0, max: 0.95 + Math.random() * 0.85,
        hue: hue + (Math.random() * 28 - 14) });
    }
  }
  function salFrame(ts) {
    if (!SAL.on) return;
    const dt = Math.min(0.05, Math.max(0, (ts - (SAL.last || ts)) / 1000));
    SAL.last = ts;
    if ((SAL.tick += 1) % 30 === 0) salSize();
    const ctx = SAL.ctx, w = SAL.w, h = SAL.h;
    ctx.clearRect(0, 0, w, h);
    if (ts > SAL.next) { salBurst(); SAL.next = ts + 700 + Math.random() * 900; }
    ctx.globalCompositeOperation = "lighter";
    ctx.lineCap = "round";
    for (let i = SAL.flash.length - 1; i >= 0; i--) {
      const f = SAL.flash[i];
      f.life += dt;
      if (f.life > f.max) { SAL.flash.splice(i, 1); continue; }
      const fk = 1 - f.life / f.max;
      const rad = f.r * (0.5 + 0.9 * (1 - fk));
      const gr = ctx.createRadialGradient(f.x, f.y, 0, f.x, f.y, rad);
      gr.addColorStop(0, "hsla(" + f.hue.toFixed(0) + ",100%,86%," +
        (0.55 * fk * fk).toFixed(3) + ")");
      gr.addColorStop(1, "hsla(" + f.hue.toFixed(0) + ",100%,60%,0)");
      ctx.fillStyle = gr;
      ctx.beginPath(); ctx.arc(f.x, f.y, rad, 0, Math.PI * 2); ctx.fill();
    }
    const g = h * 0.085;
    for (let i = SAL.parts.length - 1; i >= 0; i--) {
      const p = SAL.parts[i];
      p.life += dt;
      if (p.life > p.max) { SAL.parts.splice(i, 1); continue; }
      p.px = p.x; p.py = p.y;
      p.vy += g * dt;
      p.vx *= 1 - 1.1 * dt; p.vy *= 1 - 1.1 * dt;
      p.x += p.vx * dt; p.y += p.vy * dt;
      const k = 1 - p.life / p.max;
      ctx.strokeStyle = "hsla(" + p.hue.toFixed(0) + ",100%," +
        (56 + 26 * k).toFixed(0) + "%," + (k * 0.9).toFixed(3) + ")";
      ctx.lineWidth = 1.1 + 1.1 * k;
      ctx.beginPath(); ctx.moveTo(p.px, p.py); ctx.lineTo(p.x, p.y); ctx.stroke();
    }
    ctx.globalCompositeOperation = "source-over";
    SAL.raf = requestAnimationFrame(salFrame);
  }
  function salutStart() {
    if (SAL.on || !crMotionOk()) return;
    SAL.cv = SAL.cv || $("crsalut");
    if (!SAL.cv || !SAL.cv.getContext) return;
    SAL.ctx = SAL.ctx || SAL.cv.getContext("2d");
    if (!SAL.ctx) return;
    salSize();
    SAL.on = true; SAL.last = 0; SAL.next = 0; SAL.tick = 0;
    SAL.parts.length = 0; SAL.flash.length = 0;
    SAL.raf = requestAnimationFrame(salFrame);
  }
  function salutStop() {
    SAL.on = false;
    if (SAL.raf) cancelAnimationFrame(SAL.raf);
    SAL.raf = 0; SAL.parts.length = 0; SAL.flash.length = 0;
    if (SAL.ctx) SAL.ctx.clearRect(0, 0, SAL.w, SAL.h);
  }
  function openCredits() {
    if (crOpen()) return;          // повторный вызов (кнопка/URL) — не плодим второй цикл салюта
    renderCredits();
    endScr.classList.remove("show");        // титры — поверх пустого кадра, не поверх кнопок
    creditsEl.classList.add("show");
    creditsEl.setAttribute("aria-hidden", "false");
    if (D.crDecor) {                        // новогоднее убранство — только у новогодней
      crGarland();                          // гирлянда лампочек
      salutStart();                         // и салют за текстом
    }
    crMusicStart();
    runRoll();
  }
  function finishCredits() {
    if (!crOpen()) return;
    closeCredits();
    if (started) { endScr.classList.add("show"); fitScreens(); }
  }
  function closeCredits() {
    creditsEl.classList.remove("show");
    creditsEl.setAttribute("aria-hidden", "true");
    salutStop();
    stopRoll();
    crMusicEnd();
  }
  if (crList) crList.addEventListener("animationend", (e) => {
    if (e.animationName === "crUp") finishCredits();
  });

  // ---------- ввод ----------
  $("start").onclick = (e) => { e.stopPropagation(); start(); };
  $("teaser").onclick = (e) => { e.stopPropagation(); playCinema(AVM); };
  // кнопки тизера показываются только когда файл реально есть (D.avm)
  ["teaser", "e-teaser"].forEach(function (id) {
    const b = $(id); if (!b) return;
    if (AVM) { b.hidden = false; } else { b.onclick = null; b.hidden = true; }
  });
  if ($("toc-open")) $("toc-open").onclick = (e) => { e.stopPropagation(); tocOpen(); };
  if ($("t-toc")) $("t-toc").onclick = (e) => {   // книжка в тулбаре — из середины игры
    e.stopPropagation();
    if (tocIsOpen()) tocClose(); else tocOpen();
  };
  if ($("toc-x")) $("toc-x").onclick = (e) => { e.stopPropagation(); tocClose(); };
  if ($("toc-reset")) $("toc-reset").onclick = (e) => { e.stopPropagation(); resetProg(); };
  if (tocEl) tocEl.onclick = (e) => { if (e.target === tocEl) tocClose(); };   // клик мимо списка — закрыть

  // ---------- пасхалка «iddqd»: ввод ----------
  if (jumpEl) {
    jumpEl.onclick = (e) => {
      e.stopPropagation();                  // клик в панели не листает страницу
      if (e.target === jumpEl) jumpClose();  // клик мимо карточки — закрыть
    };
    if (jumpForm) jumpForm.onsubmit = (e) => { e.preventDefault(); jumpGo(jumpIn.value); };
    if ($("jump-x")) $("jump-x").onclick = (e) => { e.stopPropagation(); jumpClose(); };
    // 5 тапов подряд — вход для телефона, где нет клавиатуры
    const tapSecret = (el) => {
      if (!el) return;
      let n = 0, t = 0;
      el.addEventListener("click", (e) => {
        e.stopPropagation();
        const now = Date.now();
        if (now - t > 1400) n = 0;
        t = now;
        if (++n >= 5) { n = 0; jumpOpen(); }
      });
    };
    tapSecret($("chapter"));
    tapSecret(document.querySelector("#title .logo"));
  }
  $("e-menu").onclick = (e) => { e.stopPropagation(); goMenu(); };
  $("e-credits").onclick = (e) => { e.stopPropagation(); openCredits(); };
  $("cr-skip").onclick = (e) => { e.stopPropagation(); finishCredits(); };
  creditsEl.onclick = () => { finishCredits(); };     // клик по титрам — пропустить
  $("e-teaser").onclick = (e) => { e.stopPropagation(); playCinema(AVM); };
  prevBtn.onclick = (e) => { e.stopPropagation(); prev(); };
  nextBtn.onclick = (e) => { e.stopPropagation(); next(); };

  document.getElementById("stage").addEventListener("click", () => {
    if (tocShown) return;
    if (cinemaOpen || !vlayer.hidden || crOpen()) return;
    if (dedOpen()) { leaveDed(); return; }
    if (title.classList.contains("show") || endScr.classList.contains("show")) return;
    next();
  });
  let cheatBuf = "";
  addEventListener("keydown", (e) => {
    if (jumpShown) {                     // пасхалка открыта: Esc закрывает, остальное — в поле ввода
      if (e.key === "Escape") { e.preventDefault(); jumpClose(); }
      return;
    }
    // «iddqd» — читаем по e.code, поэтому работает и на русской раскладке
    if (!e.ctrlKey && !e.metaKey && !e.altKey) {
      const ch = (e.code && e.code.indexOf("Key") === 0)
        ? e.code.slice(3).toLowerCase()
        : (e.key && e.key.length === 1 ? e.key.toLowerCase() : "");
      if (ch) {
        cheatBuf = (cheatBuf + ch).slice(-5);
        if (cheatBuf === "iddqd") {
          cheatBuf = "";
          e.preventDefault();
          jumpOpen();
          return;
        }
      }
    }
    if (tocIsOpen()) {                   // оглавление: только Esc закрывает
      if (e.key === "Escape") { e.preventDefault(); tocClose(); }
      return;
    }
    if (dedOpen()) {                     // посвящение: любой « далее» уводит к прологу
      if ([" ", "Enter", "ArrowRight", "PageDown", "Escape"].includes(e.key)) { e.preventDefault(); leaveDed(); }
      return;
    }
    if (crOpen()) {                      // титры: листаются сами, любой « далее» — пропустить
      if ([" ", "Enter", "ArrowRight", "PageDown", "Escape"].includes(e.key)) { e.preventDefault(); finishCredits(); }
      return;
    }
    if (e.key === "Escape" && cinemaOpen) { skip.click(); return; }
    if (e.key === "Escape" && endScr.classList.contains("show")) { goMenu(); return; }
    if (cinemaOpen) return;
    if (!vlayer.hidden) {
      if (e.key === "Escape" || [" ", "Enter", "ArrowRight", "PageDown"].includes(e.key)) { e.preventDefault(); vskip.click(); }
      return;
    }
    if ([" ", "Enter", "ArrowRight", "PageDown"].includes(e.key)) {
      e.preventDefault();
      if (title.classList.contains("show")) return start();
      next();
    } else if (["ArrowLeft", "Backspace", "PageUp"].includes(e.key)) {
      e.preventDefault();
      if (title.classList.contains("show") || endScr.classList.contains("show")) return;
      prev();
    } else if (e.key === "p" || e.key === "P" || e.key === "\\u043f") {
      if (autoOn) { e.preventDefault(); togglePause(); }
    }
  });

  // свайп (тач) — слушаем весь документ: в портрете текст живёт вне 16:9-сцены
  let sx = 0, sy = 0, sw = false, swipedAt = 0;
  document.body.addEventListener("touchstart", (e) => {
    if (e.touches.length !== 1) return; sx = e.touches[0].clientX; sy = e.touches[0].clientY; sw = true;
  }, { passive: true });
  document.body.addEventListener("touchend", (e) => {
    if (!sw) return; sw = false;
    const dx = e.changedTouches[0].clientX - sx, dy = e.changedTouches[0].clientY - sy;
    if (cinemaOpen || crOpen() || dedOpen() || title.classList.contains("show") || endScr.classList.contains("show")) return;
    if (Math.abs(dx) > 48 && Math.abs(dx) > Math.abs(dy)) {
      swipedAt = Date.now();
      dx < 0 ? next() : prev();
    }
  }, { passive: true });

  // ---------- вписать экраны в высоту (короткий ландшафт / портрет) ----------
  // Контент титула в em/процентах — на телефоне он выше вьюпорта, поэтому
  // масштабируем блок целиком, а не режем кнопки (раньше так терялся «Тизер»).
  let fitT = null;
  function fitScreens() {
    ["title", "end"].forEach((id) => {
      const sc = $(id); if (!sc) return;
      const inner = sc.querySelector(".title-inner"); if (!inner) return;
      inner.style.transform = "none";
      const avail = sc.clientHeight * 0.94;
      const h = inner.scrollHeight;
      if (avail > 0 && h > avail) inner.style.transform = "scale(" + (avail / h).toFixed(4) + ")";
    });
  }
  addEventListener("resize", () => { clearTimeout(fitT); fitT = setTimeout(fitScreens, 80); });
  addEventListener("orientationchange", () => setTimeout(fitScreens, 200));

  // ---------- полный экран (убрать адресную строку) ----------
  const fsBtn = $("t-full"), toastEl = $("toast");
  let toastT = null;
  function toast(msg, ms) {
    toastEl.textContent = msg; toastEl.classList.add("on");
    clearTimeout(toastT); toastT = setTimeout(() => toastEl.classList.remove("on"), ms || 4500);
  }
  const fsEl = () => document.fullscreenElement || document.webkitFullscreenElement || null;
  function fsSync() { if (fsBtn) fsBtn.classList.toggle("on", !!fsEl()); }
  // Фуллскрин ПО КНОПКЕ «Начать» (Иван 2026-10-21). Требует жеста пользователя — клик
  // как раз он, так что можно сразу, без отдельного тумблера. Не трогаем iOS Safari:
  // там фуллскрина для элемента нет (только для <video>), поэтому молча пропускаем.
  function tryFullscreen() {
    if (qp.get("fs") === "0" || INSTANT || fsEl()) return false;
    const root = document.documentElement;
    const req = root.requestFullscreen || root.webkitRequestFullscreen;
    if (!req) return false;
    fsTried++;
    try {
      const p = req.call(root);
      if (p && p.catch) p.catch(() => {});
      return true;
    } catch (e) { return false; }
  }
  // Экран не гаснет во время чтения. Wake Lock API: Chrome/Edge (Android и десктоп),
  // Safari 16.4+ (iOS 16.4+). Нужен HTTPS или localhost — на GitHub Pages это есть.
  // Отключается адресом ?wake=0. После сворачивания вкладки браузер снимает лок
  // сам, поэтому возвращаем его по visibilitychange.
  const WAKE_OK = "wakeLock" in navigator && qp.get("wake") !== "0";
  let wakeLock = null, wakeWant = false, fsTried = 0;
  function wakeOn() {
    wakeWant = true;
    if (!WAKE_OK || wakeLock || document.visibilityState !== "visible") return;
    navigator.wakeLock.request("screen").then((l) => {
      wakeLock = l;
      l.addEventListener("release", () => { wakeLock = null; });
    }).catch(() => {});
  }
  function wakeOff() {
    wakeWant = false;
    try { if (wakeLock) wakeLock.release(); } catch (e) {}
    wakeLock = null;
  }
  document.addEventListener("visibilitychange", () => {
    if (document.visibilityState === "visible" && wakeWant) wakeOn();
  });
  function toggleFs() {
    if (fsEl()) { (document.exitFullscreen || document.webkitExitFullscreen || function () {}).call(document); return; }
    const root = document.documentElement;
    const req = root.requestFullscreen || root.webkitRequestFullscreen;
    if (req) { try { const p = req.call(root); if (p && p.catch) p.catch(() => {}); return; } catch (e) {} }
    const v = cinemaOpen ? avm : (!vlayer.hidden ? znak : null);   // iPhone: фуллскрин только для <video>
    if (v && v.webkitEnterFullscreen) { v.webkitEnterFullscreen(); return; }
    toast("На iPhone страницу во весь экран не развернуть: адресную строку убирает только запуск с иконки «На экран Домой».");
  }
  if (fsBtn) fsBtn.onclick = (e) => { e.stopPropagation(); toggleFs(); };
  document.addEventListener("fullscreenchange", fsSync);
  document.addEventListener("webkitfullscreenchange", fsSync);
  fsSync();

  // в портрете подстрочник живёт ВНЕ 16:9-сцены → тап по нему тоже листает
  // (после свайпа клик игнорируем, иначе страница уезжает на две вперёд)
  $("box").addEventListener("click", (e) => {
    if (cinemaOpen || !vlayer.hidden || dedOpen()) return;
    if (title.classList.contains("show") || endScr.classList.contains("show")) return;
    e.stopPropagation();
    if (Date.now() - swipedAt < 450) return;
    next();
  });

  // ---------- init ----------
  if (INSTANT) stage.classList.add("nofx");
  $("tt").textContent = D.title;
  $("tep").textContent = D.episode || "";
  $("tep").hidden = !D.episode;          // нет подзаголовка — нет и пустой строки
  $("byline").textContent = D.byline;
  $("e-byline").textContent = D.byline;
  // голос дочитал страницу → не ждём полный расчётный таймер
  voice.addEventListener("ended", () => {
    if (voQ.length) { playVoNext(); return; }   // ещё сегменты той же страницы
    if (!autoOn || cinemaOpen) return;
    const s = SCENES[pos]; if (!s) return;
    const nd = NODES[s.n], pg = nd.pages[s.p];
    if (curVo && voList(pg, nd).join("|") === curVo) scheduleAuto();
  });
  applyRate();                     // кнопка скорости: показать сохранённое значение
  syncToggles();
  updateStartBtn();                // «Продолжить» вместо «Начать», если прогресс сохранён
  // Значок перехода берётся с версией (D.emblemVer = хеш файла): иначе Pages отдаёт
  // старую картинку из кеша и форма (круг/пятиугольник) не меняется после пересборки.
  if (transLogo && NODES.some((nd) => nd.trans === "fade")) transLogo.src = transLogoUrl();
  plBuild();                       // запускаем фоновую предзагрузку с гл. экрана
  fitScreens();                    // титул/конец серии — вписать в высоту экрана
  if (location.protocol === "http:" || location.protocol === "https:") {
    // без service worker Chrome не ставит «на Домой» в режиме без адресной строки
    if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js").catch(() => {});
  }
  // отладочные хуки для автотестов движка (без влияния на работу)
  // отладочный вход для снимков титров (?credits=1 и проверка музыки) — не UI
  window.__CR = { open: openCredits, close: closeCredits,
                  state: () => ({ open: crOpen(), src: music.src, paused: music.paused,
                                  vol: music.volume, key: musicKey }) };
  window.__PL = { img: plImg, aud: plAud, vid: plVid, miss: plMiss,
                  queue: () => plQ.length, off: () => PRELOAD_OFF,
                  // память: сколько декодированных байт держим и каков потолок
                  bytes: () => plImgBytes(), cap: () => PL_CAP,
                  keep: () => plKeep.size, urls: (i) => plUrls(i),
                  trim: () => plTrim() };
  window.__DBG = { get pos() { return pos; }, get node() { return curNode; },
                   get typing() { return !!typing; },
                   get started() { return started; }, get inBreak() { return inBreak; },
                   get paused() { return paused; }, get voQ() { return voQ.length; },
                   get wake() { return { want: wakeWant, held: !!wakeLock, ok: WAKE_OK }; },
                   get fs() { return !!fsEl(); },
                   get fsTried() { return fsTried; },
                   // состояние музыки — для проверок «трек не рвётся» (_music_probe.py)
                   get music() { return { paused: music.paused, t: music.currentTime,
                                          vol: music.volume, dur: music.duration,
                                          key: musicKey, duck: duck,
                                          src: (music.currentSrc || "").split("/").pop() }; },
                   // голос — для проверки «страница озвучена, сегменты идут по очереди»
                   get voice() { return { paused: voice.paused, t: voice.currentTime,
                                          dur: voice.duration, q: voQ.length,
                                          who: curVo, files: voQ.slice(),
                                          src: (voice.currentSrc || "").split("/").pop() }; },
                   // звук сцены (@sfx) — для проверки «звук есть, музыка приглушена»
                   get sfx() { return { paused: sfx.paused, t: sfx.currentTime,
                                        dur: sfx.duration, vol: sfx.volume,
                                        ducked: sfxDucked,
                                        src: (sfx.currentSrc || "").split("/").pop() }; } };
  window.__TOC = { open: tocOpen, close: tocClose, jump: tocJump, reset: resetProg,
                   render: renderToc, get max() { return progMax; },
                   get shown() { return tocShown; },
                   counts: () => TOC.map((c) => c.t + ":" + c.items.reduce((s, it) => s + nodePages(it[0]), 0)) };
  if (SHOT) {                      // режим скриншота: сразу к нужному узлу
    started = true;
    const ni = parseInt(qp.get("node"), 10);
    const nd = NODES[ni];
    if (nd && nd.t === "scene") {
      const base = scriptStart[ni] || 0;
      enterPos(base + parseInt(qp.get("page") || "0", 10));
    } else if (nd && nd.t === "znak") { enterZnak(nd); }
    else if (nd && nd.t === "ded") { enterDed(); }
    else if (nd && nd.t === "title") { enterTitle(); }
    else { enterEnd(); }
    if (qp.get("credits") === "1") openCredits();   // ?node=99&credits=1 — снимок титров
    // В этом режиме кнопки «Начать» нет, а браузер не даёт звук без действия
    // человека — первый тап/клик по странице включает музыку (2026-12-08).
    if (music.src && musicOn) {
      music.play().catch(() => {
        const kick = () => {
          document.removeEventListener("pointerdown", kick);
          if (musicOn) music.play().catch(() => {});
        };
        document.addEventListener("pointerdown", kick);
      });
    }
  }
  if (qp.get("toc") === "1") tocOpen();             // ?toc=1 — снимок оглавления без клика
})();

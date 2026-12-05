/* ШЛЮЗ 18+ — маркировка по ФЗ-436 «О защите детей от информации, причиняющей
   вред их здоровью и развитию» (ст. 10–11): нужен не только знак «18+», но и
   описание, чего именно в произведении не для детей, плюс механизм ограничения
   доступа. Здесь: экран-шлюз ДО заставки → «Мне исполнилось 18» открывает меню,
   «Мне ещё нет 18» уводит на заглушку в мире истории (скамейка, карты таро).

   Файл ОДИН на три сборки: novella/sveta/vn → novella/sveta_stories/vn и vn2
   копируется tools/_copy_engine.py / ensure_engine() в tools/_build.py.
   Правки движка — только по слову Ивана.

   Адреса:
     ?age=1  — показать шлюз принудительно (локальный просмотр, снимки);
     ?age=2  — вести себя как на живом сайте, даже на localhost (проверки памяти);
     ?age=0  — не показывать никогда (служебное);
     localhost / 127.0.0.1 / file: — шлюз молчит сам (локальные проверки),
               на piroman99.github.io он работает всегда.
   Память: sessionStorage — спрашиваем один раз за визит (решение Ивана:
   «каждый визит, но в пределах вкладки один раз»), навсегда не запоминаем. */
(function () {
  var VN = window.VN || {};
  var KEY = 'sveta.age.v1';
  var qp = new URLSearchParams(location.search);
  var mode = qp.get('age');

  /* Описание «чего именно там не для детей» — своё на каждую историю
     (в «Осталась» есть выстрелы и гибель персонажа, в двух других нет).
     Считаем ДО ранних выходов: строку читает и плашка 18+ в кинозале (app.js),
     иначе тизер без описания оставался бы в служебных режимах. */
  var NOTE = 'Сцены курения табака и употребления алкоголя, упоминания интимных отношений.';
  var NOTES = {
    sveta: NOTE,
    stories: NOTE,
    stories_vn2: 'Сцены курения табака и употребления алкоголя, упоминания ' +
      'интимных отношений, описания насилия и гибели персонажа.'
  };
  var note = NOTES[VN.story] || NOTE;
  var title = VN.title || 'Света';
  var ep = VN.episode || '';
  var byline = VN.byline || 'Москва, 1996';
  window.AGE_NOTE = note;

  if (mode === '0') return;
  var local = location.protocol === 'file:' ||
    /^(localhost|127\.0\.0\.1|\[::1\]|::1)$/.test(location.hostname);
  if (mode !== '1') {
    // ?age=2 — режим проверки: память сессии работает так же, как на сайте
    if (local && mode !== '2') return;
    try { if (sessionStorage.getItem(KEY) === 'ok') return; } catch (e) {}
  }

  /* Колода для заглушки: три карты, на каждой — шутка про возраст. */
  var CARDS = [
    { t: 'Колесо Фортуны', v: 'Фортуна повернётся. Обещаю. Просто не сегодня.' },
    { t: 'Отшельник', v: 'Зайди погодя. Года через три.' },
    { t: 'Тройка мечей', v: 'Рано. Совсем рано. Даже Костя подождёт.' }
  ];
  var VERDICT = ['Ага. Ещё две.', 'И последнюю.', 'Карты сошлись: рано. Врут? Кнопка ниже.'];

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c];
    });
  }

  var cardsHtml = CARDS.map(function (c, i) {
    return '<button class="agc" data-i="' + i + '" aria-label="Карта">' +
      '<span class="agc-in">' +
        '<span class="agc-back" aria-hidden="true">✦</span>' +
        '<span class="agc-front"><b>' + esc(c.t) + '</b><i>' + esc(c.v) + '</i></span>' +
      '</span></button>';
  }).join('');

  var gate = document.createElement('div');
  gate.id = 'agegate';
  gate.setAttribute('role', 'dialog');
  gate.setAttribute('aria-modal', 'true');
  gate.setAttribute('aria-label', 'Подтверждение возраста');
  gate.innerHTML =
    '<div class="ag-scroll" id="ag-main">' +
      '<div class="ag-box">' +
        '<div class="ag-badge">18+</div>' +
        '<h1 class="ag-ttl">' + esc(title) + '</h1>' +
        (ep ? '<p class="ag-ep">' + esc(ep) + '</p>' : '') +
        '<p class="ag-sub">визуальная новелла · ' + esc(byline) + '</p>' +
        '<div class="ag-line"></div>' +
        '<p class="ag-warn">' + esc(note) + '</p>' +
        '<p class="ag-warn2">Не предназначено для лиц, не достигших 18 лет.</p>' +
        '<div class="ag-btns">' +
          '<button class="ag-yes" id="ag-yes">Мне исполнилось 18</button>' +
          '<button class="ag-no" id="ag-no">Мне ещё нет 18</button>' +
        '</div>' +
        '<p class="ag-foot">Знак информационной продукции 18+ · художественный вымысел</p>' +
      '</div>' +
    '</div>' +
    '<div class="ag-scroll ag-hide" id="ag-kid">' +
      '<div class="ag-box">' +
        '<p class="ag-kicker">Ну вот</p>' +
        '<h2 class="ag-ttl2">Света поехала дальше без вас</h2>' +
        '<p class="ag-kidp">Возвращайтесь, когда стукнет восемнадцать.<br>' +
          'А пока — погадаем.</p>' +
        '<div class="ag-cards">' + cardsHtml + '</div>' +
        '<p class="ag-verdict" id="ag-verdict">Карты ждут. Тяните любую.</p>' +
        '<button class="ag-back" id="ag-back">Я нажал(а) не туда — мне уже есть 18</button>' +
      '</div>' +
    '</div>';

  document.documentElement.classList.add('age-lock');
  document.body.appendChild(gate);

  var main = gate.querySelector('#ag-main');
  var kid = gate.querySelector('#ag-kid');
  var verdict = gate.querySelector('#ag-verdict');
  var flipped = 0;

  function close() {
    gate.classList.add('ag-off');
    document.documentElement.classList.remove('age-lock');
    setTimeout(function () { if (gate.parentNode) gate.parentNode.removeChild(gate); }, 420);
  }

  gate.querySelector('#ag-yes').addEventListener('click', function () {
    try { sessionStorage.setItem(KEY, 'ok'); } catch (e) {}
    close();
  });

  gate.querySelector('#ag-no').addEventListener('click', function () {
    main.classList.add('ag-hide');
    kid.classList.remove('ag-hide');
    kid.scrollTop = 0;
  });

  gate.querySelector('#ag-back').addEventListener('click', function () {
    kid.classList.add('ag-hide');
    main.classList.remove('ag-hide');
    main.scrollTop = 0;
  });

  gate.querySelector('#ag-kid').addEventListener('click', function (ev) {
    var card = ev.target.closest ? ev.target.closest('.agc') : null;
    if (!card || card.classList.contains('flip')) return;
    card.classList.add('flip');
    flipped++;
    verdict.textContent = VERDICT[Math.min(flipped, VERDICT.length) - 1];
  });
})();

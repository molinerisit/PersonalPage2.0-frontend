/* Julian Molineris — portfolio. Sin dependencias.
   i18n: el HTML trae español; window.JM_EN (assets/i18n-en.js) aporta inglés por clave data-i18n. */
(function () {
  'use strict';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var wait = function (ms) { return new Promise(function (r) { setTimeout(r, reduce ? 0 : ms); }); };
  var lang = 'es';
  var T = function (es, en) { return lang === 'en' ? en : es; };

  var yr = $('#yr'); if (yr) yr.textContent = new Date().getFullYear();

  /* ---------- Idioma ---------- */
  var EN = window.JM_EN || {};
  var ATTRS = ['alt', 'aria-label', 'title', 'placeholder', 'content'];
  function applyLang(next, save) {
    lang = next === 'en' ? 'en' : 'es';
    document.documentElement.lang = lang;
    $$('[data-i18n]').forEach(function (el) {
      var k = el.getAttribute('data-i18n');
      if (el.__es === undefined) el.__es = el.innerHTML;
      el.innerHTML = lang === 'en' && EN[k] !== undefined ? EN[k] : el.__es;
    });
    ATTRS.forEach(function (a) {
      $$('[data-i18n-' + a + ']').forEach(function (el) {
        var k = el.getAttribute('data-i18n-' + a);
        var store = '__es_' + a;
        if (el[store] === undefined) el[store] = el.getAttribute(a) || '';
        el.setAttribute(a, lang === 'en' && EN[k] !== undefined ? EN[k] : el[store]);
      });
    });
    $$('[data-href-en]').forEach(function (el) {
      if (el.__esHref === undefined) el.__esHref = el.getAttribute('href');
      el.setAttribute('href', lang === 'en' ? el.getAttribute('data-href-en') : el.__esHref);
    });
    if (EN['doc.title'] && document.body.dataset.title) {
      if (!document.__esTitle) document.__esTitle = document.title;
      document.title = lang === 'en' ? (EN[document.body.dataset.title] || document.__esTitle) : document.__esTitle;
    }
    $$('.lang button').forEach(function (b) { b.setAttribute('aria-pressed', String(b.dataset.lang === lang)); });
    if (save) { try { localStorage.setItem('jm-lang', lang); } catch (e) {} }
    document.dispatchEvent(new CustomEvent('jm:lang', { detail: lang }));
  }
  $$('.lang button').forEach(function (b) { b.addEventListener('click', function () { applyLang(b.dataset.lang, true); }); });
  var initial = 'es';
  var q = new URLSearchParams(location.search).get('lang');
  if (q === 'en' || q === 'es') { initial = q; applyLang(initial, true); }
  else { try { initial = localStorage.getItem('jm-lang') || 'es'; } catch (e) {} if (initial === 'en') applyLang('en', false); }

  /* ---------- Cabecera y menú ---------- */
  var head = $('.head');
  var onScroll = function () { head.classList.toggle('scrolled', window.scrollY > 4); };
  window.addEventListener('scroll', onScroll, { passive: true }); onScroll();
  var menuBtn = $('.menu-btn'), nav = $('#nav');
  function setMenu(open) {
    nav.classList.toggle('open', open);
    menuBtn.setAttribute('aria-expanded', String(open));
  }
  if (menuBtn) {
    menuBtn.addEventListener('click', function () { var open = !nav.classList.contains('open'); setMenu(open); if (open) { var first = nav.querySelector('a'); if (first) first.focus(); } });
    $$('a', nav).forEach(function (a) { a.addEventListener('click', function () { setMenu(false); }); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && nav.classList.contains('open')) { setMenu(false); menuBtn.focus(); } });
  }

  /* ---------- Portada: la lectura viaja balanza → módulo → caja ---------- */
  (function chain() {
    var root = $('#chain'); if (!root) return;
    var out = $('#chain-out'), pulse = $('#chain-pulse'), replay = $('#chain-replay');
    var a = $('#tr-a'), b = $('#tr-b');
    var KG = 1.254, running = false;
    var fmt = function (v) { return v.toFixed(3).replace('.', lang === 'en' ? '.' : ',') + ' kg'; };
    function finalState() { out.value = out.textContent = fmt(KG); pulse.style.opacity = 0; [a, b].forEach(function (p) { p.style.strokeDashoffset = 0; }); }
    function draw(path, ms) {
      return new Promise(function (resolve) {
        var len = path.getTotalLength(), t0 = null;
        path.style.strokeDasharray = len; path.style.strokeDashoffset = len;
        pulse.style.opacity = 1;
        function f(ts) {
          if (t0 === null) t0 = ts;
          var p = Math.min(1, (ts - t0) / ms), e = 1 - Math.pow(1 - p, 3);
          path.style.strokeDashoffset = len * (1 - e);
          var pt = path.getPointAtLength(len * e); pulse.setAttribute('cx', pt.x); pulse.setAttribute('cy', pt.y);
          if (p < 1) requestAnimationFrame(f); else resolve();
        }
        requestAnimationFrame(f);
      });
    }
    function count(ms) {
      return new Promise(function (resolve) {
        var t0 = null;
        function f(ts) {
          if (t0 === null) t0 = ts;
          var p = Math.min(1, (ts - t0) / ms);
          out.textContent = fmt(KG * (1 - Math.pow(1 - p, 3)));
          if (p < 1) requestAnimationFrame(f); else resolve();
        }
        requestAnimationFrame(f);
      });
    }
    async function play() {
      if (running) return; running = true;
      out.textContent = fmt(0);
      await wait(350); await draw(a, 1100); await draw(b, 900);
      pulse.style.opacity = 0; await count(700);
      running = false;
    }
    document.addEventListener('jm:lang', function () { if (!running) out.textContent = fmt(KG); });
    if (replay) replay.addEventListener('click', function () { if (reduce) { finalState(); return; } play(); });
    if (reduce) { finalState(); return; }
    play();
  })();

  /* ---------- Pestañas (patrón ARIA) ---------- */
  $$('[role="tablist"]').forEach(function (list) {
    var tabs = $$('[role="tab"]', list);
    function sel(t, focus) {
      tabs.forEach(function (x) {
        var on = x === t; x.setAttribute('aria-selected', String(on)); x.tabIndex = on ? 0 : -1;
        document.getElementById(x.getAttribute('aria-controls')).hidden = !on;
      });
      if (focus) t.focus();
    }
    tabs.forEach(function (t, i) {
      t.addEventListener('click', function () { sel(t); });
      t.addEventListener('keydown', function (e) {
        var n = { ArrowRight: tabs[(i + 1) % tabs.length], ArrowLeft: tabs[(i - 1 + tabs.length) % tabs.length], Home: tabs[0], End: tabs[tabs.length - 1] }[e.key];
        if (n) { e.preventDefault(); sel(n, true); }
      });
    });
  });

  /* ---------- Caso Ajolote: recorrido de una lectura ---------- */
  (function flow() {
    var root = $('#flow'); if (!root) return;
    var steps = $$('#flow-steps li'), btn = $('#flow-play');
    var lcd = $('#fs-lcd'), line = $('#fs-line'), kg = $('#fs-kg'), total = $('#fs-total'), pk = $('#fs-packet');
    var nodes = [$('#fs-scale'), $('#fs-mod'), $('#fs-mod'), $('#fs-pos')];
    var wa = $('#fs-wa'), wb = $('#fs-wb');
    var KG = 1.254, PRICE = 9800, running = false;
    var dec = function (v) { return v.toFixed(3).replace('.', lang === 'en' ? '.' : ','); };
    var ars = function (v) { return '$ ' + Math.round(v).toLocaleString(lang === 'en' ? 'en-US' : 'es-AR'); };
    function step(i) {
      steps.forEach(function (li, k) { li.classList.toggle('on', k === i); li.classList.toggle('done', k < i); });
      nodes.forEach(function (n) { n.classList.remove('on'); }); if (nodes[i]) nodes[i].classList.add('on');
    }
    function fill() { lcd.textContent = dec(KG); kg.textContent = dec(KG) + ' kg × ' + ars(PRICE) + '/kg'; total.textContent = ars(KG * PRICE); line.setAttribute('opacity', 1); }
    function finalState() { fill(); steps.forEach(function (li) { li.classList.remove('on'); li.classList.add('done'); }); nodes.forEach(function (n) { n.classList.remove('on'); }); pk.style.opacity = 0; }
    function travel(path, ms) {
      return new Promise(function (resolve) {
        var len = path.getTotalLength(), t0 = null; pk.style.opacity = 1;
        function f(ts) { if (t0 === null) t0 = ts; var p = Math.min(1, (ts - t0) / ms); var pt = path.getPointAtLength(len * p); pk.setAttribute('cx', pt.x); pk.setAttribute('cy', pt.y); if (p < 1) requestAnimationFrame(f); else { pk.style.opacity = 0; resolve(); } }
        requestAnimationFrame(f);
      });
    }
    async function play() {
      if (running) return; running = true; btn.disabled = true;
      line.setAttribute('opacity', 0); lcd.textContent = dec(0);
      step(0); await wait(250); lcd.textContent = dec(KG); await wait(700);
      await travel(wa, 900); step(1); await wait(900);
      step(2); await travel(wb, 900); step(3); fill(); await wait(1300);
      finalState(); btn.disabled = false; running = false;
    }
    btn.addEventListener('click', function () { if (reduce) finalState(); else play(); });
    document.addEventListener('jm:lang', function () { if (!running) fill(); });
    finalState();
  })();

  /* ---------- Demo de sincronización: conteo vs entrada ---------- */
  (function sync() {
    var root = $('#sync'); if (!root) return;
    var modeBtns = $$('[data-mode]', root);
    var opWeb = $('#op-web'), opPos = $('#op-pos'), posNet = $('#pos-net');
    var stock = $('#srv-stock'), ver = $('#srv-ver'), log = $('#srv-log');
    var outNaive = $('#out-naive'), outGood = $('#out-good');
    var next = $('#sync-next'), dup = $('#sync-dup'), reset = $('#sync-reset'), status = $('#sync-status');
    var mode = 'conteo', step = 0, lines = [];
    function msgs() {
      return mode === 'conteo' ? [
        T('Paso 0 de 3. La caja está sin conexión y guarda su conteo en una cola local.', 'Step 0 of 3. The checkout is offline and keeps its count in a local queue.'),
        T('Paso 1 de 3. La web registra un conteo de 500 sobre la versión v7. El servidor pasa a v8.', 'Step 1 of 3. The web panel records a count of 500 on version v7. The server moves to v8.'),
        T('Paso 2 de 3. La caja vuelve a tener conexión y envía su cola: un conteo de 200, también sobre v7.', 'Step 2 of 3. The checkout reconnects and sends its queue: a count of 200, also on v7.'),
        T('Paso 3 de 3. Dos conteos sobre la misma versión no se suman: el servidor pide conciliar. Probá reenviar la operación.', 'Step 3 of 3. Two counts on the same version are not added: the server asks for reconciliation. Try resending the operation.')
      ] : [
        T('Paso 0 de 3. La caja está sin conexión y guarda una entrada de 200 unidades en su cola.', 'Step 0 of 3. The checkout is offline and queues a delivery of 200 units.'),
        T('Paso 1 de 3. La web registra un conteo de 500 sobre la versión v7. El servidor pasa a v8.', 'Step 1 of 3. The web panel records a count of 500 on version v7. The server moves to v8.'),
        T('Paso 2 de 3. La caja vuelve a tener conexión y envía la entrada de +200.', 'Step 2 of 3. The checkout reconnects and sends the +200 delivery.'),
        T('Paso 3 de 3. Una entrada real sí se suma al conteo: 700. Probá reenviar la operación.', 'Step 3 of 3. A real delivery is added to the count: 700. Try resending the operation.')
      ];
    }
    function render() {
      opWeb.textContent = T('conteo = 500, base v7', 'count = 500, base v7');
      opPos.textContent = mode === 'conteo' ? T('conteo = 200, base v7', 'count = 200, base v7') : T('entrada +200, base v7', 'delivery +200, base v7');
      outNaive.textContent = step >= 3 ? '700' : '…';
      outGood.textContent = step < 3 ? '…' : (mode === 'conteo' ? T('Stock en revisión: 500 o 200', 'Stock under review: 500 or 200') : T('700 (500 contados + 200 recibidos)', '700 (500 counted + 200 received)'));
      status.textContent = msgs()[step];
      opPos.className = 'op' + (step === 0 || step === 2 ? ' on' : '') + (step >= 3 ? ' sent' : '');
      opWeb.className = 'op' + (step === 1 ? ' on' : '') + (step >= 2 ? ' sent' : '');
      posNet.textContent = step >= 2 ? T('en línea', 'online') : T('sin conexión', 'offline');
      posNet.classList.toggle('off', step < 2);
      if (step === 0) { stock.textContent = '300'; stock.classList.remove('review'); ver.textContent = T('versión v7', 'version v7'); }
      if (step >= 1 && step < 3) { stock.textContent = '500'; ver.textContent = T('versión v8', 'version v8'); }
      if (step >= 3) {
        if (mode === 'conteo') { stock.textContent = T('Stock en revisión', 'Under review'); stock.classList.add('review'); ver.textContent = T('conflicto con v8, requiere conciliación', 'conflict with v8, needs reconciliation'); }
        else { stock.textContent = '700'; stock.classList.remove('review'); ver.textContent = T('versión v9', 'version v9'); }
      }
      log.innerHTML = ''; lines.forEach(function (l) { var li = document.createElement('li'); li.textContent = T(l[0], l[1]); log.appendChild(li); });
      next.disabled = step >= 3; dup.disabled = step < 3;
    }
    next.addEventListener('click', function () {
      if (step >= 3) return; step++;
      if (step === 1) lines.push(['web: conteo 500 (base v7), aplicado, v8', 'web: count 500 (base v7), applied, v8']);
      if (step === 3) lines.push(mode === 'conteo' ? ['caja: conteo 200 (base v7), conflicto con v8', 'checkout: count 200 (base v7), conflicts with v8'] : ['caja: entrada +200 (op c1-0412), aplicada, v9', 'checkout: delivery +200 (op c1-0412), applied, v9']);
      render();
    });
    dup.addEventListener('click', function () {
      lines.push(['caja: reenvío de la misma operación, ya registrada, sin cambios', 'checkout: same operation resent, already recorded, no change']);
      render();
      status.textContent = T('El reenvío tiene la misma identidad: el servidor lo reconoce y no vuelve a sumar.', 'The resend has the same identity: the server recognizes it and does not add it again.');
    });
    reset.addEventListener('click', function () { step = 0; lines = []; render(); });
    modeBtns.forEach(function (b) { b.addEventListener('click', function () { mode = b.dataset.mode; modeBtns.forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); }); step = 0; lines = []; render(); }); });
    document.addEventListener('jm:lang', render);
    render();
  })();

  /* ---------- Wazai: provisional vs confirmado ---------- */
  (function wazai() {
    var log = $('#wz-log'); if (!log) return;
    var play = $('#wz-play'), reset = $('#wz-reset'), token = 0;
    function script() {
      return [
        { who: 'them', src: 'Thanks for joining. Can you walk me through the stock sync issue?', partial: T('Gracias por sumarte. ¿Podés contarme el', 'Gracias por sumarte. ¿Podés contarme el'), final: 'Gracias por sumarte. ¿Podés contarme el problema de sincronización del stock?' },
        { who: 'me', src: 'Sí. Dos conteos se estaban sumando como si fueran entradas de mercadería.', partial: 'Yes. Two counts were being added', final: 'Yes. Two counts were being added as if they were stock deliveries.' },
        { who: 'them', src: 'Got it. And how did you test it: offline sales, duplicates, two registers?', partial: 'Entiendo. ¿Y cómo lo probaste:', final: 'Entiendo. ¿Y cómo lo probaste: ventas sin conexión, duplicados, dos cajas?', late: 'Gracias por sumarte. ¿Me contás el problema de sincronización del stock?' }
      ];
    }
    function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
    function node(t) {
      var box = el('div', 'wz-turn ' + t.who);
      var who = el('div', 'wz-who', t.who === 'them' ? T('Interlocutor, inglés', 'Other person, English') : T('Vos, español', 'You, Spanish'));
      var st = el('span', 's', T('provisional', 'provisional')); who.appendChild(st);
      var tr = el('div', 'wz-tr');
      box.appendChild(who); box.appendChild(el('div', 'wz-src', t.src)); box.appendChild(tr);
      return { box: box, st: st, tr: tr };
    }
    function set(tr, confirmed, partial) { tr.textContent = ''; if (confirmed) tr.appendChild(document.createTextNode(confirmed)); if (partial) tr.appendChild(el('span', 'partial', partial)); }
    function staticState() {
      token++; log.setAttribute('aria-live', 'polite'); log.innerHTML = '';
      script().forEach(function (t, i, all) {
        var n = node(t); n.st.textContent = T('confirmado', 'confirmed');
        set(n.tr, i === 0 ? all[2].late : t.final);
        if (i === 0) n.box.appendChild(el('div', 'wz-late', T('Corrección tardía aplicada en su turno, sin mover la conversación.', 'Late correction applied in its own turn, without moving the conversation.')));
        log.appendChild(n.box);
      });
      play.disabled = false;
    }
    async function run() {
      var my = ++token; log.innerHTML = ''; play.disabled = true; log.setAttribute('aria-live', 'off'); var nodes = [];
      var s = script();
      for (var i = 0; i < s.length; i++) {
        var t = s[i], n = node(t); nodes.push(n); log.appendChild(n.box);
        var words = t.partial.split(' '), acc = '';
        for (var w = 0; w < words.length; w++) { if (my !== token) return; acc += (w ? ' ' : '') + words[w]; set(n.tr, '', acc); await wait(170); }
        await wait(450); if (my !== token) return;
        set(n.tr, t.final); n.st.textContent = T('confirmado', 'confirmed');
        if (t.late) {
          await wait(700); if (my !== token) return;
          set(nodes[0].tr, t.late); nodes[0].st.textContent = T('confirmado, actualizado', 'confirmed, updated');
          nodes[0].box.appendChild(el('div', 'wz-late', T('Llegó una respuesta tardía: se aplicó en su turno, sin mover la conversación.', 'A late result arrived: it was applied in its own turn, without moving the conversation.')));
        }
        await wait(650); if (my !== token) return;
      }
      log.setAttribute('aria-live', 'polite'); play.disabled = false;
    }
    play.addEventListener('click', function () { if (reduce) staticState(); else run(); });
    reset.addEventListener('click', staticState);
    document.addEventListener('jm:lang', staticState);
    if ('IntersectionObserver' in window) new IntersectionObserver(function (en) { if (!en[0].isIntersecting && play.disabled) staticState(); }).observe(log);
    staticState();
  })();

  /* ---------- Contacto (backend existente + reCAPTCHA v2) ---------- */
  (function contact() {
    var form = $('#contacto-form'); if (!form) return;
    var st = $('#contacto-status'), loaded = false;
    /* Sin backend configurado: el formulario arma el correo y lo abre en la app del visitante. */
    if (!window.JM_API_BASE) {
      var note = $('#contacto-note'); if (note) note.hidden = false;
      form.addEventListener('submit', function (e) {
        e.preventDefault();
        if (!form.checkValidity()) { st.textContent = T('Completá nombre, un email válido y el mensaje.', 'Fill in your name, a valid email and the message.'); form.reportValidity(); return; }
        var fd = new FormData(form);
        var subject = T('Contacto desde el portfolio: ', 'Portfolio contact: ') + fd.get('name');
        var body = fd.get('message') + '\n\n' + fd.get('name') + ' <' + fd.get('email') + '>';
        st.textContent = T('Abrimos tu app de correo con el mensaje listo. Si no se abre, escribime a julianmolinerisit@gmail.com.', 'Your email app is opening with the message ready. If it does not open, email me at julianmolinerisit@gmail.com.');
        window.location.href = 'mailto:julianmolinerisit@gmail.com?subject=' + encodeURIComponent(subject) + '&body=' + encodeURIComponent(body);
      });
      return;
    }
    var cap = $('.g-recaptcha', form); if (cap) cap.hidden = false;
    var sb = $('button[type=submit]', form); sb.setAttribute('data-i18n', 'ct.send'); sb.__es = 'Enviar mensaje'; sb.innerHTML = T('Enviar mensaje', 'Send message');
    function load() { if (loaded) return; loaded = true; var s = document.createElement('script'); s.src = 'https://www.google.com/recaptcha/api.js?hl=' + lang; s.async = true; s.defer = true; document.head.appendChild(s); }
    if ('IntersectionObserver' in window) { var o = new IntersectionObserver(function (en) { if (en[0].isIntersecting) { load(); o.disconnect(); } }, { rootMargin: '600px' }); o.observe(form); } else load();
    form.addEventListener('focusin', load);
    form.addEventListener('submit', async function (e) {
      e.preventDefault();
      if (!form.checkValidity()) { st.textContent = T('Completá nombre, un email válido y el mensaje.', 'Fill in your name, a valid email and the message.'); form.reportValidity(); return; }
      var fd = new FormData(form), payload = Object.fromEntries(fd.entries());
      payload.captchaToken = fd.get('g-recaptcha-response');
      if (!payload.captchaToken) { st.textContent = T('Marcá la casilla «No soy un robot».', 'Tick the "I\'m not a robot" box.'); return; }
      var btn = $('button[type=submit]', form); btn.disabled = true; st.textContent = T('Enviando…', 'Sending…');
      try {
        var res = await fetch(window.JM_API_BASE + '/api/contact', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) });
        var data = await res.json();
        if (data.ok) { st.textContent = T('Mensaje enviado. Te respondo pronto.', 'Message sent. I will reply soon.'); form.reset(); if (window.grecaptcha) window.grecaptcha.reset(); }
        else st.textContent = T('No se pudo enviar: ', 'Could not send: ') + (data.error || '') + T('. Escribime por email.', '. Please email me.');
      } catch (err) { st.textContent = T('Error de red. Escribime a julianmolinerisit@gmail.com.', 'Network error. Email me at julianmolinerisit@gmail.com.'); }
      btn.disabled = false;
    });
  })();
})();

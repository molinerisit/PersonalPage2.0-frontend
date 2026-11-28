/* Julian Molineris — portfolio 2026. Sin dependencias. */
(function () {
  'use strict';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var $ = function (s, r) { return (r || document).querySelector(s); };
  var $$ = function (s, r) { return Array.prototype.slice.call((r || document).querySelectorAll(s)); };
  var wait = function (ms) { return new Promise(function (r) { setTimeout(r, reduce ? 0 : ms); }); };

  var yr = $('#yr'); if (yr) yr.textContent = new Date().getFullYear();

  /* ---------- Header y menú ---------- */
  var head = $('.site-head');
  var onScroll = function () { head.classList.toggle('is-scrolled', window.scrollY > 8); };
  window.addEventListener('scroll', onScroll, { passive: true }); onScroll();

  var menuBtn = $('.menu-btn'), nav = $('#nav');
  function closeMenu() { nav.classList.remove('is-open'); menuBtn.setAttribute('aria-expanded', 'false'); menuBtn.setAttribute('aria-label', 'Abrir menú'); }
  menuBtn.addEventListener('click', function () {
    var open = !nav.classList.contains('is-open');
    nav.classList.toggle('is-open', open);
    menuBtn.setAttribute('aria-expanded', String(open));
    menuBtn.setAttribute('aria-label', open ? 'Cerrar menú' : 'Abrir menú');
  });
  $$('a', nav).forEach(function (a) { a.addEventListener('click', closeMenu); });
  document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && nav.classList.contains('is-open')) { closeMenu(); menuBtn.focus(); } });

  /* ---------- Revelado al hacer scroll ---------- */
  var reveals = $$('.reveal');
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); } });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add('in'); });
  }

  /* ---------- Pestañas de Ajolote (patrón ARIA tabs) ---------- */
  var tabs = $$('[role="tab"]');
  function selectTab(tab, focus) {
    tabs.forEach(function (t) {
      var on = t === tab;
      t.setAttribute('aria-selected', String(on));
      t.tabIndex = on ? 0 : -1;
      document.getElementById(t.getAttribute('aria-controls')).hidden = !on;
    });
    if (focus) tab.focus();
  }
  tabs.forEach(function (t, i) {
    t.addEventListener('click', function () { selectTab(t); });
    t.addEventListener('keydown', function (e) {
      var n = null;
      if (e.key === 'ArrowRight') n = tabs[(i + 1) % tabs.length];
      if (e.key === 'ArrowLeft') n = tabs[(i - 1 + tabs.length) % tabs.length];
      if (e.key === 'Home') n = tabs[0];
      if (e.key === 'End') n = tabs[tabs.length - 1];
      if (n) { e.preventDefault(); selectTab(n, true); }
    });
  });

  /* ---------- 1. Balanza → módulo → pantalla ---------- */
  (function flow() {
    var root = $('#flow'); if (!root) return;
    var steps = $$('#flow-steps li'), btn = $('#flow-play');
    var scale = $('#fw-scale'), led = $('#fw-led'), line = $('#fw-line');
    var lineKg = $('#fw-line-kg'), lineTotal = $('#fw-line-total'), packet = $('#packet');
    var nodes = { scale: $('#n-scale'), mod: $('#n-mod'), pos: $('#n-pos') };
    var wireA = $('#wire-a'), wireB = $('#wire-b');
    var KG = 1.254, PRICE = 9800; // valores de ejemplo
    var running = false, played = false;
    var fmtKg = function (v) { return v.toFixed(3).replace('.', ','); };
    var fmtArs = function (v) { return '$ ' + Math.round(v).toLocaleString('es-AR'); };

    function setStep(i) {
      steps.forEach(function (li, k) { li.classList.toggle('on', k === i); li.classList.toggle('done', k < i); });
      nodes.scale.classList.toggle('on', i === 0);
      nodes.mod.classList.toggle('on', i === 1 || i === 2);
      nodes.pos.classList.toggle('on', i === 3);
    }
    function finalState() {
      scale.textContent = fmtKg(KG);
      led.setAttribute('fill', '#F26A00');
      lineKg.textContent = fmtKg(KG) + ' kg × ' + fmtArs(PRICE) + '/kg';
      lineTotal.textContent = fmtArs(KG * PRICE);
      line.setAttribute('opacity', '1');
      packet.style.opacity = 0;
      steps.forEach(function (li) { li.classList.remove('on'); li.classList.add('done'); });
      Object.keys(nodes).forEach(function (k) { nodes[k].classList.remove('on'); });
    }
    function travel(path, ms) {
      return new Promise(function (resolve) {
        if (reduce) return resolve();
        var len = path.getTotalLength(), t0 = null;
        packet.style.opacity = 1;
        function frame(ts) {
          if (t0 === null) t0 = ts;
          var p = Math.min(1, (ts - t0) / ms), e = p < .5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2;
          var pt = path.getPointAtLength(len * e);
          packet.setAttribute('cx', pt.x); packet.setAttribute('cy', pt.y);
          if (p < 1) requestAnimationFrame(frame); else { packet.style.opacity = 0; resolve(); }
        }
        requestAnimationFrame(frame);
      });
    }
    function countUp(ms) {
      return new Promise(function (resolve) {
        if (reduce) { scale.textContent = fmtKg(KG); return resolve(); }
        var t0 = null;
        function frame(ts) {
          if (t0 === null) t0 = ts;
          var p = Math.min(1, (ts - t0) / ms);
          var wobble = p < 1 ? Math.sin(p * 18) * 0.03 * (1 - p) : 0;
          scale.textContent = fmtKg(Math.max(0, KG * (1 - Math.pow(1 - p, 3)) + wobble));
          if (p < 1) requestAnimationFrame(frame); else resolve();
        }
        requestAnimationFrame(frame);
      });
    }
    async function play() {
      if (running) return; running = true; played = true;
      btn.disabled = true; btn.textContent = 'Reproduciendo…';
      line.setAttribute('opacity', '0'); led.setAttribute('fill', '#444'); scale.textContent = '0,000';
      setStep(0); await countUp(1100); await wait(300);
      await travel(wireA, 900);
      setStep(1); led.setAttribute('fill', '#F26A00'); await wait(900);
      setStep(2); await travel(wireB, 1000);
      setStep(3);
      lineKg.textContent = fmtKg(KG) + ' kg × ' + fmtArs(PRICE) + '/kg';
      lineTotal.textContent = fmtArs(KG * PRICE);
      line.setAttribute('opacity', '1');
      await wait(1400);
      finalState();
      btn.disabled = false; btn.textContent = 'Reproducir de nuevo'; running = false;
    }
    btn.addEventListener('click', play);
    if (reduce || !('IntersectionObserver' in window)) { finalState(); return; }
    var obs = new IntersectionObserver(function (en) {
      if (en[0].isIntersecting && !played) { play(); obs.disconnect(); }
    }, { threshold: 0.55 });
    obs.observe(root);
  })();

  /* ---------- 2. Sincronización: conteo vs entrada ---------- */
  (function sync() {
    var root = $('#sync'); if (!root) return;
    var modeBtns = $$('[data-mode]', root);
    var opWeb = $('#op-web'), opPos = $('#op-pos'), posNet = $('#pos-net');
    var stock = $('#srv-stock'), ver = $('#srv-ver'), log = $('#srv-log');
    var outNaive = $('#out-naive'), outGood = $('#out-good');
    var next = $('#sync-next'), dup = $('#sync-dup'), reset = $('#sync-reset'), status = $('#sync-status');
    var mode = 'conteo', step = 0;

    var S = {
      conteo: {
        pos: 'conteo = 200 · base v7', naive: '700', good: 'Stock en revisión: 500 o 200',
        msgs: [
          'Paso 0 de 3 · La caja está sin conexión y registra su conteo en una cola local.',
          'Paso 1 de 3 · La web registra un conteo de 500 sobre la versión v7. El servidor pasa a v8.',
          'Paso 2 de 3 · La caja recupera la conexión y envía su cola: un conteo de 200, también sobre v7.',
          'Paso 3 de 3 · Dos conteos sobre la misma versión no se suman: el servidor pide conciliar. Probá reenviar la operación.'
        ]
      },
      entrada: {
        pos: 'entrada +200 · base v7', naive: '700', good: '700 (500 contados + 200 recibidos)',
        msgs: [
          'Paso 0 de 3 · La caja está sin conexión y registra una entrada de 200 unidades en su cola.',
          'Paso 1 de 3 · La web registra un conteo de 500 sobre la versión v7. El servidor pasa a v8.',
          'Paso 2 de 3 · La caja recupera la conexión y envía la entrada de +200.',
          'Paso 3 de 3 · Una entrada real sí se suma al conteo: 700. Probá reenviar la operación.'
        ]
      }
    };
    function addLog(t) { var li = document.createElement('li'); li.textContent = t; log.appendChild(li); }
    function render() {
      var s = S[mode];
      opPos.textContent = s.pos;
      outNaive.textContent = step >= 3 ? s.naive : '…';
      outGood.textContent = step >= 3 ? s.good : '…';
      status.textContent = s.msgs[step];
      opPos.classList.toggle('on', step === 0 || step === 2);
      opPos.classList.toggle('sent', step >= 3);
      opWeb.classList.toggle('on', step === 1);
      opWeb.classList.toggle('sent', step >= 2);
      posNet.textContent = step >= 2 ? 'en línea' : 'sin conexión';
      posNet.classList.toggle('off', step < 2);
      next.disabled = step >= 3;
      dup.disabled = step < 3;
    }
    function doStep() {
      if (step >= 3) return;
      step++;
      if (step === 1) { stock.textContent = '500'; ver.textContent = 'versión v8'; addLog('web · conteo 500 (base v7) → aplicado, v8'); }
      if (step === 3) {
        if (mode === 'conteo') {
          stock.textContent = 'Stock en revisión'; stock.classList.add('review');
          ver.textContent = 'conflicto con v8 · requiere conciliación';
          addLog('caja · conteo 200 (base v7) → conflicto con v8');
        } else {
          stock.textContent = '700'; ver.textContent = 'versión v9';
          addLog('caja · entrada +200 (op #c1-0412) → aplicada, v9');
        }
      }
      render();
    }
    function doReset() {
      step = 0; log.innerHTML = ''; stock.textContent = '300'; stock.classList.remove('review'); ver.textContent = 'versión v7';
      render();
    }
    next.addEventListener('click', doStep);
    reset.addEventListener('click', doReset);
    dup.addEventListener('click', function () {
      addLog(mode === 'conteo' ? 'caja · reenvío del mismo conteo → ya registrado, sin cambios' : 'caja · reenvío op #c1-0412 → ya aplicada, se ignora');
      status.textContent = 'El reenvío tiene la misma identidad: el servidor lo reconoce y no vuelve a sumar.';
    });
    modeBtns.forEach(function (b) {
      b.addEventListener('click', function () {
        mode = b.getAttribute('data-mode');
        modeBtns.forEach(function (x) { x.setAttribute('aria-pressed', String(x === b)); });
        doReset();
      });
    });
    doReset();
  })();

  /* ---------- 3. Wazai: parcial vs confirmado ---------- */
  (function wazai() {
    var log = $('#wz-log'); if (!log) return;
    var play = $('#wz-play'), reset = $('#wz-reset');
    var token = 0, inView = true;
    var script = [
      { who: 'them', src: 'Thanks for joining. Can you walk me through the stock sync issue?', partial: 'Gracias por sumarte. ¿Podés contarme el', final: 'Gracias por sumarte. ¿Podés contarme el problema de sincronización del stock?' },
      { who: 'me', src: 'Sí. Dos conteos se estaban sumando como si fueran entradas de mercadería.', partial: 'Yes. Two counts were being added', final: 'Yes. Two counts were being added as if they were stock deliveries.' },
      { who: 'them', src: 'Got it. And how did you test it: offline sales, duplicates, two registers?', partial: 'Entiendo. ¿Y cómo lo probaste:', final: 'Entiendo. ¿Y cómo lo probaste: ventas sin conexión, duplicados, dos cajas?', late: { turn: 0, text: 'Gracias por sumarte. ¿Me contás el problema de sincronización del stock?' } }
    ];
    function el(tag, cls, txt) { var e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; }
    function turnNode(t) {
      var box = el('div', 'wz-turn ' + t.who);
      var who = el('div', 'wz-who', t.who === 'them' ? 'Interlocutor · inglés' : 'Vos · español');
      var st = el('span', 'st', 'provisional'); who.appendChild(st);
      var src = el('div', 'wz-src', t.src);
      var tr = el('div', 'wz-tr');
      box.appendChild(who); box.appendChild(src); box.appendChild(tr);
      return { box: box, st: st, tr: tr };
    }
    function setText(tr, confirmed, partial) {
      tr.textContent = '';
      if (confirmed) tr.appendChild(document.createTextNode(confirmed));
      if (partial) tr.appendChild(el('span', 'partial', (confirmed ? ' ' : '') + partial));
    }
    async function typeWords(tr, text, myToken) {
      var words = text.split(' '), out = '';
      for (var i = 0; i < words.length; i++) {
        if (myToken !== token) return false;
        out += (i ? ' ' : '') + words[i]; setText(tr, '', out); await wait(170);
      }
      return true;
    }
    function staticState() {
      log.innerHTML = '';
      script.forEach(function (t, i) {
        var n = turnNode(t); n.st.textContent = 'confirmado';
        setText(n.tr, i === 0 ? script[2].late.text : t.final);
        if (i === 0) n.box.appendChild(el('div', 'wz-late', 'Corrección tardía aplicada en su turno, sin mover la conversación.'));
        log.appendChild(n.box);
      });
    }
    async function run() {
      var my = ++token; log.innerHTML = ''; play.disabled = true; play.textContent = 'Reproduciendo…';
      var nodes = [];
      for (var i = 0; i < script.length; i++) {
        var t = script[i], n = turnNode(t); nodes.push(n); log.appendChild(n.box);
        if (!(await typeWords(n.tr, t.partial, my))) return;
        await wait(450); if (my !== token) return;
        setText(n.tr, t.final); n.st.textContent = 'confirmado';
        if (t.late) {
          await wait(700); if (my !== token) return;
          var target = nodes[t.late.turn];
          setText(target.tr, t.late.text);
          target.st.textContent = 'confirmado · actualizado';
          target.box.appendChild(el('div', 'wz-late', 'Llegó una respuesta tardía: se aplicó en su turno, sin mover la conversación.'));
        }
        await wait(700); if (my !== token) return;
      }
      play.disabled = false; play.textContent = 'Reproducir de nuevo';
    }
    play.addEventListener('click', function () { if (reduce) { staticState(); return; } run(); });
    reset.addEventListener('click', function () { token++; staticState(); play.disabled = false; play.textContent = 'Reproducir demo'; });
    staticState();
    // Pausa fuera de pantalla: si sale de vista, se corta y queda el estado final legible.
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (en) {
        inView = en[0].isIntersecting;
        if (!inView && play.disabled) { token++; staticState(); play.disabled = false; play.textContent = 'Reproducir demo'; }
      }).observe(log);
    }
  })();

  /* ---------- Formulario de contacto (backend existente + reCAPTCHA v2) ---------- */
  (function contact() {
    var form = $('#contacto-form'); if (!form) return;
    var statusEl = $('#contacto-status');
    var loaded = false;
    function loadCaptcha() {
      if (loaded) return; loaded = true;
      var s = document.createElement('script');
      s.src = 'https://www.google.com/recaptcha/api.js'; s.async = true; s.defer = true;
      document.head.appendChild(s);
    }
    if ('IntersectionObserver' in window) {
      var o = new IntersectionObserver(function (en) { if (en[0].isIntersecting) { loadCaptcha(); o.disconnect(); } }, { rootMargin: '600px' });
      o.observe(form);
    } else { loadCaptcha(); }
    form.addEventListener('focusin', loadCaptcha);

    form.addEventListener('submit', async function (e) {
      e.preventDefault();
      if (!form.checkValidity()) { statusEl.textContent = 'Completá nombre, un email válido y el mensaje.'; form.reportValidity(); return; }
      var fd = new FormData(form);
      var payload = Object.fromEntries(fd.entries());
      payload.captchaToken = fd.get('g-recaptcha-response');
      if (!payload.captchaToken) { statusEl.textContent = 'Marcá la casilla “No soy un robot”.'; return; }
      statusEl.textContent = 'Enviando…';
      try {
        var res = await fetch(window.JM_API_BASE + '/api/contact', {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload)
        });
        var data = await res.json();
        if (data.ok) {
          statusEl.textContent = 'Mensaje enviado. Te respondo pronto.';
          form.reset(); if (window.grecaptcha) window.grecaptcha.reset();
        } else {
          statusEl.textContent = 'No se pudo enviar: ' + (data.error || 'error desconocido') + '. Probá por email.';
        }
      } catch (err) {
        statusEl.textContent = 'Error de red. Escribime a julianmolinerisit@gmail.com.';
      }
    });
  })();
})();

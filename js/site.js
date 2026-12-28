/* Page behaviour. Everything degrades: without JS all text, engraved photos and links are simply there. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];
  const { Plate, sparks, calm } = window.Laser;
  const FONT = { strak: '600 {}px "General Sans"', breed: '800 {}px Panchang', sierlijk: 'italic 400 {}px Georgia, "Times New Roman", serif' };

  /* ---------- nav: hides while scrolling down, returns on any scroll up ---------- */
  const nav = $('.nav'), menu = $('.menu');
  let lastY = scrollY, queued = false;
  addEventListener('scroll', () => {
    if (queued) return; queued = true;
    requestAnimationFrame(() => {
      queued = false; const y = scrollY, d = y - lastY;
      if (Math.abs(d) < 6) return;
      nav.classList.toggle('up', d > 0 && y > 140 && !menu.open); lastY = y;
    });
  }, { passive: true });
  menu.addEventListener('toggle', () => document.body.classList.toggle('locked', menu.open));
  addEventListener('keydown', e => { if (e.key === 'Escape' && menu.open) { menu.open = false; $('summary', menu).focus(); } });
  document.addEventListener('click', e => { if (menu.open && !menu.contains(e.target)) menu.open = false; });

  const onSee = (els, fn, threshold = .35) => {
    const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.unobserve(e.target); fn(e.target); } }), { threshold });
    els.forEach(e => io.observe(e));
  };

  /* ---------- headings are cut in by a hot edge ---------- */
  onSee($$('.cut'), h => h.classList.add('lit'), .4);
  onSee($$('.groove'), g => g.classList.add('lit'), .3);

  /* ---------- product photos: blank until the laser passes ---------- */
  const pass = b => {
    if (calm || b.busy || b.closest('[inert]')) return;
    b.busy = true;
    const beam = $('.beam', b), blank = $('.blank', b), W = blank.clientWidth, H = blank.clientHeight;
    /* the sweep box is in % of the photo; object-fit:cover crops it, so map to % of the visible box */
    const nw = blank.naturalWidth, nh = blank.naturalHeight, k = Math.max(W / nw, H / nh), pos = getComputedStyle(blank).objectPosition.split(' ').map(v => parseFloat(v) / 100);
    const map = (v, n, box, o) => Math.max(0, Math.min(100, (v / 100 * n * k - (n * k - box) * o) / box * 100));
    const [y0, y1] = b.dataset.y.split(',').map(v => map(+v, nh, H, pos[1])), [a, z] = ['--a', '--b'].map(v => map(parseFloat(b.style.getPropertyValue(v)), nw, W, pos[0]));
    b.classList.add('on');
    const T = 1500 + (z - a) * 22, t0 = performance.now();
    beam.style.top = y0 - 2 + '%'; beam.style.height = y1 - y0 + 4 + '%';
    const step = t => {
      const p = Math.min(1, (t - t0) / T), x = a + (z - a) * p, y = y0 + Math.random() * (y1 - y0);
      blank.style.clipPath = `inset(0 0 0 ${x}%)`;
      beam.style.transform = `translateX(${W * x / 100}px)`; beam.style.setProperty('--s', H * (y - y0 + 2) / 100 + 'px');
      const r = b.getBoundingClientRect();
      if (r.bottom > 0 && r.top < innerHeight) sparks(r.left + r.width * x / 100, r.top + r.height * y / 100, 2, .8);
      if (p < 1) return requestAnimationFrame(step);
      blank.style.clipPath = 'inset(0 0 0 100%)'; b.classList.remove('on'); b.classList.add('done'); b.busy = false;
    };
    requestAnimationFrame(step);
  };
  const burns = $$('.burn');
  const ready = b => Promise.all($$('img', b).map(i => i.decode().catch(() => {})));
  onSee(burns, b => ready(b).then(() => pass(b)), .45);
  burns.forEach(b => (b.closest('a,figure,article') || b).addEventListener('pointerenter', () => { if (b.classList.contains('done')) pass(b); }));

  /* ---------- material tabs ---------- */
  $$('[data-tabs]').forEach(box => {
    const tabs = $$('[role=tab]', box), panes = $$('[role=tabpanel]', box);
    const go = (i, focus) => {
      tabs.forEach((t, k) => { t.setAttribute('aria-selected', k === i); t.tabIndex = k === i ? 0 : -1; panes[k].inert = k !== i; });
      if (focus) tabs[i].focus();
      const b = $('.burn', panes[i]); ready(b).then(() => pass(b));
    };
    tabs.forEach((t, i) => {
      t.addEventListener('click', () => go(i));
      t.addEventListener('keydown', e => { const d = { ArrowRight: 1, ArrowLeft: -1 }[e.key]; if (d) go((i + d + tabs.length) % tabs.length, true); });
    });
  });

  /* ---------- WebGL plates ---------- */
  const centred = (get, max = .8) => (g, w, h) => {
    const { text, font } = get(); if (!text) return;
    g.textAlign = 'center'; g.textBaseline = 'alphabetic';
    g.font = font.replace('{}', 100);
    const m = g.measureText(text), px = Math.min(100 * w * max / m.width, h * .46);
    g.font = font.replace('{}', px);
    const n = g.measureText(text);
    g.fillText(text, w / 2, h / 2 + (n.actualBoundingBoxAscent - n.actualBoundingBoxDescent) / 2);
  };
  /* a WebGL context costs a shader compile, so plates below the fold wait until they are close */
  const near = (els, fn) => { const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.unobserve(e.target); fn(e.target); } }), { rootMargin: '500px' }); els.forEach(e => io.observe(e)); };
  const boot = () => {
    const hero = $('[data-hero]');
    if (hero) {
      const cv = $('canvas', hero), words = $$('[data-engrave]', hero);
      const p = new Plate(cv, {
        head: $('.lhead', hero), heal: 8, speed: 4, park: [.79, .57],
        layout: (g, w, h, k) => {
          const o = cv.getBoundingClientRect(), rs = words.map(s => s.getBoundingClientRect());
          g.textAlign = 'left'; g.textBaseline = 'alphabetic';
          words.forEach((s, i) => {
            const c = getComputedStyle(s); g.font = `${c.fontWeight} ${parseFloat(c.fontSize) * k}px Panchang`;
            const m = g.measureText(s.textContent);
            g.fillText(s.textContent, (rs[i].left - o.left) * k, (rs[i].top - o.top) * k + (rs[i].height * k - m.fontBoundingBoxAscent - m.fontBoundingBoxDescent) / 2 + m.fontBoundingBoxAscent);
          });
          return rs[1].top > rs[0].top + 5 ? { rows: 2, split: ((rs[0].bottom + rs[1].top) / 2 - o.top) / o.height } : { rows: 1 };
        },
      });
      if (p.ok) { hero.classList.add('gl'); setTimeout(() => p.engrave(), 350); }
    }

    near($$('[data-studio]'), box => {
      const form = box.parentElement.querySelector('form'), inp = $('input[name=tekst]', form), val = n => $(`input[name=${n}]:checked`, form).value;
      const p = new Plate($('canvas', box), { head: $('.lhead', box), park: [.88, .7], speed: 2.8, layout: centred(() => ({ text: inp.value.trim(), font: FONT[val('letter')] })) });
      if (!p.ok) { box.classList.add('nogl'); return; }
      let t; const redo = (ms = 0) => { clearTimeout(t); t = setTimeout(() => { p.clear(); p.text(); p.engrave(); }, ms); };
      inp.addEventListener('input', () => redo(260));
      inp.addEventListener('focus', () => inp.select());
      form.addEventListener('change', e => { if (e.target.name === 'materiaal') p.setMaterial(e.target.value); if (e.target.type === 'radio') redo(); });
      $('[data-again]', form).addEventListener('click', () => redo());
      onSee([box], () => redo(), .5);
    });

    const nm = $('[data-name]');
    if (nm) {
      const inp = $('#naam'), p = new Plate($('canvas', nm), { speed: 1.5, layout: centred(() => ({ text: inp.value.trim().split(/\s+/)[0].slice(0, 16) || 'Hallo', font: FONT.breed }), .7) });
      if (p.ok) { let t; inp.addEventListener('input', () => { clearTimeout(t); t = setTimeout(() => { p.text(); p.engrave(); }, 350); }); setTimeout(() => p.engrave(), 500); } else nm.remove();
    }

    near($$('[data-foot]'), foot => {
      const cta = $('.fcta', foot);
      const p = new Plate($('canvas', foot), {
        heal: 8, speed: 3.2,
        layout: (g, w, h, k) => {
          g.font = '800 100px Panchang'; g.textAlign = 'center'; g.textBaseline = 'alphabetic';
          const px = 100 * w * .9 / g.measureText('FOVASTO').width; g.font = `800 ${px}px Panchang`;
          const top = cta ? cta.offsetHeight * k : 0, cap = g.measureText('F').actualBoundingBoxAscent;
          g.fillText('FOVASTO', w / 2, top + (h - top + cap) / 2);
        },
      });
      if (p.ok) onSee([foot], () => p.engrave(), .5); else foot.classList.add('nogl');
    });
  };
  /* the plates rasterise text, so the fonts have to be there first */
  Promise.all(['800 40px Panchang', '600 40px "General Sans"'].map(f => document.fonts.load(f, 'FOVASTO'))).then(boot, boot);

  /* ---------- contact ---------- */
  onSee($$('[data-map]'), m => m.classList.add('lit'), .3);
  const form = $('[data-form]');
  if (form) {
    const q = new URLSearchParams(location.search), msg = $('#bericht');
    if (q.get('tekst') && !msg.value) msg.value = `Ik wil graag laten graveren: "${q.get('tekst').slice(0, 40)}"` + (q.get('materiaal') ? `\nMateriaal: ${q.get('materiaal').slice(0, 20)}` : '') + (q.get('letter') ? `\nLetter: ${q.get('letter').slice(0, 20)}` : '') + '\nAantal: ';
    const say = { naam: 'Vul je naam in.', email: 'Vul een geldig e-mailadres in.', bericht: 'Vertel kort wat je zoekt.' };
    const test = f => { const bad = !f.checkValidity() || !f.value.trim(); f.setAttribute('aria-invalid', bad); $('#e-' + f.id).textContent = bad ? say[f.id] : ''; return !bad; };
    const req = $$('[required]', form), status = $('.status', form), send = $('button.btn', form);
    req.forEach(f => f.addEventListener('blur', () => { if (f.value || f.getAttribute('aria-invalid') === 'true') test(f); }));
    form.addEventListener('submit', async e => {
      e.preventDefault(); status.textContent = '';
      const bad = req.filter(f => !test(f)); if (bad.length) return bad[0].focus();
      if (!form.dataset.mail) { status.textContent = 'Dit formulier is nog niet gekoppeld. Je bericht is niet verzonden.'; return; }
      send.disabled = true; status.textContent = 'Je aanvraag wordt verzonden.';
      try {
        const body = new FormData(form); body.append('_subject', 'Nieuwe aanvraag via fovasto.nl');
        const r = await fetch('https://formsubmit.co/ajax/' + form.dataset.mail, { method: 'POST', headers: { Accept: 'application/json' }, body });
        const j = await r.json(); if (!r.ok || String(j.success) !== 'true') throw 0;
        location.href = form.dataset.thanks;
      } catch { status.textContent = 'Verzenden is niet gelukt. Je tekst staat er nog, probeer het straks opnieuw.'; send.disabled = false; }
    });
  }
})();

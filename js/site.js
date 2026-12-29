/* Page behaviour. Without JS all text, photos and links are simply there. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];

  /* ---------- nav: hides while scrolling down, returns on any scroll up ---------- */
  const nav = $('.nav'), menu = $('.menu');
  let lastY = scrollY, queued = false;
  const solid = () => nav.classList.toggle('on', scrollY > 24); solid();
  addEventListener('scroll', () => {
    if (queued) return; queued = true;
    requestAnimationFrame(() => {
      queued = false; const y = scrollY, d = y - lastY; solid();
      if (Math.abs(d) < 6) return;
      nav.classList.toggle('up', d > 0 && y > 140 && !menu.open); lastY = y;
    });
  }, { passive: true });
  menu.addEventListener('toggle', () => document.body.classList.toggle('locked', menu.open));
  addEventListener('keydown', e => { if (e.key === 'Escape' && menu.open) { menu.open = false; $('summary', menu).focus(); } });
  document.addEventListener('click', e => { if (menu.open && !menu.contains(e.target)) menu.open = false; });

  /* ---------- hero video: fades in over its poster, never plays for reduced motion, can be paused ---------- */
  const vid = $('video[data-auto]'), vbtn = $('.vbtn');
  if (vid && !matchMedia('(prefers-reduced-motion: reduce)').matches) {
    vid.addEventListener('playing', () => vid.classList.add('on'), { once: true });
    vid.play().then(() => { vbtn.hidden = false; }).catch(() => {});
    vbtn.addEventListener('click', () => {
      const p = !vid.paused; p ? vid.pause() : vid.play();
      vbtn.classList.toggle('paused', p); vbtn.setAttribute('aria-label', p ? 'Video afspelen' : 'Video pauzeren');
    });
  }

  /* ---------- rings around heading words draw once in view ---------- */
  const ring = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { e.target.classList.add('in'); ring.unobserve(e.target); } }), { threshold: 1 });
  $$('.hl').forEach(h => ring.observe(h));

  /* ---------- material card: one text in four materials ---------- */
  const sample = $('[data-sample]');
  if (sample) {
    const { tekst, letter } = sample.elements, list = $('.swatches', sample), outs = $$('[data-text]', sample);
    const fit = () => outs.forEach(o => {
      const w = o.parentElement.clientWidth * .8, h = o.parentElement.clientHeight * .55;
      o.style.fontSize = '100px'; o.style.fontSize = Math.min(100 * w / o.offsetWidth, 100 * h / o.offsetHeight, 84) + 'px';
    });
    const show = () => {
      const words = (tekst.value.trim() || 'Jouw naam').split(/\s+/);
      outs.forEach(o => o.replaceChildren(...words.flatMap((w, i) => i ? [document.createElement('br'), w] : [w])));
      sample.dataset.letter = letter.value; fit();
      list.classList.remove('engrave'); void list.offsetWidth; list.classList.add('engrave');  /* reflow restarts the pass */
    };
    let t; tekst.addEventListener('input', () => { clearTimeout(t); t = setTimeout(show, 350); }); letter.addEventListener('change', show);
    document.fonts.ready.then(fit); document.fonts.addEventListener('loadingdone', fit); addEventListener('resize', fit);
    new IntersectionObserver((es, io) => { if (es[0].isIntersecting) { io.disconnect(); show(); } }, { threshold: .3 }).observe(list);
  }

  /* ---------- contact ---------- */
  const form = $('[data-form]');
  if (form) {
    const q = new URLSearchParams(location.search), msg = $('#bericht');
    if (q.get('tekst') && !msg.value) msg.value = `Tekst: ${q.get('tekst').slice(0, 40)}\nLettertype: ${(q.get('letter') || '').slice(0, 20)}\nMateriaal: \nAantal: `;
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

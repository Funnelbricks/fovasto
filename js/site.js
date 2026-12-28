/* Page behaviour. Without JS all text, photos and links are simply there. */
(() => {
  const $ = (s, r = document) => r.querySelector(s), $$ = (s, r = document) => [...r.querySelectorAll(s)];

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

  /* ---------- text preview ---------- */
  const plate = $('[data-plate]');
  if (plate) {
    const bench = $('.bench'), out = $('[data-text]', plate), val = n => bench.elements[n].value;
    const fit = () => { out.style.fontSize = '100px'; out.style.fontSize = Math.min(100 * plate.clientWidth * .8 / out.offsetWidth, plate.clientHeight * .4) + 'px'; };
    const show = () => {
      out.textContent = val('tekst').trim() || 'Jouw naam';
      plate.className = `plate m-${val('materiaal')} l-${val('letter')}`; fit();
      void plate.offsetWidth; plate.classList.add('engrave');  /* reflow restarts the animation */
    };
    let t; bench.addEventListener('input', e => { clearTimeout(t); t = setTimeout(show, e.target.type === 'radio' ? 0 : 250); });
    document.fonts.ready.then(fit); document.fonts.addEventListener('loadingdone', fit); addEventListener('resize', fit);
  }

  /* ---------- contact ---------- */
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

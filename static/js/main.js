(function () {
  const $ = (s, e = document) => e.querySelector(s), $$ = (s, e = document) => [...e.querySelectorAll(s)];
  const rm = matchMedia('(prefers-reduced-motion:reduce)').matches, root = document.documentElement;
  const money = n => '₦' + n.toLocaleString('en-NG');

  // theme
  $('#th').onclick = () => {
    const dark = root.dataset.theme ? root.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme:dark)').matches;
    root.dataset.theme = dark ? 'light' : 'dark';
    try { localStorage.setItem('sk-theme', root.dataset.theme) } catch (e) { }
  };
  // mobile menu
  $('#bg').onclick = e => { const o = $('#menu').classList.toggle('open'); e.currentTarget.setAttribute('aria-expanded', o) };
  // toast + back to top
  const toast = $('#toast'); if (toast.classList.contains('s')) setTimeout(() => toast.classList.remove('s'), 4000);
  const tp = $('#tp'); addEventListener('scroll', () => tp.classList.toggle('v', scrollY > 600), { passive: true }); tp.onclick = () => scrollTo({ top: 0 });

  // home: typing code window, counters, quotes
  const code = $('#code');
  if (code && !rm) {
    const lines = code.innerHTML.split('\n'); code.innerHTML = ''; let i = 0;
    const t = setInterval(() => { if (i >= lines.length) return clearInterval(t); code.innerHTML += (i ? '\n' : '') + lines[i++] }, 550);
  }
  if (!rm) $$('[data-n]').forEach(el => {
    const n = +el.dataset.n; let s = null;
    const f = t => { s = s || t; const p = Math.min((t - s) / 1200, 1); el.textContent = Math.round(n * p).toLocaleString(); if (p < 1) requestAnimationFrame(f) };
    requestAnimationFrame(f);
  });
  const dataNode = $('#quotes-json-data');
  if (dataNode) {
    const Q = JSON.parse(dataNode.textContent);
    let k = 0, timer;
    if (Q.length) {
      const show = () => {
        $('#qt').textContent = '“' + Q[k][0] + '”';
        $('#qc').textContent = Q[k][1];
        $('#qd').innerHTML = Q.map((_, i) => `<button type="button" aria-label="Show testimonial ${i + 1}" ${i === k ? 'aria-current="true"' : ''}></button>`).join('');
        $$('#qd button').forEach((b, i) => b.onclick = () => { k = i; show(); restart() });
      };
      const move = step => { k = (k + step + Q.length) % Q.length; show() };
      const restart = () => { clearInterval(timer); if (!rm && Q.length > 1) timer = setInterval(() => move(1), 6500) };
      $('#quote-prev').onclick = () => { move(-1); restart() };
      $('#quote-next').onclick = () => { move(1); restart() };
      show(); restart();
      const slider = $('#testimonial-slider');
      slider.addEventListener('mouseenter', () => clearInterval(timer));
      slider.addEventListener('mouseleave', restart);
      slider.addEventListener('focusin', () => clearInterval(timer));
      slider.addEventListener('focusout', restart);
    }
  }

  // Lightweight reveal effects; no third-party animation library or scroll polling.
  if (!rm && 'IntersectionObserver' in window) {
    const revealItems = $$('.service-card, .purpose-list article, .value-grid article, .news-card, .testimonial-slider');
    revealItems.forEach(el => el.classList.add('reveal-ready'));
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.classList.add('is-visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: '0px 0px -35px 0px' });
    revealItems.forEach(el => observer.observe(el));
  }

  // price maths: same rule as the server (integer, rounded half up). The server is what actually charges.
  const FEES = $('#fee-data') ? JSON.parse($('#fee-data').textContent) : null;
  const calc = (fee, modePct, planPct) => { const t = Math.floor((fee * modePct * planPct + 5000) / 10000); return [t, planPct === 95 ? t : Math.floor((t + 1) / 2)] };

  // fees page calculator
  if (FEES && $('#fc')) {
    const u = () => {
      const fee = FEES[$('#fc').value], mp = +$('#fm').value, pp = +$('#fp').value, [t, due] = calc(fee, mp, pp);
      $('#ft').textContent = money(t);
      $('#fi').textContent = pp === 100 ? 'Pay ' + money(due) + ' now and ' + money(t - due) + ' at the midpoint.' : 'One payment. You save ' + money(Math.floor((fee * mp + 50) / 100) - t) + '.';
    };
    ['fc', 'fm', 'fp'].forEach(i => $('#' + i).onchange = u); u();
  }

  // enrol page: live price preview + start dates for the chosen course
  if (FEES && $('#id_course')) {
    const IN = $('#intake-data') ? JSON.parse($('#intake-data').textContent) : {};
    const price = () => {
      const id = $('#id_course').value; if (!id) { $('#pt').textContent = 'Choose a course'; $('#pn').textContent = '-'; return }
      const [t, due] = calc(FEES[id], $('#id_mode').value === 'Online' ? 90 : 100, $('#id_plan').value === 'full' ? 95 : 100);
      $('#pt').textContent = money(t); $('#pn').textContent = money(due);
    };
    const dates = () => {
      const sel = $('#id_intake'), cur = sel.value, list = IN[$('#id_course').value] || [];
      sel.innerHTML = ''; sel.add(new Option(list.length ? 'Select a start date' : 'Choose a course first', ''));
      list.forEach(i => sel.add(new Option(i.label, i.id, false, String(i.id) === cur)));
    };
    $('#id_course').onchange = () => { dates(); price() };
    ['id_mode', 'id_plan'].forEach(i => $('#' + i).onchange = price); dates(); price();
  }
})();

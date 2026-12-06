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
  const qd = $('#quotes-data');
  if (qd) {
    const Q = JSON.parse(qd.textContent); let k = 0;
    const show = () => {
      $('#qt').textContent = '“' + Q[k][0] + '”'; $('#qc').textContent = Q[k][1];
      $('#qd').innerHTML = Q.map((_, i) => `<button aria-label="Show story ${i + 1}" ${i === k ? 'aria-current="true"' : ''}></button>`).join('');
      $$('#qd button').forEach((b, i) => b.onclick = () => { k = i; show() });
    };
    show(); setInterval(() => { k = (k + 1) % Q.length; show() }, 6000);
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

/* ============================================================
   Postavitev galerije "Zgodba" (projektne strani)
   Pokončna fotka dobi veliko mesto, ob njej sta dve ležeči; stran se
   menja levo/desno, vmes so vrste ležečih. Fotke se nikoli ne obrežejo.
   Vklopi se samo, če je v galeriji vsaj ena pokončna fotka in imajo vse
   zapisano širino in višino. Sicer ostanejo stolpci iz style.css.
   Naložiti se mora PRED skripto za povečavo, da ta sledi vrstnemu redu.
   ============================================================ */
(() => {
  const gallery = document.getElementById('gallery');
  if (!gallery) return;

  const photos = Array.from(gallery.querySelectorAll('.gallery-item'), (el) => {
    const img = el.querySelector('img');
    return { el, r: img.getAttribute('width') / img.getAttribute('height') };
  });
  const isPortrait = (p) => p.r < 1;
  if (!photos.every((p) => p.r > 0 && isFinite(p.r)) || !photos.some(isPortrait)) return;

  // Slog je tu in ne v style.css, ker brskalniki style.css hranijo en dan.
  const style = document.createElement('style');
  style.textContent = `
    .gallery.story { column-count: auto; }
    .story-row { display: flex; }
    .story-stack { display: flex; flex-direction: column; flex: 1 1 0; min-width: 0; }
    .story .gallery-item { min-width: 0; margin: 0; }`;
  document.head.append(style);
  gallery.classList.add('story');

  const box = (className, gap, children) => {
    const el = document.createElement('div');
    el.className = className;
    el.style.gap = gap + 'px';
    el.append(...children);
    return el;
  };

  // Vrsta: širine so sorazmerne razmerju fotk, zato so višine enake.
  const row = (list, gap) => box('story-row', gap, list.map((p) => {
    p.el.style.flex = p.r + ' 1 0';
    return p.el;
  }));

  // Telefon: vrste, ki so čim bližje ciljni višini.
  function phoneRows(width, gap) {
    const target = width / 1.4;
    const cost = [0];
    const from = [];
    for (let end = 1; end <= photos.length; end++) {
      cost[end] = Infinity;
      let sum = 0;
      for (let start = end - 1; start >= 0 && end - start <= 4; start--) {
        sum += photos[start].r;
        const height = (width - gap * (end - start - 1)) / sum;
        const c = cost[start] + Math.log(height / target) ** 2;
        if (c < cost[end]) { cost[end] = c; from[end] = start; }
      }
    }
    const rows = [];
    for (let end = photos.length; end > 0; end = from[end]) {
      rows.unshift(row(photos.slice(from[end], end), gap));
    }
    return rows;
  }

  function storyRows(width, gap) {
    const queue = [...photos];
    const rows = [];
    let portraitRight = false;
    let three = true;
    const take = (test, count) => {
      const out = [];
      for (let i = 0; i < queue.length && out.length < count;) {
        if (test(queue[i])) out.push(...queue.splice(i, 1)); else i++;
      }
      return out;
    };
    while (queue.length) {
      const portraits = queue.filter(isPortrait).length;
      const landscapes = queue.length - portraits;
      if (queue.length === 4 && portraits === 1) { // brez osamljene fotke na koncu
        rows.push(row(queue.splice(0, 2), gap), row(queue.splice(0, 2), gap));
      } else if (queue.length >= 3 && queue.slice(0, 3).every(isPortrait)) {
        rows.push(row(queue.splice(0, 3), gap));
      } else if (queue.slice(0, 3).some(isPortrait) && landscapes > 1) {
        const [big] = take(isPortrait, 1);
        const pair = take((p) => !isPortrait(p), 2);
        const t = 1 / pair[0].r + 1 / pair[1].r;
        // Širina pokončne, pri kateri je enako visoka kot ležeči skupaj.
        const bigWidth = big.r * (gap + t * (width - gap)) / (1 + big.r * t);
        big.el.style.flex = `0 0 ${bigWidth}px`;
        pair.forEach((p) => { p.el.style.flex = 'none'; });
        const parts = [big.el, box('story-stack', gap, pair.map((p) => p.el))];
        rows.push(box('story-row', gap, portraitRight ? parts.reverse() : parts));
        portraitRight = !portraitRight;
      } else {
        const next = queue.findIndex(isPortrait);
        const run = next < 0 ? queue.length : next;
        let count;
        if (next < 0 && run <= 4) count = run === 4 ? 2 : run;
        else { count = Math.min(run, three ? 3 : 2); three = !three; }
        rows.push(row(queue.splice(0, Math.max(count, 1)), gap));
      }
    }
    return rows;
  }

  let lastWidth = 0;
  function layout() {
    const css = getComputedStyle(gallery);
    const width = gallery.clientWidth - parseFloat(css.paddingLeft) - parseFloat(css.paddingRight);
    if (!width || width === lastWidth) return;
    lastWidth = width;
    const phone = width < 640;
    const gap = phone ? 12 : 16;
    const rows = phone ? phoneRows(width, gap) : storyRows(width, gap);
    rows.forEach((r) => { r.style.marginBottom = gap + 'px'; });
    gallery.replaceChildren(...rows);
  }

  layout();
  window.addEventListener('resize', layout);
})();

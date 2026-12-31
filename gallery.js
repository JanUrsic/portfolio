/* ============================================================
   Postavitev galerije "Zgodba" (projektne strani)
   Pokončna fotka dobi veliko mesto, ob njej sta dve ležeči; stran se
   menja levo/desno, vmes so vrste ležečih. Fotke se nikoli ne obrežejo.
   Galerije s samimi ležečimi dobijo izmenično vrste po tri in dve.
   Vklopi se, če imajo vse fotke zapisano širino in višino. Sicer ostanejo
   stolpci iz style.css (v Safariju se tam kak stolpec začne 16 px nižje).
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
  if (!photos.length || !photos.every((p) => p.r > 0 && isFinite(p.r))) return;

  // Slog je tu, da postavitev in njena skripta vedno sodita skupaj.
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
  // Vrsta z eno samo fotko bi bila previsoka, zato jo maxHeight zoži in centrira.
  function row(list, gap, width = 0, maxHeight = Infinity) {
    const el = box('story-row', gap, list.map((p) => {
      p.el.style.flex = p.r + ' 1 0';
      return p.el;
    }));
    const sum = list.reduce((total, p) => total + p.r, 0);
    const gaps = gap * (list.length - 1);
    if ((width - gaps) / sum > maxHeight) {
      el.style.maxWidth = maxHeight * sum + gaps + 'px';
      el.style.marginInline = 'auto';
    }
    return el;
  }

  // Razdeli fotke v vrste, ki so čim bližje ciljni višini (telefon, konec galerije).
  function evenRows(list, width, gap, target, minCount = 1) {
    const cost = [0];
    const from = [];
    for (let end = 1; end <= list.length; end++) {
      cost[end] = Infinity;
      let sum = 0;
      for (let start = end - 1; start >= 0 && end - start <= 6; start--) {
        sum += list[start].r;
        if (end - start < minCount) continue;
        const height = (width - gap * (end - start - 1)) / sum;
        const c = cost[start] + Math.log(height / target) ** 2;
        if (c < cost[end]) { cost[end] = c; from[end] = start; }
      }
    }
    const rows = [];
    for (let end = list.length; end > 0; end = from[end]) {
      rows.unshift(row(list.slice(from[end], end), gap));
    }
    return rows;
  }

  function storyRows(width, gap) {
    const queue = [...photos];
    const rows = [];
    let portraitRight = false;
    let three = true;
    const wide = width > 1600;
    const maxHeight = width * (wide ? 0.51 : 0.76);
    const used = []; // fotke po vrstah
    const add = (list) => { used.push(list); rows.push(row(list, gap, width, maxHeight)); };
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
      // Konec galerije: brez osamljene fotke v zadnji vrsti.
      if (queue.length === 4 && portraits === 1) {
        add(queue.splice(0, 2));
        add(queue.splice(0, 2));
      } else if (queue.length === 4 && portraits > 1 && !(wide && portraits === 2)) {
        add(queue.splice(0));
      } else if (queue.length <= 3 && portraits && (wide || landscapes < 2)) {
        add(queue.splice(0));
      } else if (queue.length >= 3 && queue.slice(0, 3).every(isPortrait)) {
        add(queue.splice(0, 3));
      } else if (queue.slice(0, 3).some(isPortrait) && landscapes > 1) {
        // Ena navpična "enota" je pokončna fotka ali dve ležeči ena nad drugo.
        const units = [take(isPortrait, 1), take((p) => !isPortrait(p), 2)];
        if (wide) { // na širokem zaslonu še tretja enota, da blok ni višji od okna
          const left = queue.filter((p) => !isPortrait(p)).length;
          const canPortrait = left < queue.length;
          const canPair = left >= 2;
          let portrait = queue.slice(0, 3).some(isPortrait) || !canPair;
          if (queue.length === (portrait ? 2 : 3) && (portrait ? canPair : canPortrait)) portrait = !portrait;
          if (portrait && canPortrait) units.push(take(isPortrait, 1));
          else if (canPair) units.push(take((p) => !isPortrait(p), 2));
          else units.push(queue.splice(0, 1));
        }
        // Skupna višina h, pri kateri širine enot natanko zapolnijo vrsto:
        // enota ene fotke je široka r·h, enota dveh (h - razmik) / (1/r1 + 1/r2).
        let slope = 0;
        let offset = gap * (units.length - 1);
        const fit = units.map((u) => {
          const k = u.length === 1 ? u[0].r : 1 / (1 / u[0].r + 1 / u[1].r);
          slope += k;
          if (u.length === 2) offset -= gap * k;
          return k;
        });
        const height = (width - offset) / slope;
        const parts = units.map((u, n) => {
          const flex = `${fit[n] * (height - (u.length === 2 ? gap : 0))} 1 0`;
          if (u.length === 1) { u[0].el.style.flex = flex; return u[0].el; }
          u.forEach((p) => { p.el.style.flex = 'none'; });
          const stack = box('story-stack', gap, u.map((p) => p.el));
          stack.style.flex = flex;
          return stack;
        });
        used.push(units.flat());
        rows.push(box('story-row', gap, portraitRight ? parts.reverse() : parts));
        portraitRight = !portraitRight;
      } else if (queue.slice(0, 3).some(isPortrait)) { // skoraj same pokončne
        add(queue.splice(0, 3));
      } else {
        const next = queue.findIndex(isPortrait);
        const run = next < 0 ? queue.length : next;
        let count;
        if (next < 0 && run <= 4) count = run === 4 ? 2 : run;
        else { count = Math.min(run, three ? 3 : 2); three = !three; }
        add(queue.splice(0, Math.max(count, 1)));
      }
    }
    // Če zadnja ostane ena sama fotka, jo združimo s prejšnjo vrsto.
    if (used.length > 1 && used[used.length - 1].length === 1) {
      const tail = used.slice(-2).flat().sort((a, b) => photos.indexOf(a) - photos.indexOf(b));
      rows.splice(-2, 2, ...evenRows(tail, width, gap, width * 0.3, 2));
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
    const rows = phone ? evenRows(photos, width, gap, width / 1.4) : storyRows(width, gap);
    rows.forEach((r) => { r.style.marginBottom = gap + 'px'; });
    gallery.replaceChildren(...rows);
  }

  layout();
  window.addEventListener('resize', layout);
})();

/* ============================================================
   Skupna skripta podstrani (kategorije in galerije):
   meni, prikaz kartic, povečava fotk, naslednja galerija.
   Naslovnica in O meni imata svojo.
   Pri galerijah se naloži ZA gallery.js, da sledi vrstnemu redu.
   ============================================================ */
(() => {
  const $ = (id) => document.getElementById(id);

  // Manjše različice fotk dela Netlify (/.netlify/images). Če je ta kdaj ne da
  // (ali stran teče lokalno), se naloži izvirna fotka.
  const useOriginal = (img) => {
    if (!img.srcset) return;
    img.removeAttribute('srcset');
    img.removeAttribute('sizes');
  };
  addEventListener('error', (e) => { if (e.target instanceof HTMLImageElement) useOriginal(e.target); }, true);
  document.querySelectorAll('img[srcset]').forEach((img) => {
    if (img.complete && !img.naturalWidth && img.currentSrc) useOriginal(img);
  });

  // ---------- MENI NA TELEFONU ----------
  const hamburger = $('hamburger');
  const mobileMenu = $('mobileMenu');
  const setMenu = (open) => {
    mobileMenu.classList.toggle('open', open);
    hamburger.classList.toggle('open', open);
    hamburger.setAttribute('aria-expanded', open);
    document.body.style.overflow = open ? 'hidden' : '';
  };
  hamburger.addEventListener('click', () => setMenu(!mobileMenu.classList.contains('open')));
  mobileMenu.querySelectorAll('a').forEach((a) => a.addEventListener('click', () => setMenu(false)));

  const nav = $('nav');
  const onScroll = () => nav.classList.toggle('solid', scrollY > 40);
  addEventListener('scroll', onScroll, { passive: true });
  onScroll();

  // ---------- KARTICE SE POKAŽEJO OB DRSENJU ----------
  const obs = new IntersectionObserver((entries) => {
    entries.forEach((e) => {
      if (e.isIntersecting) { e.target.classList.add('in-view'); obs.unobserve(e.target); }
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -60px 0px' });
  document.querySelectorAll('.reveal').forEach((el) => obs.observe(el));

  // ---------- NASLEDNJA GALERIJA ----------
  // Prebere se s strani kategorije, zato vedno sledi vrstnemu redu kartic
  // in je ob novi galeriji ni treba nikjer vpisovati.
  const next = $('nextProject');
  if (next) {
    const load = async () => {
      const url = new URL('../', location.href);
      const page = new DOMParser().parseFromString(await (await fetch(url)).text(), 'text/html');
      const cards = [...page.querySelectorAll('.project-card')];
      const slug = location.pathname.split('/').filter((s) => s && s !== 'index.html').pop();
      const here = cards.findIndex((c) => c.getAttribute('href').replace(/\/(index\.html)?$/, '') === slug);
      const card = cards[(here + 1) % cards.length];
      if (!card || cards.length < 2) return;
      const from = card.querySelector('img');
      const img = next.querySelector('img');
      img.sizes = '(max-width: 1100px) 100vw, 50vw';
      if (from.srcset) img.srcset = from.srcset;
      img.src = new URL(from.getAttribute('src'), url);
      next.querySelector('.next-title').textContent = card.querySelector('.project-title').textContent;
      next.href = new URL(card.getAttribute('href'), url);
      next.hidden = false;
    };
    const near = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting)) { near.disconnect(); load().catch(() => {}); }
    }, { rootMargin: '1500px' });
    near.observe(next.parentElement);
  }

  // ---------- POVEČAVA FOTK ----------
  const lightbox = $('lightbox');
  if (!lightbox) return;
  const big = $('lightboxImg');
  const counter = $('lightboxCounter');
  const items = [...document.querySelectorAll('.gallery-item')];
  const behind = [...document.body.children].filter((el) => el !== lightbox && el.tagName !== 'SCRIPT');
  const isOpen = () => lightbox.classList.contains('open');
  let current = 0;

  const fill = (target, i) => {
    const img = items[(i + items.length) % items.length].querySelector('img');
    target.sizes = '100vw';
    if (img.srcset) target.srcset = img.srcset; else target.removeAttribute('srcset');
    target.src = img.dataset.full || img.src;
    return img;
  };
  function show(i) {
    current = (i + items.length) % items.length;
    big.alt = fill(big, current).alt;
    big.style.transform = '';
    counter.textContent = `${current + 1} / ${items.length}`;
    // sosednji fotki se naložita vnaprej, da listanje ne čaka
    fill(new Image(), current + 1);
    fill(new Image(), current - 1);
  }
  function open(i) {
    show(i);
    lightbox.classList.add('open');
    lightbox.setAttribute('aria-hidden', 'false');
    behind.forEach((el) => { el.inert = true; });
    document.body.style.overflow = 'hidden';
    $('lightboxClose').focus({ preventScroll: true });
    history.pushState({ fotka: true }, ''); // gumb nazaj zapre fotko, ne galerije
  }
  function hide() {
    lightbox.classList.remove('open');
    lightbox.setAttribute('aria-hidden', 'true');
    behind.forEach((el) => { el.inert = false; });
    document.body.style.overflow = '';
    items[current].focus({ preventScroll: true });
    items[current].scrollIntoView({ block: 'nearest', behavior: 'instant' });
  }
  const close = () => { if (history.state?.fotka) history.back(); else hide(); };
  addEventListener('popstate', () => { if (isOpen()) hide(); });
  // osvežitev strani ali »naprej« na zapis s fotko: fotka ni odprta, zato zapis počistimo
  if (history.state?.fotka) history.replaceState(null, '');

  items.forEach((item, i) => {
    item.tabIndex = 0;
    item.setAttribute('role', 'button');
    item.setAttribute('aria-label', 'Povečaj: ' + item.querySelector('img').alt);
    item.addEventListener('click', () => open(i));
    item.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); open(i); }
    });
  });
  $('lightboxClose').addEventListener('click', close);
  $('lightboxPrev').addEventListener('click', () => show(current - 1));
  $('lightboxNext').addEventListener('click', () => show(current + 1));
  lightbox.addEventListener('click', (e) => { if (e.target === lightbox || e.target === big) close(); });
  document.addEventListener('keydown', (e) => {
    if (!isOpen()) return;
    if (e.key === 'Escape') close();
    else if (e.key === 'ArrowRight') show(current + 1);
    else if (e.key === 'ArrowLeft') show(current - 1);
  });

  // Poteg s prstom: fotka sledi prstu, dovolj dolg poteg prelista.
  let start = null;
  let dx = 0;
  const release = () => { big.style.transition = ''; big.style.transform = ''; start = null; dx = 0; };
  lightbox.addEventListener('touchstart', (e) => {
    const zoomed = (window.visualViewport?.scale || 1) > 1.05;
    if (e.touches.length > 1 || zoomed) { release(); return; }
    start = { x: e.touches[0].clientX, y: e.touches[0].clientY, side: null };
    dx = 0;
  }, { passive: true });
  lightbox.addEventListener('touchmove', (e) => {
    if (!start || e.touches.length > 1) return;
    const x = e.touches[0].clientX - start.x;
    const y = e.touches[0].clientY - start.y;
    if (start.side === null && Math.hypot(x, y) > 8) start.side = Math.abs(x) > Math.abs(y);
    if (!start.side) return;
    dx = x;
    big.style.transition = 'none';
    big.style.transform = `translateX(${dx}px)`;
  }, { passive: true });
  lightbox.addEventListener('touchend', () => {
    if (!start) return;
    const step = Math.abs(dx) > 50 ? (dx < 0 ? 1 : -1) : 0;
    release();
    if (step) show(current + step);
  });
  lightbox.addEventListener('touchcancel', release);
})();

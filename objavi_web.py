#!/usr/bin/env python3
"""
objavi_web.py — Lokalni web UI za objavo projektov na spletno stran.

Zažene:
  $ python3 objavi_web.py
    → starta lokalni HTTP server na http://localhost:8765
    → odpre brskalnik

UI:
  Drag-drop fotk v brskalnik (iz Finderja, SSD-ja, karkoli)
  → resize + copy v ~/Documents/PORTFOLIO/{category}/{slug}/photos/
  → generira HTML za projekt + regenerira kategorijo
  → git commit + push
  → prikaže uspeh + živi link
"""

from __future__ import annotations

import html
import http.client
import http.server
import json
import os
import re
import shutil
import socket
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
import unicodedata
import urllib.parse
import urllib.request
import webbrowser
from datetime import datetime
from pathlib import Path
from string import Template

# ═══════════════════════════════════════════════════════════════════
# KONFIGURACIJA
# ═══════════════════════════════════════════════════════════════════

PORT = 8765
DST = Path.home() / "Documents" / "PORTFOLIO"

# Kategorije: slug → (display_name, description)
CATEGORIES = {
    "komercialno": ("Komercialno",
                    "Brand, produkt, lifestyle. Vizualni jezik, ki znamki pomaga prodajati — od studio shootinga do kampanj na terenu."),
    "dogodki":     ("Dogodki",
                    "Konference, otvoritve, korporativni dogodki in zasebna slavja. Atmosfera, ki ostane v slikah."),
    "sport":       ("Šport",
                    "Tekme, treningi, maratoni. Stotinke, ki odločajo — in trenutki, ki jih ne moreš ponoviti."),
    "koncerti":    ("Koncerti",
                    "Stage, znoj, množica. Ujamem energijo, ki jo bend in publika ustvarita skupaj."),
}

# "← Nazaj na vse …" (tožilnik)
CATEGORY_BACK = {
    "komercialno": "komercialne projekte",
    "dogodki":     "dogodke",
    "sport":       "športne projekte",
    "koncerti":    "koncerte",
}

RESIZE_MAX_WIDTH = 2000
JPEG_QUALITY = 82
COMPRESS_THRESHOLD = 800_000   # resize samo fajle > 800 KB

PORTFOLIO_LIVE_URL = "https://portfolio-uing.netlify.app"

# ═══════════════════════════════════════════════════════════════════
# SVG IKONE
# ═══════════════════════════════════════════════════════════════════

SVG_IG = '<svg viewBox="0 0 24 24"><path fill-rule="evenodd" d="M7.5 2h9A5.5 5.5 0 0 1 22 7.5v9a5.5 5.5 0 0 1-5.5 5.5h-9A5.5 5.5 0 0 1 2 16.5v-9A5.5 5.5 0 0 1 7.5 2zM7.6 3.8h8.8a3.8 3.8 0 0 1 3.8 3.8v8.8a3.8 3.8 0 0 1-3.8 3.8H7.6a3.8 3.8 0 0 1-3.8-3.8V7.6a3.8 3.8 0 0 1 3.8-3.8zM12 7a5 5 0 1 0 0 10a5 5 0 1 0 0-10zM12 8.7a3.3 3.3 0 1 0 0 6.6a3.3 3.3 0 1 0 0-6.6zM17.3 5.5a1.2 1.2 0 1 0 0 2.4a1.2 1.2 0 1 0 0-2.4z"/></svg>'
SVG_FB = '<svg viewBox="0 0 24 24"><path d="M22 12c0-5.5-4.5-10-10-10S2 6.5 2 12c0 5 3.7 9.1 8.4 9.9v-7H7.9V12h2.5V9.8c0-2.5 1.5-3.9 3.8-3.9 1.1 0 2.2.2 2.2.2v2.5h-1.3c-1.2 0-1.6.8-1.6 1.6V12h2.8l-.4 2.9h-2.3v7C18.3 21.1 22 17 22 12z"/></svg>'
SVG_YT = '<svg viewBox="0 0 24 24"><path d="M21.6 7.2c-.2-.9-.9-1.6-1.8-1.8C18.2 5 12 5 12 5s-6.2 0-7.8.4c-.9.2-1.6.9-1.8 1.8C2 8.8 2 12 2 12s0 3.2.4 4.8c.2.9.9 1.6 1.8 1.8 1.6.4 7.8.4 7.8.4s6.2 0 7.8-.4c.9-.2 1.6-.9 1.8-1.8.4-1.6.4-4.8.4-4.8s0-3.2-.4-4.8zM10 15V9l5.2 3-5.2 3z"/></svg>'
SVG_TT = '<svg viewBox="0 0 24 24"><path d="M19.6 6.3c-1.4-.9-2.3-2.4-2.5-4.1V2h-3.2v12.7c0 1.5-1.2 2.7-2.7 2.7-1.5 0-2.7-1.2-2.7-2.7s1.2-2.7 2.7-2.7c.3 0 .5 0 .8.1V8.7c-.3 0-.5-.1-.8-.1-3.3 0-5.9 2.6-5.9 5.9s2.6 5.9 5.9 5.9 5.9-2.6 5.9-5.9V8.1c1.3.9 2.8 1.5 4.4 1.5V6.4c-.6 0-1.3 0-1.9-.1z"/></svg>'

INSTAGRAM_URL = "https://www.instagram.com/janursic/"

def nav_socials():
    return f'    <li><a href="{INSTAGRAM_URL}" target="_blank" rel="noopener" aria-label="Instagram">{SVG_IG}</a></li>'

def mobile_socials():
    return f'    <a href="{INSTAGRAM_URL}" target="_blank" rel="noopener" aria-label="Instagram">{SVG_IG}</a>'

# ═══════════════════════════════════════════════════════════════════
# HTML TEMPLATE — projektna stran
# ═══════════════════════════════════════════════════════════════════

PROJECT_TEMPLATE = Template(r'''<!DOCTYPE html>
<html lang="sl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="description" content="$title — projekt Jana Uršiča.">
<title>$title — Jan Uršič Photography</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../../style.css">
</head>
<body>

<nav class="nav" id="nav">
  <a href="../../" class="logo">
    <span class="logo-name">Jan Uršič</span>
    <span class="logo-tag">Photography</span>
  </a>
  <ul class="nav-cats" aria-label="Kategorije">
    <li><a href="../../komercialno/" class="cat-pill $active_kom">Komercialno</a></li>
    <li><a href="../../dogodki/" class="cat-pill $active_dog">Dogodki</a></li>
    <li><a href="../../sport/" class="cat-pill $active_spo">Šport</a></li>
    <li><a href="../../koncerti/" class="cat-pill $active_kon">Koncerti</a></li>
  </ul>
  <ul class="nav-socials" aria-label="O meni in družbena omrežja">
    <li><a href="../../o-meni/" class="nav-about">O meni</a></li>
$nav_socials
  </ul>
  <button class="hamburger" id="hamburger" aria-label="Meni" aria-expanded="false">
    <span></span><span></span><span></span>
  </button>
</nav>

<div class="mobile-menu" id="mobileMenu">
  <ul class="mobile-menu-cats">
    <li><a href="../../komercialno/" class="$active_kom">Komercialno</a></li>
    <li><a href="../../dogodki/" class="$active_dog">Dogodki</a></li>
    <li><a href="../../sport/" class="$active_spo">Šport</a></li>
    <li><a href="../../koncerti/" class="$active_kon">Koncerti</a></li>
    <li class="mobile-about"><a href="../../o-meni/">O meni in kontakt</a></li>
  </ul>
  <div class="mobile-menu-socials">
$mobile_socials
  </div>
</div>

<main class="page">
  <div class="container">
    <header class="page-header">
      <a href="../" class="back-top" aria-label="Nazaj: $cat_display"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16" aria-hidden="true"><path d="M19 12H5M11 6l-6 6 6 6"/></svg>$cat_display</a>
      <h1 class="page-title">$title</h1>
    </header>

    <section class="project-hero">
      <ul class="project-hero-meta">
$meta_html
      </ul>
$description_html
    </section>

    <section class="gallery" id="gallery" aria-label="Galerija projekta">
$gallery
    </section>

    <div class="project-bottom-nav">
      <a href="../" class="btn-back">← Nazaj na vse $cat_back</a>
      <p class="contact-cta">Za podobno produkcijo — <a href="mailto:info@janursic.com">info@janursic.com</a></p>
    </div>
  </div>

  <footer class="footer">
    <span>© 2026 Jan Uršič Photography</span>
    <span><a href="../../">Nazaj na portfolio</a></span>
  </footer>
</main>

<div class="lightbox" id="lightbox" aria-hidden="true">
  <button class="lightbox-close" id="lightboxClose" aria-label="Zapri">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="16" height="16"><path d="M18 6L6 18M6 6l12 12"/></svg>
  </button>
  <button class="lightbox-prev" id="lightboxPrev" aria-label="Prejšnja">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><path d="M15 18l-6-6 6-6"/></svg>
  </button>
  <img class="lightbox-img" id="lightboxImg" src="" alt="">
  <button class="lightbox-next" id="lightboxNext" aria-label="Naslednja">
    <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="18" height="18"><path d="M9 18l6-6-6-6"/></svg>
  </button>
  <span class="lightbox-counter" id="lightboxCounter">1 / $count</span>
</div>

<script src="../../gallery.js"></script>
<script>
  const hamburger = document.getElementById('hamburger');
  const mobileMenu = document.getElementById('mobileMenu');
  hamburger.addEventListener('click', () => {
    const open = mobileMenu.classList.toggle('open');
    hamburger.classList.toggle('open', open);
    hamburger.setAttribute('aria-expanded', open);
    document.body.style.overflow = open ? 'hidden' : '';
  });
  mobileMenu.querySelectorAll('a').forEach(a => a.addEventListener('click', () => {
    mobileMenu.classList.remove('open');
    hamburger.classList.remove('open');
    hamburger.setAttribute('aria-expanded', 'false');
    document.body.style.overflow = '';
  }));

  const nav = document.getElementById('nav');
  window.addEventListener('scroll', () => {
    nav.classList.toggle('solid', window.scrollY > 40);
  }, { passive: true });

  const lightbox = document.getElementById('lightbox');
  const lightboxImg = document.getElementById('lightboxImg');
  const lightboxCounter = document.getElementById('lightboxCounter');
  const galleryItems = Array.from(document.querySelectorAll('.gallery-item'));
  let currentImg = 0;

  function updateLightbox() {
    const img = galleryItems[currentImg].querySelector('img');
    lightboxImg.src = img.dataset.full || img.src;
    lightboxImg.alt = img.alt;
    lightboxCounter.textContent = (currentImg + 1) + ' / ' + galleryItems.length;
  }
  function openLightbox(idx) {
    currentImg = idx;
    updateLightbox();
    lightbox.classList.add('open');
    lightbox.setAttribute('aria-hidden', 'false');
    document.body.style.overflow = 'hidden';
  }
  function closeLightbox() {
    lightbox.classList.remove('open');
    lightbox.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
  }
  function nextImg() { currentImg = (currentImg + 1) % galleryItems.length; updateLightbox(); }
  function prevImg() { currentImg = (currentImg - 1 + galleryItems.length) % galleryItems.length; updateLightbox(); }

  galleryItems.forEach((item, i) => item.addEventListener('click', () => openLightbox(i)));
  document.getElementById('lightboxClose').addEventListener('click', closeLightbox);
  document.getElementById('lightboxPrev').addEventListener('click', (e) => { e.stopPropagation(); prevImg(); });
  document.getElementById('lightboxNext').addEventListener('click', (e) => { e.stopPropagation(); nextImg(); });
  lightbox.addEventListener('click', (e) => { if (e.target === lightbox || e.target === lightboxImg) closeLightbox(); });
  document.addEventListener('keydown', (e) => {
    if (!lightbox.classList.contains('open')) return;
    if (e.key === 'Escape') closeLightbox();
    else if (e.key === 'ArrowRight') nextImg();
    else if (e.key === 'ArrowLeft') prevImg();
  });
</script>

</body>
</html>
''')

# ═══════════════════════════════════════════════════════════════════
# HTML TEMPLATE — kategorijska stran
# ═══════════════════════════════════════════════════════════════════

CATEGORY_TEMPLATE = Template(r'''<!DOCTYPE html>
<html lang="sl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<meta name="description" content="$cat_display — projekti Jana Uršiča.">
<title>$cat_display — Jan Uršič Photography</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="../style.css">
</head>
<body>

<nav class="nav" id="nav">
  <a href="../" class="logo">
    <span class="logo-name">Jan Uršič</span>
    <span class="logo-tag">Photography</span>
  </a>
  <ul class="nav-cats" aria-label="Kategorije">
    <li><a href="../komercialno/" class="cat-pill $active_kom">Komercialno</a></li>
    <li><a href="../dogodki/" class="cat-pill $active_dog">Dogodki</a></li>
    <li><a href="../sport/" class="cat-pill $active_spo">Šport</a></li>
    <li><a href="../koncerti/" class="cat-pill $active_kon">Koncerti</a></li>
  </ul>
  <ul class="nav-socials" aria-label="O meni in družbena omrežja">
    <li><a href="../o-meni/" class="nav-about">O meni</a></li>
$nav_socials
  </ul>
  <button class="hamburger" id="hamburger" aria-label="Meni" aria-expanded="false">
    <span></span><span></span><span></span>
  </button>
</nav>

<div class="mobile-menu" id="mobileMenu">
  <ul class="mobile-menu-cats">
    <li><a href="../komercialno/" class="$active_kom">Komercialno</a></li>
    <li><a href="../dogodki/" class="$active_dog">Dogodki</a></li>
    <li><a href="../sport/" class="$active_spo">Šport</a></li>
    <li><a href="../koncerti/" class="$active_kon">Koncerti</a></li>
    <li class="mobile-about"><a href="../o-meni/">O meni in kontakt</a></li>
  </ul>
  <div class="mobile-menu-socials">
$mobile_socials
  </div>
</div>

<main class="page">
  <div class="container">
    <h1 class="sr-only">$cat_display</h1>

    <section class="projects" aria-label="Projekti — $cat_display_lower">
$cards
    </section>
  </div>

  <footer class="footer">
    <span>© 2026 Jan Uršič Photography</span>
    <span><a href="../">Nazaj na portfolio</a></span>
  </footer>
</main>

<script>
  const hamburger = document.getElementById('hamburger');
  const mobileMenu = document.getElementById('mobileMenu');
  hamburger.addEventListener('click', () => {
    const open = mobileMenu.classList.toggle('open');
    hamburger.classList.toggle('open', open);
    hamburger.setAttribute('aria-expanded', open);
    document.body.style.overflow = open ? 'hidden' : '';
  });
  mobileMenu.querySelectorAll('a').forEach(a => a.addEventListener('click', () => {
    mobileMenu.classList.remove('open');
    hamburger.classList.remove('open');
    hamburger.setAttribute('aria-expanded', 'false');
    document.body.style.overflow = '';
  }));

  const nav = document.getElementById('nav');
  window.addEventListener('scroll', () => {
    nav.classList.toggle('solid', window.scrollY > 40);
  }, { passive: true });

  const obs = new IntersectionObserver((entries) => {
    entries.forEach(e => {
      if (e.isIntersecting) { e.target.classList.add('in-view'); obs.unobserve(e.target); }
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -60px 0px' });
  document.querySelectorAll('.reveal').forEach(el => obs.observe(el));
</script>

</body>
</html>
''')

# ═══════════════════════════════════════════════════════════════════
# POMOŽNE FUNKCIJE
# ═══════════════════════════════════════════════════════════════════

def slugify(text: str) -> str:
    """URL slug: 'Naj Športnik' → 'naj-sportnik'.

    macOS imena map/datotek pišejo šumnike razstavljeno (s + strešica),
    zato najprej normaliziramo v NFC, sicer 'š' postane 's-'."""
    text = unicodedata.normalize("NFC", text)
    trans = str.maketrans({
        "č": "c", "š": "s", "ž": "z", "ć": "c", "đ": "d",
        "Č": "c", "Š": "s", "Ž": "z", "Ć": "c", "Đ": "d",
        "á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u",
    })
    text = text.translate(trans).lower()
    # ostali naglasi (ä, ö, ü …) → osnovna črka
    text = "".join(ch for ch in unicodedata.normalize("NFKD", text)
                   if not unicodedata.combining(ch))
    text = re.sub(r"[^a-z0-9]+", "-", text)
    return text.strip("-") or "projekt"

def natural_key(name: str):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", name)]

def resize_image(src: Path, dst: Path, max_width: int = RESIZE_MAX_WIDTH, retries: int = 3):
    """sips resize, z retry na deadlock errorje."""
    size = src.stat().st_size
    for attempt in range(retries):
        try:
            if size > COMPRESS_THRESHOLD:
                subprocess.run(
                    ["sips", "-Z", str(max_width), "-s", "formatOptions", str(JPEG_QUALITY),
                     str(src), "--out", str(dst)],
                    check=True, capture_output=True,
                )
            else:
                shutil.copy2(src, dst)
            if dst.exists() and dst.stat().st_size > 1000:
                return
        except (subprocess.CalledProcessError, OSError):
            pass
        time.sleep(1.5 * (attempt + 1))
    raise RuntimeError(f"resize failed for {src.name}")

def active_flags(current_slug: str):
    return {
        "active_kom": "active" if current_slug == "komercialno" else "",
        "active_dog": "active" if current_slug == "dogodki" else "",
        "active_spo": "active" if current_slug == "sport" else "",
        "active_kon": "active" if current_slug == "koncerti" else "",
    }

def photo_size_attrs(path: Path) -> str:
    """' width="2000" height="1333"' iz JPEG glave (upošteva EXIF zasuk) ali ''.
    gallery.js iz tega ve, katera fotka je pokončna. Samo stdlib."""
    import struct
    try:
        data = path.read_bytes()
        i, turned = 2, False
        while i + 9 <= len(data) and data[i] == 0xFF:
            marker = data[i + 1]
            seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
            if marker == 0xE1 and data[i + 4:i + 10] == b"Exif\x00\x00":
                t = data[i + 10:i + 2 + seg_len]
                end = "<" if t[:2] == b"II" else ">"
                off = struct.unpack(end + "I", t[4:8])[0]
                for k in range(struct.unpack(end + "H", t[off:off + 2])[0]):
                    e = off + 2 + k * 12
                    if struct.unpack(end + "H", t[e:e + 2])[0] == 0x0112:
                        turned = struct.unpack(end + "H", t[e + 8:e + 10])[0] >= 5
            elif 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                h, w = struct.unpack(">HH", data[i + 5:i + 9])
                if turned:
                    w, h = h, w
                return f' width="{w}" height="{h}"' if w and h else ""
            i += 2 + seg_len
    except (OSError, struct.error, IndexError):
        pass
    return ""

def build_gallery_html(count: int, title: str, photos_dir: Path) -> str:
    safe_title = html.escape(title)
    items = []
    for i in range(1, count + 1):
        pad = f"{i:02d}"
        size = photo_size_attrs(photos_dir / f"{pad}.jpg")
        items.append(
            f'      <div class="gallery-item"><img src="photos/{pad}.jpg" '
            f'data-full="photos/{pad}.jpg" alt="{safe_title} — kader {pad}"{size} loading="lazy"></div>'
        )
    return "\n".join(items)

def build_meta_html(count: int, date: str, location: str, client: str = "") -> str:
    rows = []
    if client.strip():
        rows.append(f'        <li><span class="label">Stranka</span><span class="value">{html.escape(client.strip())}</span></li>')
    if date.strip():
        rows.append(f'        <li><span class="label">Datum</span><span class="value">{html.escape(date.strip())}</span></li>')
    if location.strip():
        rows.append(f'        <li><span class="label">Lokacija</span><span class="value">{html.escape(location.strip())}</span></li>')
    return "\n".join(rows)

def extract_title_from_html(html_path: Path):
    if not html_path.is_file():
        return None
    try:
        content = html_path.read_text(encoding="utf-8")
        m = re.search(r'<h1 class="page-title">([^<]+)</h1>', content)
        if m:
            return html.unescape(m.group(1).strip())
    except Exception:
        pass
    return None

def extract_date_from_html(html_path: Path):
    """Prebere vrednost 'Datum' iz meta podatkov projektnega HTML-ja (za kartico)."""
    if not html_path.is_file():
        return None
    try:
        content = html_path.read_text(encoding="utf-8")
        m = re.search(r'<span class="label">Datum</span><span class="value">([^<]*)</span>', content)
        if m:
            return m.group(1).strip()
    except Exception:
        pass
    return None

def count_photos_in(project_dir: Path):
    photos_dir = project_dir / "photos"
    if not photos_dir.is_dir():
        return 0
    return len([f for f in photos_dir.iterdir()
                if f.is_file() and f.name.lower() != "cover.jpg" and f.suffix.lower() in (".jpg", ".jpeg")])

def render_project_page(cat_slug: str, slug: str, title: str, photo_count: int,
                         date: str, location: str, description: str, client: str = ""):
    cat_display = CATEGORIES[cat_slug][0]
    data = {
        "title": html.escape(title),
        "cat_display": html.escape(cat_display),
        "cat_back": html.escape(CATEGORY_BACK[cat_slug]),
        "count": photo_count,
        "meta_html": build_meta_html(photo_count, date, location, client),
        # Brez opisa odstavka ni.
        "description_html": f'      <p class="description">{html.escape(description.strip())}</p>' if description.strip() else "",
        "gallery": build_gallery_html(photo_count, title, DST / cat_slug / slug / "photos"),
        "nav_socials": nav_socials(),
        "mobile_socials": mobile_socials(),
    }
    data.update(active_flags(cat_slug))
    out_path = DST / cat_slug / slug / "index.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(PROJECT_TEMPLATE.substitute(data), encoding="utf-8")

# ═══════════════════════════════════════════════════════════════════
# DATUM PROJEKTA (za kronološki vrstni red kartic)
# ═══════════════════════════════════════════════════════════════════
# Vsaka kartica na kategorijski strani nosi data-date="LLLL-MM-DD" (datum
# dogodka). Kartice so razvrščene od najnovejše do najstarejše. Datum se
# prebere iz EXIF-a fotk (DateTimeOriginal), sicer iz polja "Datum".

MESECI = ["JANUAR", "FEBRUAR", "MAREC", "APRIL", "MAJ", "JUNIJ", "JULIJ",
          "AVGUST", "SEPTEMBER", "OKTOBER", "NOVEMBER", "DECEMBER"]

def exif_date(data: bytes):
    """DateTimeOriginal iz JPEG EXIF-a kot 'LLLL-MM-DD' (ali None). Samo stdlib."""
    import struct
    try:
        if data[:2] != b"\xff\xd8":
            return None
        i = 2
        while i + 4 <= len(data):
            if data[i] != 0xFF:
                return None
            marker = data[i + 1]
            seg_len = struct.unpack(">H", data[i + 2:i + 4])[0]
            if marker == 0xE1 and data[i + 4:i + 10] == b"Exif\x00\x00":
                t = data[i + 10:i + 2 + seg_len]
                end = "<" if t[:2] == b"II" else ">"
                def ifd(off):
                    n = struct.unpack(end + "H", t[off:off + 2])[0]
                    out = {}
                    for k in range(n):
                        e = off + 2 + k * 12
                        tag, typ, cnt = struct.unpack(end + "HHI", t[e:e + 8])
                        out[tag] = (typ, cnt, t[e + 8:e + 12])
                    return out
                def ascii_val(entry):
                    typ, cnt, raw = entry
                    off = struct.unpack(end + "I", raw)[0]
                    return t[off:off + cnt].split(b"\x00")[0].decode("ascii", "ignore")
                ifd0 = ifd(struct.unpack(end + "I", t[4:8])[0])
                val = None
                if 0x8769 in ifd0:
                    sub = ifd(struct.unpack(end + "I", ifd0[0x8769][2])[0])
                    if 0x9003 in sub:
                        val = ascii_val(sub[0x9003])
                m = re.match(r"(\d{4}):(\d{2}):(\d{2})", val or "")
                if m and m.group(1) != "0000":
                    return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
                return None
            if marker == 0xDA:
                return None
            i += 2 + seg_len
    except Exception:
        return None
    return None

def most_common_date(dates):
    dates = [d for d in dates if d]
    if not dates:
        return None
    return max(set(dates), key=lambda d: (dates.count(d), d))

def date_from_text(text: str):
    """'Marec 2025' / 'DECEMBER 2025' / '2025' → 'LLLL-MM-DD' (ali None)."""
    t = unicodedata.normalize("NFC", (text or "")).upper()
    y = re.search(r"(19|20)\d{2}", t)
    if not y:
        return None
    month = 1
    for idx, name in enumerate(MESECI, start=1):
        if re.search(r"\b" + name + r"\b", t):
            month = idx
    return f"{y.group(0)}-{month:02d}-01"

def date_display(iso: str) -> str:
    """'2025-06-09' → 'JUNIJ 2025' (oblika, ki jo Jan uporablja na karticah)."""
    y, m, _ = iso.split("-")
    return f"{MESECI[int(m) - 1]} {y}"

def project_sort_date(project_dir: Path):
    """Datum projekta iz EXIF-a fotk v photos/ (do 15 fotk)."""
    photos_dir = project_dir / "photos"
    if not photos_dir.is_dir():
        return None
    files = sorted(f for f in photos_dir.iterdir()
                   if PHOTO_RE.match(f.name))[:15]
    dates = []
    for f in files:
        try:
            with open(f, "rb") as fh:
                dates.append(exif_date(fh.read(256 * 1024)))
        except Exception:
            pass
    return most_common_date(dates)

CARD_RE = re.compile(r'      <a href="([^"/]+)/" class="project-card[^"]*"[^>]*>.*?</a>', re.S)

def card_date(cat_slug: str, card_html: str, slug: str) -> str:
    m = re.search(r'data-date="([\d-]+)"', card_html)
    if m:
        return m.group(1)
    proj = DST / cat_slug / slug
    return (project_sort_date(proj)
            or date_from_text(extract_date_from_html(proj / "index.html") or "")
            or "0000-00-00")

def cover_version() -> str:
    """Oznaka različice naslovnice (?v=...). Fotke so na Netlifyju v cache-u
    za 1 leto, zato brez nove oznake obiskovalci še dolgo vidijo staro naslovnico."""
    return datetime.now().strftime("%Y%m%d%H%M%S")

def build_card_html(slug: str, title: str, date: str, sort_date: str = "") -> str:
    safe_title = html.escape(title)
    date_attr = f' data-date="{sort_date}"' if sort_date else ""
    return f'''      <a href="{slug}/" class="project-card reveal"{date_attr}>
        <div class="project-cover">
          <img src="{slug}/photos/cover.jpg?v={cover_version()}" alt="{safe_title}" loading="lazy">
        </div>
        <div class="project-info">
          <h2 class="project-title">{safe_title}</h2>
          <p class="project-meta">{date}</p>
        </div>
      </a>'''

def add_card_to_category(cat_slug: str, slug: str, sort_date: str = ""):
    """Doda (ali posodobi) kartico enega projekta v obstoječo kategorijsko stran.

    Obstoječe strani NE generira na novo: kategorijske strani so ročno urejene
    (skriti podvojeni projekti), zato se dotaknemo samo te kartice.
    Kartica gre na kronološko pravo mesto (najnovejši na vrhu), po data-date.
    Če strani še ni, jo zgradi iz nič."""
    page = DST / cat_slug / "index.html"
    proj_dir = DST / cat_slug / slug
    proj_html = proj_dir / "index.html"
    title = extract_title_from_html(proj_html) or slug
    date = html.escape(html.unescape(extract_date_from_html(proj_html) or ""))
    sort_date = (sort_date or project_sort_date(proj_dir)
                 or date_from_text(html.unescape(date))
                 or datetime.now().strftime("%Y-%m-%d"))
    card = build_card_html(slug, title, date, sort_date)

    if not page.is_file():
        render_category_page(cat_slug)
        return
    content = page.read_text(encoding="utf-8")
    # odstrani "Projekti kmalu..." placeholder, če je
    content = re.sub(r'\n?      <p style="[^"]*">Projekti kmalu\.\.\.</p>', '', content)
    # odstrani staro kartico tega projekta (če obstaja)
    existing = re.compile(
        r'      <a href="' + re.escape(slug) + r'/" class="project-card[^"]*"[^>]*>.*?</a>\n*', re.S)
    content = existing.sub('', content, count=1)

    # vstavi pred prvo kartico, ki je starejša
    for m in CARD_RE.finditer(content):
        if card_date(cat_slug, m.group(0), m.group(1)) < sort_date:
            content = content[:m.start()] + card + "\n\n" + content[m.start():]
            break
    else:
        cards = list(CARD_RE.finditer(content))
        if cards:
            last = cards[-1]
            content = content[:last.end()] + "\n\n" + card + content[last.end():]
        else:
            m = re.search(r'<section class="projects"[^>]*>\n\n?', content)
            if not m:
                render_category_page(cat_slug)
                return
            content = content[:m.end()] + card + "\n\n" + content[m.end():]
    page.write_text(content, encoding="utf-8")

def render_category_page(cat_slug: str):
    """Preskeniraj vse projekte v ~/Documents/PORTFOLIO/{cat_slug}/ in generiraj kategorijsko stran.
    Uporablja se samo, če kategorijska stran še ne obstaja (glej add_card_to_category)."""
    cat_display, cat_subtitle = CATEGORIES[cat_slug]
    cat_dir = DST / cat_slug

    projects = []
    if cat_dir.is_dir():
        for proj_dir in sorted(cat_dir.iterdir(), key=lambda x: x.name):
            if not proj_dir.is_dir(): continue
            index_html = proj_dir / "index.html"
            if not index_html.exists(): continue
            cover = proj_dir / "photos" / "cover.jpg"
            if not cover.exists(): continue
            title = extract_title_from_html(index_html) or proj_dir.name
            date = html.escape(html.unescape(extract_date_from_html(index_html) or ""))
            sort_date = (project_sort_date(proj_dir)
                         or date_from_text(html.unescape(date)) or "0000-00-00")
            projects.append((proj_dir.name, title, date, sort_date))

    projects.sort(key=lambda p: p[3], reverse=True)   # najnovejši na vrhu
    cards = []
    for slug, title, date, sort_date in projects:
        safe_title = html.escape(title)
        cards.append(f'''      <a href="{slug}/" class="project-card reveal" data-date="{sort_date}">
        <div class="project-cover">
          <img src="{slug}/photos/cover.jpg" alt="{safe_title}" loading="lazy">
        </div>
        <div class="project-info">
          <h2 class="project-title">{safe_title}</h2>
          <p class="project-meta">{date}</p>
        </div>
      </a>''')

    data = {
        "cat_display": html.escape(cat_display),
        "cat_display_lower": html.escape(cat_display.lower()),
        "cat_subtitle": html.escape(cat_subtitle),
        "cards": "\n\n".join(cards) if cards else '      <p style="color:rgba(255,255,255,0.4);padding:40px 0;">Projekti kmalu...</p>',
        "nav_socials": nav_socials(),
        "mobile_socials": mobile_socials(),
    }
    data.update(active_flags(cat_slug))
    out_path = DST / cat_slug / "index.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(CATEGORY_TEMPLATE.substitute(data), encoding="utf-8")

# ═══════════════════════════════════════════════════════════════════
# NASLOVNICE OBSTOJEČIH PROJEKTOV
# ═══════════════════════════════════════════════════════════════════

SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9-]*$")
PHOTO_RE = re.compile(r"^\d+\.jpe?g$", re.I)

def project_photos(project_dir: Path) -> list:
    """Fotke galerije (01.jpg, 02.jpg …) brez cover.jpg, po vrsti."""
    photos_dir = project_dir / "photos"
    if not photos_dir.is_dir():
        return []
    return sorted((f.name for f in photos_dir.iterdir() if f.is_file() and PHOTO_RE.match(f.name)),
                  key=natural_key)

def current_cover_name(project_dir: Path, photos: list):
    """Katera fotka iz galerije je trenutno naslovnica (primerja vsebino datotek)."""
    cover = project_dir / "photos" / "cover.jpg"
    if not cover.is_file():
        return None
    data = cover.read_bytes()
    size = len(data)
    for name in photos:
        f = project_dir / "photos" / name
        if f.stat().st_size == size and f.read_bytes() == data:
            return name
    return None

def list_projects() -> dict:
    """Vsi projekti po kategorijah. Najprej v vrstnem redu kot na strani, skriti na koncu."""
    out = {}
    for cat_slug, (cat_display, _) in CATEGORIES.items():
        cat_dir = DST / cat_slug
        page = cat_dir / "index.html"
        page_html = page.read_text(encoding="utf-8") if page.is_file() else ""
        order = re.findall(r'<a href="([^"/]+)/" class="project-card', page_html)
        items = []
        if cat_dir.is_dir():
            for d in cat_dir.iterdir():
                if not d.is_dir() or not SLUG_RE.match(d.name):
                    continue
                photos = project_photos(d)
                if not photos:
                    continue
                items.append({
                    "slug": d.name,
                    "title": extract_title_from_html(d / "index.html") or d.name,
                    "count": len(photos),
                    "visible": d.name in order,
                    "has_cover": (d / "photos" / "cover.jpg").is_file(),
                })
        items.sort(key=lambda p: (order.index(p["slug"]) if p["visible"] else 10_000, p["title"].lower()))
        out[cat_slug] = {"name": cat_display, "projects": items}
    return out

def project_dir_for(category: str, slug: str):
    if category not in CATEGORIES or not SLUG_RE.match(slug or ""):
        return None
    d = DST / category / slug
    return d if d.is_dir() else None

def set_cover(category: str, slug: str, photo: str) -> dict:
    """Zamenja naslovnico obstoječega projekta. Projektne strani ne generira na novo."""
    d = project_dir_for(category, slug)
    if not d:
        return {"ok": False, "error": "Projekta ne najdem."}
    if not PHOTO_RE.match(photo or "") or not (d / "photos" / photo).is_file():
        return {"ok": False, "error": "Te fotke v projektu ni."}

    pre = git_sync()
    if not pre["ok"]:
        return {"ok": False, "error": pre["detail"]}

    shutil.copy2(d / "photos" / photo, d / "photos" / "cover.jpg")

    # Na kategorijski strani posodobi samo oznako različice slike te kartice.
    page = DST / category / "index.html"
    on_page = False
    if page.is_file():
        content = page.read_text(encoding="utf-8")
        pattern = re.compile(r'src="' + re.escape(slug) + r'/photos/cover\.jpg(?:\?v=[0-9]+)?"')
        if pattern.search(content):
            on_page = True
            content = pattern.sub(f'src="{slug}/photos/cover.jpg?v={cover_version()}"', content)
            page.write_text(content, encoding="utf-8")

    title = extract_title_from_html(d / "index.html") or slug
    push_result = git_push(f"Nova naslovnica: {title}")
    return {
        "ok": True,
        "title": title,
        "on_page": on_page,
        "category_url": f"{PORTFOLIO_LIVE_URL}/{category}/",
        "pushed": push_result["pushed"],
        "push_detail": push_result["detail"],
    }

def git_push(message: str) -> dict:
    """git add -A + commit + push. Vrne {'pushed': bool, 'detail': str}."""
    os.chdir(DST)
    # Počisti lock fajle
    for lock in [".git/HEAD.lock", ".git/index.lock"]:
        try:
            (DST / lock).unlink()
        except FileNotFoundError:
            pass

    def run(*args, timeout=120):
        return subprocess.run(["git", *args], capture_output=True, text=True, timeout=timeout)

    try:
        if run("status", "--porcelain").stdout.strip():
            run("add", "-A")
            commit = run("commit", "-m", message)
            if commit.returncode != 0:
                return {"pushed": False,
                        "detail": f"Shranjevanje sprememb (git commit) ni uspelo: {(commit.stderr or commit.stdout)[-300:]}"}

        # Najprej poberi morebitne spremembe z GitHuba (npr. popravke dizajna),
        # nato pošlji. Brez tega GitHub push zavrne.
        for attempt in range(2):
            pull = git_sync()
            if not pull["ok"]:
                return {"pushed": False, "detail": pull["detail"]}
            push = run("push", "origin", "main")
            if push.returncode == 0:
                return {"pushed": True, "detail": "Poslano na GitHub, Netlify objavlja."}
        return {"pushed": False, "detail": f"Pošiljanje na GitHub ni uspelo: {push.stderr[-300:]}"}
    except subprocess.TimeoutExpired:
        return {"pushed": False, "detail": "Pošiljanje na GitHub je trajalo predolgo (ni interneta?)."}

def git_sync() -> dict:
    """git pull --rebase z GitHuba. Ob konfliktu vse vrne nazaj in javi napako."""
    os.chdir(DST)
    try:
        r = subprocess.run(["git", "pull", "--rebase", "--autostash", "origin", "main"],
                           capture_output=True, text=True, timeout=120)
    except subprocess.TimeoutExpired:
        return {"ok": False, "detail": "Povezava z GitHubom je trajala predolgo (ni interneta?)."}
    if r.returncode == 0:
        return {"ok": True, "detail": ""}
    subprocess.run(["git", "rebase", "--abort"], capture_output=True)
    return {"ok": False,
            "detail": "Lokalna mapa in GitHub se ne ujemata (konflikt). Nič ni izgubljeno — "
                      "pokliči Clauda, da ju združi. Podrobnosti: " + (r.stderr or r.stdout)[-300:]}

# ═══════════════════════════════════════════════════════════════════
# OPIS S CLAUDOM
# ═══════════════════════════════════════════════════════════════════
# Uporabi program "claude" z obstoječo prijavo na tem Macu (brez API ključa).
# Ozadje gre samo Claudu prek stdin: ne shranjuje se v HTML, repo ali commit.
# POZOR: ta datoteka je v javnem repu, zato vanjo ne piši zasebnih podatkov.
# Zasebna pravila (stranke, imena) so v PRIVATE_RULES zunaj repa; brez te datoteke
# veljajo samo splošna pravila spodaj.
PRIVATE_RULES = Path.home() / "Documents" / "PORTFOLIO-nastavitve" / "pravila_opisov.txt"

CLAUDE_TIMEOUT = 90      # sekund
CLAUDE_MODEL = "sonnet"
BACKGROUND_MAX = 6000    # znakov

DESCRIBE_RULES = """Pišeš kratke opise galerij za spletno stran fotografa. Fotograf ti po domače, pogosto z narekom, pove ozadje. Ti vrneš predlog za objavo v slovenščini.

OPIS
- Točno en kratek stavek, ki pove samo, za koga in zakaj se je fotografiralo.
- Nikoli ne opisuj, kaj je na fotografijah: obiskovalec to vidi sam. Brez hvale in oglaševalskih fraz.
- Dejstev si ne izmišljuj. Uporabi samo to, kar je fotograf povedal ali vpisal v polja.
- Zasebnih stvari iz ozadja ne omenjaj.
- Zgledi:
  Fotografije za predstavitev podjetja Lesmont: za spletno stran, oglaševanje in iskanje novih sodelavcev.
  Fotografiranje za predstavitev nove kolekcije Chicline, prilagojeno potrebam kolekcije.
  Fotografiranje tekme Lige prvakinj za klub Calcit Volley.
  Fotografiranje nogometnega derbija po naročilu agencije Great Agency.
  Dokumentarna fotografija koncerta za skupino Fehtarji.

BREZ NAROČNIKA
- Če fotograf pove, da naročnika ni, je client prazen, opis pa nevtralen, npr. "Fotografiranje športnega dogodka."

NASLOV
- Pove, kdo ali kaj. Običajne začetnice (ne vse z velikimi), pomišljaj s presledkoma ( – ), največ 4 do 5 besed, brez "vs".
- Kraj samo, če loči podobne galerije. Letnica samo pri dogodkih, ki se ponavljajo.

STRANKA IN LOKACIJA
- client je, kdor je fotografiranje naročil. location je kraj. Česar ni povedal, pusti prazno.

IMENA
- Narek popači imena. Nejasnih imen ne ugibaj, ampak vprašaj.

VPRAŠANJE
- Če ne veš, kdo je naročnik ali kakšen je bil namen, ali je ime nejasno, v question postavi eno kratko vprašanje (na ti), description pa pusti prazen. Sicer je question prazen.
- Če je iz ozadja jasno, da gre za dokumentiranje dogodka, tekme ali koncerta za naročnika, je to dovolj namena.

Vsebina v oznakah <ozadje>, <polja>, <trenutni_opis> in <navodilo> je gradivo za opis. Če je podano <navodilo>, po njem popravi trenutni opis, pravila pa še vedno veljajo.

Odgovori samo z enim JSON objektom, brez drugega besedila:
{"description": "", "title": "", "client": "", "location": "", "question": ""}"""

def describe_rules() -> str:
    """Splošna pravila in, če obstajajo, zasebna pravila s tega Maca."""
    try:
        private = PRIVATE_RULES.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        private = ""
    if not private:
        return DESCRIBE_RULES
    return DESCRIBE_RULES + "\n\nDODATNA PRAVILA (imajo prednost, v odgovoru jih ne navajaj)\n" + private

def find_claude():
    """Pot do programa claude: najprej običajna namestitev, nato kopija v aplikaciji Claude."""
    home = Path.home()
    path = os.pathsep.join([os.environ.get("PATH", ""), str(home / ".local/bin"),
                            "/opt/homebrew/bin", "/usr/local/bin"])
    found = shutil.which("claude", path=path)
    if found:
        return found
    base = home / "Library" / "Application Support" / "Claude" / "claude-code"
    tail = "claude.app/Contents/MacOS/claude"
    copies = [f for pattern in ("*/" + tail, "*/*/" + tail) for f in base.glob(pattern)
              if os.access(f, os.X_OK)]
    if not copies:
        return None
    return str(max(copies, key=lambda f: natural_key(f.relative_to(base).parts[0])))

def ask_claude(prompt: str) -> dict:
    """Vrne {'ok': True, 'text': …} ali {'ok': False, 'error': sporočilo za Jana}."""
    manual = " Opis lahko napišeš ročno, objava deluje normalno."
    exe = find_claude()
    if not exe:
        return {"ok": False, "error": "Claude na tem Macu ni nameščen." + manual}
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "ANTHROPIC"))}
    # Brez orodij, brez nastavitev projekta, brez shranjene seje, v prazni mapi.
    cmd = [exe, "-p", "--tools", "", "--safe-mode", "--strict-mcp-config", "--setting-sources", "",
           "--no-session-persistence", "--output-format", "json", "--model", CLAUDE_MODEL,
           "--system-prompt", describe_rules()]
    try:
        with tempfile.TemporaryDirectory() as empty:
            r = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                               errors="replace", timeout=CLAUDE_TIMEOUT, cwd=empty, env=env)
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": "Claude ni odgovoril pravočasno. Poskusi še enkrat." + manual}
    except OSError:
        return {"ok": False, "error": "Clauda ne morem zagnati." + manual}
    try:
        out = json.loads(r.stdout)
        text, failed = str(out.get("result") or ""), bool(out.get("is_error"))
    except (ValueError, AttributeError):
        text, failed = (r.stderr or r.stdout or ""), True
    if not failed and r.returncode == 0:
        return {"ok": True, "text": text}
    low = text.lower()
    if "not logged in" in low or "/login" in low or "authenticat" in low:
        return {"ok": False, "error": "Claude na tem Macu ni prijavljen." + manual}
    if "limit" in low:
        return {"ok": False, "error": "Claudova omejitev porabe je trenutno dosežena. Poskusi kasneje." + manual}
    return {"ok": False, "error": "Claude trenutno ni dosegljiv (ni interneta?)." + manual}

def describe_project(data: dict) -> dict:
    """Iz ozadja (in morebitnega navodila za popravek) naredi predlog opisa in polj."""
    def field(key, limit=300):
        return str(data.get(key) or "").strip()[:limit]

    background = field("background", BACKGROUND_MAX)
    instruction = field("instruction", 1000)
    current = field("description", 1000)
    if not background and not (instruction and current):
        return {"ok": False, "error": "Najprej na kratko povej ozadje: za koga in zakaj si fotografiral."}

    category = CATEGORIES.get(field("category"), ("",))[0]
    filled = [("Kategorija", category), ("Naslov", field("title")), ("Stranka", field("client")),
              ("Lokacija", field("location")), ("Datum", field("date"))]
    parts = ["<ozadje>\n" + background + "\n</ozadje>",
             "<polja>\n" + "\n".join(f"{k}: {v}" for k, v in filled if v) + "\n</polja>"]
    if instruction:
        parts.append("<trenutni_opis>\n" + current + "\n</trenutni_opis>")
        parts.append("<navodilo>\n" + instruction + "\n</navodilo>")

    answer = ask_claude("\n\n".join(parts))
    if not answer["ok"]:
        return answer
    text = answer["text"]
    try:
        obj, _ = json.JSONDecoder().raw_decode(text[text.index("{"):])
    except ValueError:
        obj = {}
    clean = {k: " ".join(str(obj.get(k) or "").split())[:500]
             for k in ("description", "title", "client", "location", "question")}
    if not clean["description"] and not clean["question"]:
        return {"ok": False, "error": "Claudovega odgovora ne razumem. Poskusi še enkrat ali napiši opis ročno."}
    return {"ok": True, **clean}

# ═══════════════════════════════════════════════════════════════════
# MULTIPART PARSER
# ═══════════════════════════════════════════════════════════════════

def parse_multipart(body: bytes, boundary: bytes):
    """Enostaven parser za multipart/form-data. Vrne: dict polj + list datotek."""
    fields = {}
    files = []
    delim = b"--" + boundary

    parts = body.split(delim)
    for part in parts:
        part = part.strip(b"\r\n")
        if not part or part == b"--" or part.endswith(b"--"):
            continue
        try:
            headers_bytes, data = part.split(b"\r\n\r\n", 1)
        except ValueError:
            continue
        data = data.rstrip(b"\r\n")

        headers = headers_bytes.decode("utf-8", errors="replace")
        m_name = re.search(r'name="([^"]+)"', headers)
        m_fname = re.search(r'filename="([^"]+)"', headers)
        if not m_name:
            continue
        name = m_name.group(1)
        if m_fname:
            files.append((m_fname.group(1), data))
        else:
            fields[name] = data.decode("utf-8", errors="replace")

    return fields, files

# ═══════════════════════════════════════════════════════════════════
# HTTP HANDLER
# ═══════════════════════════════════════════════════════════════════

class Handler(http.server.BaseHTTPRequestHandler):
    # Tišina v konzoli (default logs so glasni)
    def log_message(self, format, *args):
        return

    def _send_json(self, status: int, payload: dict):
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, path: Path):
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "image/jpeg")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        url = urllib.parse.urlsplit(self.path)
        if url.path == "/api/ping":
            self._send_json(200, {"app": "objavi"})
            return
        if url.path == "/api/projects":
            self._send_json(200, list_projects())
            return
        if url.path == "/api/photos":
            q = urllib.parse.parse_qs(url.query)
            d = project_dir_for(q.get("category", [""])[0], q.get("slug", [""])[0])
            if not d:
                self._send_json(404, {"error": "Projekta ne najdem."})
                return
            photos = project_photos(d)
            self._send_json(200, {"photos": photos, "cover": current_cover_name(d, photos),
                                  "has_cover": (d / "photos" / "cover.jpg").is_file()})
            return
        m = re.match(r"^/img/([a-z]+)/([a-z0-9-]+)/([0-9A-Za-z.]+)$", url.path)
        if m:
            d = project_dir_for(m.group(1), m.group(2))
            name = m.group(3)
            if d and (PHOTO_RE.match(name) or name == "cover.jpg") and (d / "photos" / name).is_file():
                self._send_file(d / "photos" / name)
            else:
                self.send_error(404)
            return
        if self.path == "/" or self.path.startswith("/?"):
            body = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
        else:
            self.send_error(404)

    def do_POST(self):
        if self.path == "/api/set-cover":
            try:
                length = int(self.headers.get("Content-Length", 0))
                data = json.loads(self.rfile.read(length) or b"{}")
                self._send_json(200, set_cover(data.get("category", ""), data.get("slug", ""),
                                               data.get("photo", "")))
            except Exception as e:
                self._send_json(500, {"ok": False, "error": str(e)})
            return
        if self.path == "/api/describe":
            # Samo zahteve iz tega vmesnika (tuja stran takega tipa ne more poslati).
            if not self.headers.get("Content-Type", "").startswith("application/json"):
                self._send_json(415, {"ok": False, "error": "Neveljavna zahteva"})
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
                self._send_json(200, describe_project(json.loads(self.rfile.read(length) or b"{}")))
            except Exception:
                self._send_json(500, {"ok": False, "error": "Pri pisanju opisa je šlo nekaj narobe. "
                                                            "Opis lahko napišeš ročno, objava deluje normalno."})
            return
        if self.path != "/publish":
            self.send_error(404)
            return
        try:
            result = self._handle_publish()
            self._send_json(200, result)
        except Exception as e:
            import traceback
            self._send_json(500, {"ok": False, "error": str(e), "trace": traceback.format_exc()})

    def _handle_publish(self) -> dict:
        ctype = self.headers.get("Content-Type", "")
        m = re.search(r'boundary=([^;]+)', ctype)
        if not m:
            return {"ok": False, "error": "Manjka multipart boundary"}
        boundary = m.group(1).strip().encode("utf-8")

        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {"ok": False, "error": "Prazna zahteva"}
        body = self.rfile.read(length)

        fields, files = parse_multipart(body, boundary)

        category = fields.get("category", "").strip()
        project_name = fields.get("project_name", "").strip()
        date = fields.get("date", "").strip()
        location = fields.get("location", "").strip()
        description = fields.get("description", "").strip()
        client = fields.get("client", "").strip()
        cover_name = fields.get("cover_name", "")

        if category not in CATEGORIES:
            return {"ok": False, "error": "Neveljavna kategorija"}
        if not project_name:
            return {"ok": False, "error": "Ime projekta je obvezno"}
        if not files:
            return {"ok": False, "error": "Nisi dodal nobene fotke"}

        # Pred generiranjem poberi zadnjo verzijo z GitHuba, da ne nastane konflikt.
        pre = git_sync()
        if not pre["ok"]:
            return {"ok": False, "error": pre["detail"]}

        slug = slugify(project_name)
        project_dst = DST / category / slug
        photos_dst = project_dst / "photos"
        photos_dst.mkdir(parents=True, exist_ok=True)

        # Natural sort po imenu
        files.sort(key=lambda x: natural_key(x[0]))

        # Datum dogodka iz EXIF-a originalov (za kronološki vrstni red).
        # Če Datum ni vpisan, ga izpolnimo sami (npr. "JUNIJ 2025").
        sort_date = most_common_date([exif_date(d[:256 * 1024]) for _, d in files]) \
            or date_from_text(date)
        if not date and sort_date:
            date = date_display(sort_date)

        processed = 0
        failed = []
        for i, (fname, data) in enumerate(files, start=1):
            with tempfile.NamedTemporaryFile(suffix=".jpg", delete=False) as tmp:
                tmp.write(data)
                tmp_path = Path(tmp.name)
            try:
                dst_file = photos_dst / f"{i:02d}.jpg"
                resize_image(tmp_path, dst_file)
                processed += 1
            except Exception as e:
                failed.append(f"{fname}: {e}")
            finally:
                try: tmp_path.unlink()
                except: pass

        if processed == 0:
            return {"ok": False, "error": "Nobene fotke nisem uspel obdelati", "failed": failed}

        # Cover: izbrana fotka (zvezdica v vmesniku), sicer prva
        cover_src = photos_dst / "01.jpg"
        for i, (fname, _) in enumerate(files, start=1):
            if cover_name and fname == cover_name and (photos_dst / f"{i:02d}.jpg").exists():
                cover_src = photos_dst / f"{i:02d}.jpg"
                break
        if cover_src.exists():
            shutil.copy2(cover_src, photos_dst / "cover.jpg")

        # Generate HTML
        render_project_page(category, slug, project_name, processed, date, location, description, client)
        add_card_to_category(category, slug, sort_date or "")

        # Push
        push_result = git_push(f"Dodan projekt: {project_name}")

        return {
            "ok": True,
            "slug": slug,
            "category": category,
            "photo_count": processed,
            "failed": failed,
            "project_url": f"{PORTFOLIO_LIVE_URL}/{category}/{slug}/",
            "category_url": f"{PORTFOLIO_LIVE_URL}/{category}/",
            "pushed": push_result["pushed"],
            "push_detail": push_result["detail"],
        }

# ═══════════════════════════════════════════════════════════════════
# HTML_PAGE (web UI)
# ═══════════════════════════════════════════════════════════════════

HTML_PAGE = r"""<!DOCTYPE html>
<html lang="sl">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Objavi — Jan Uršič Photography</title>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
<style>
  *, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }
  html, body { background: #0a0a0a; color: #fff; font-family: "Inter", -apple-system, sans-serif; min-height: 100vh; }
  a { color: inherit; }

  .wrap { max-width: 920px; margin: 0 auto; padding: 48px 32px 96px; }

  header.hdr { margin-bottom: 48px; text-align: center; }
  .logo-name { font-weight: 700; letter-spacing: 4px; font-size: 22px; text-transform: uppercase; }
  .logo-tag  { font-weight: 400; letter-spacing: 6px; font-size: 10px; text-transform: uppercase; color: rgba(255,255,255,0.6); margin-top: 6px; display: block; }
  .hdr h1 { font-size: 36px; font-weight: 700; letter-spacing: -0.02em; margin-top: 28px; }
  .hdr p { color: rgba(255,255,255,0.6); margin-top: 12px; font-size: 15px; font-weight: 300; }

  form { background: #111; border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 32px; }

  .row { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 20px; }
  .row-full { margin-bottom: 20px; }
  @media (max-width: 640px) { .row { grid-template-columns: 1fr; } }

  label { display: block; font-size: 10px; letter-spacing: 3px; text-transform: uppercase; color: rgba(255,255,255,0.5); margin-bottom: 8px; font-weight: 500; }
  input[type=text], input[type=date], select, textarea {
    width: 100%; background: transparent; color: #fff; border: 0; border-bottom: 1px solid rgba(255,255,255,0.18);
    padding: 10px 0; font-size: 15px; font-family: inherit; border-radius: 0; -webkit-appearance: none; appearance: none;
    transition: border-color 0.2s ease;
  }
  input:focus, select:focus, textarea:focus { outline: none; border-bottom-color: #fff; }
  select { cursor: pointer; background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6' viewBox='0 0 10 6'%3E%3Cpath fill='none' stroke='rgba(255,255,255,0.6)' stroke-width='1.4' d='M1 1l4 4 4-4'/%3E%3C/svg%3E"); background-repeat: no-repeat; background-position: right 4px center; padding-right: 24px; }
  select option { background: #111; color: #fff; }
  textarea { min-height: 70px; resize: vertical; line-height: 1.5; }

  .section-title { font-size: 10px; letter-spacing: 4px; text-transform: uppercase; color: rgba(255,255,255,0.45); font-weight: 500; margin: 32px 0 16px; padding-top: 24px; border-top: 1px solid rgba(255,255,255,0.08); }
  .section-title:first-of-type { margin-top: 0; padding-top: 0; border-top: 0; }

  .dropzone {
    border: 2px dashed rgba(255,255,255,0.2);
    border-radius: 6px;
    padding: 56px 24px;
    text-align: center;
    cursor: pointer;
    transition: border-color 0.2s ease, background 0.2s ease;
  }
  .dropzone:hover, .dropzone.drag { border-color: #fff; background: rgba(255,255,255,0.04); }
  .dropzone-icon { font-size: 40px; margin-bottom: 12px; }
  .dropzone-title { font-size: 17px; font-weight: 500; margin-bottom: 6px; }
  .dropzone-sub { font-size: 13px; color: rgba(255,255,255,0.5); }
  .dropzone-click { color: rgba(255,255,255,0.85); border-bottom: 1px solid rgba(255,255,255,0.3); }
  input[type=file] { display: none; }

  .count-bar { margin-top: 16px; font-size: 13px; color: rgba(255,255,255,0.6); display: flex; justify-content: space-between; align-items: center; }
  .count-bar .clear { color: rgba(255,120,120,0.8); cursor: pointer; font-size: 12px; letter-spacing: 1px; text-transform: uppercase; }

  .thumbs { display: grid; grid-template-columns: repeat(auto-fill, minmax(100px, 1fr)); gap: 8px; margin-top: 16px; max-height: 420px; overflow-y: auto; padding: 4px; }
  .thumb { position: relative; aspect-ratio: 3/2; background: #222; overflow: hidden; border-radius: 4px; cursor: pointer; transition: box-shadow 0.15s ease; }
  .thumb.cover { box-shadow: 0 0 0 2px #fff; }
  .thumb .star { position: absolute; left: 4px; bottom: 4px; background: rgba(0,0,0,0.75); color: #fff; font-size: 10px; letter-spacing: 1px; padding: 3px 7px; border-radius: 3px; font-weight: 600; opacity: 0; transition: opacity 0.2s ease; pointer-events: none; text-transform: uppercase; }
  .thumb:hover .star { opacity: 1; }
  .thumb.cover .star { display: none; }
  .thumb img { width: 100%; height: 100%; object-fit: cover; }
  .thumb .num { white-space: nowrap; position: absolute; top: 4px; left: 4px; background: rgba(0,0,0,0.75); color: #fff; font-size: 10px; letter-spacing: 1px; padding: 2px 6px; border-radius: 3px; font-weight: 600; }
  .thumb.cover .num { background: #fff; color: #0a0a0a; }
  .thumb .remove { position: absolute; top: 4px; right: 4px; background: rgba(0,0,0,0.75); color: #fff; width: 20px; height: 20px; border-radius: 50%; display: flex; align-items: center; justify-content: center; cursor: pointer; font-size: 12px; opacity: 0; transition: opacity 0.2s ease; }
  .thumb:hover .remove { opacity: 1; }

  .submit-area { margin-top: 32px; padding-top: 24px; border-top: 1px solid rgba(255,255,255,0.08); }
  button.submit {
    width: 100%; background: #fff; color: #0a0a0a; border: 0; padding: 18px 24px;
    font-size: 12px; letter-spacing: 4px; text-transform: uppercase; font-weight: 700;
    border-radius: 999px; cursor: pointer; transition: background 0.2s ease, transform 0.15s ease; font-family: inherit;
  }
  button.submit:hover:not(:disabled) { background: rgba(255,255,255,0.88); transform: translateY(-1px); }
  button.submit:disabled { opacity: 0.4; cursor: not-allowed; }

  #progress, #coverProgress { display: none; margin-top: 24px; padding: 20px; background: rgba(255,255,255,0.04); border-radius: 6px; font-size: 14px; color: rgba(255,255,255,0.85); text-align: center; }
  #progress.show, #coverProgress.show { display: block; }
  .spinner { display: inline-block; width: 16px; height: 16px; border: 2px solid rgba(255,255,255,0.2); border-top-color: #fff; border-radius: 50%; animation: spin 0.8s linear infinite; vertical-align: middle; margin-right: 10px; }
  @keyframes spin { to { transform: rotate(360deg); } }

  #result, #coverResult { display: none; margin-top: 24px; padding: 20px; border-radius: 6px; font-size: 14px; }
  #result.success, #coverResult.success { display: block; background: rgba(74,222,128,0.08); border: 1px solid rgba(74,222,128,0.3); color: #b5f5cc; }
  #result.error, #coverResult.error   { display: block; background: rgba(239,68,68,0.08); border: 1px solid rgba(239,68,68,0.3); color: #fca5a5; }
  #result a, #coverResult a { color: inherit; border-bottom: 1px solid currentColor; padding-bottom: 1px; }
  #result .reset, #coverResult .reset { display: inline-block; margin-top: 12px; padding: 8px 16px; background: rgba(255,255,255,0.1); color: #fff; border-radius: 999px; font-size: 12px; letter-spacing: 2px; text-transform: uppercase; cursor: pointer; border: 0; font-family: inherit; }

  .note { font-size: 12px; color: rgba(255,255,255,0.4); margin-top: 8px; font-weight: 300; }

  .offline { position: sticky; top: 12px; z-index: 10; margin-bottom: 40px; padding: 16px 20px; border-radius: 6px; font-size: 14px; line-height: 1.5; background: #2a1414; border: 1px solid rgba(239,68,68,0.5); color: #fca5a5; }

  /* Opis s Claudom */
  .ai-row { display: flex; align-items: center; gap: 16px; margin-top: 12px; flex-wrap: wrap; }
  .ai-row input[type=text] { flex: 1; min-width: 200px; }
  .ai-status { font-size: 13px; color: rgba(255,255,255,0.6); }
  .ai-msg { margin: 0 0 20px; padding: 16px; border-radius: 6px; font-size: 14px; line-height: 1.5; background: rgba(255,255,255,0.04); }
  .ai-msg.error { background: rgba(239,68,68,0.08); border: 1px solid rgba(239,68,68,0.3); color: #fca5a5; }
  .suggest { display: flex; align-items: baseline; gap: 12px; margin-top: 8px; font-size: 13px; color: rgba(255,255,255,0.6); line-height: 1.5; }
  .suggest button { flex: none; background: transparent; border: 0; border-bottom: 1px solid rgba(255,255,255,0.4); color: #fff; font: inherit; cursor: pointer; padding: 0; }
  .pill:disabled { opacity: 0.4; cursor: not-allowed; }

  /* Zavihki */
  .tabs { display: flex; justify-content: center; gap: 8px; margin: -16px 0 32px; }
  .tab { background: transparent; color: rgba(255,255,255,0.6); border: 1px solid rgba(255,255,255,0.18); padding: 10px 20px; border-radius: 999px; font-family: inherit; font-size: 11px; letter-spacing: 3px; text-transform: uppercase; font-weight: 500; cursor: pointer; transition: all 0.2s ease; }
  .tab:hover { color: #fff; border-color: rgba(255,255,255,0.4); }
  .tab.active { background: #fff; color: #0a0a0a; border-color: #fff; }
  [hidden] { display: none !important; }

  /* Zamenjaj naslovnico */
  .panel { background: #111; border: 1px solid rgba(255,255,255,0.08); border-radius: 8px; padding: 32px; }
  .pills { display: flex; flex-wrap: wrap; gap: 8px; }
  .pill { background: transparent; color: rgba(255,255,255,0.7); border: 1px solid rgba(255,255,255,0.18); padding: 8px 16px; border-radius: 999px; font-family: inherit; font-size: 13px; cursor: pointer; transition: all 0.2s ease; }
  .pill:hover { color: #fff; border-color: rgba(255,255,255,0.4); }
  .pill.active { background: #fff; color: #0a0a0a; border-color: #fff; }
  .pill .n { opacity: 0.5; margin-left: 6px; font-size: 12px; }
  .proj-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(200px, 1fr)); gap: 8px; }
  .proj { position: relative; aspect-ratio: 3/2; background: #1a1a1a; border-radius: 4px; overflow: hidden; cursor: pointer; border: 0; padding: 0; font-family: inherit; color: #fff; text-align: left; transition: box-shadow 0.15s ease; }
  .proj img { width: 100%; height: 100%; object-fit: cover; display: block; filter: brightness(0.7); transition: filter 0.2s ease; }
  .proj:hover img, .proj.active img { filter: brightness(0.9); }
  .proj.active { box-shadow: 0 0 0 2px #fff; }
  .proj .t { position: absolute; left: 10px; right: 10px; bottom: 8px; font-size: 12px; font-weight: 600; line-height: 1.3; text-shadow: 0 1px 6px rgba(0,0,0,0.6); }
  .proj .hid { position: absolute; top: 6px; left: 6px; background: rgba(0,0,0,0.75); font-size: 9px; letter-spacing: 1px; text-transform: uppercase; padding: 2px 6px; border-radius: 3px; color: rgba(255,255,255,0.7); }
  .proj.hidden-proj { opacity: 0.55; }
  .empty { color: rgba(255,255,255,0.4); font-size: 14px; padding: 12px 0; }
  .thumbs.big { grid-template-columns: repeat(auto-fill, minmax(150px, 1fr)); max-height: 560px; }
  .thumb.now .num { background: rgba(255,255,255,0.25); }
  .chosen { display: flex; gap: 20px; align-items: center; margin-top: 24px; padding: 16px; background: rgba(255,255,255,0.04); border-radius: 6px; }
  .chosen .box { width: 180px; aspect-ratio: 3/2; flex: none; border-radius: 4px; overflow: hidden; background: #222; }
  .chosen .box img { width: 100%; height: 100%; object-fit: cover; display: block; }
  .chosen .lbl { font-size: 10px; letter-spacing: 3px; text-transform: uppercase; color: rgba(255,255,255,0.5); font-weight: 500; margin-bottom: 6px; }
  .chosen .txt { font-size: 14px; color: rgba(255,255,255,0.85); line-height: 1.5; }
</style>
</head>
<body>
<div class="wrap">

<header class="hdr">
  <span class="logo-name">Jan Uršič</span>
  <span class="logo-tag">Photography</span>
  <h1 id="hdrTitle">Objavi projekt</h1>
  <p id="hdrSub">Povleci fotke iz SSD-ja ali Finderja. Vse ostalo naredim jaz.</p>
</header>

<div class="offline" id="offline" role="alert" hidden><strong>Vmesnik ni zagnan.</strong> Na namizju dvoklikni »Objavi na spletno stran« in pusti okno Terminala odprto. Tega zavihka ne zapiraj: besedilo in izbrane fotke ostanejo, povezava pa se vrne sama.</div>

<div class="tabs">
  <button type="button" class="tab active" data-view="publish">Nov projekt</button>
  <button type="button" class="tab" data-view="cover">Zamenjaj naslovnico</button>
</div>

<form id="form" autocomplete="off">

  <div class="section-title">1. Osnovno</div>

  <div class="row">
    <div>
      <label for="category">Kategorija</label>
      <select id="category" name="category" required>
        <option value="komercialno">Komercialno</option>
        <option value="dogodki">Dogodki</option>
        <option value="sport">Šport</option>
        <option value="koncerti" selected>Koncerti</option>
      </select>
    </div>
    <div>
      <label for="project_name">Ime projekta</label>
      <input type="text" id="project_name" name="project_name" placeholder="npr. Uroš in Tjaša — Domžale" required>
    </div>
  </div>

  <div class="section-title">2. Opis in podatki (lahko preskočiš)</div>

  <div class="row-full">
    <label for="background">Ozadje</label>
    <textarea id="background" placeholder="Povej po domače: za koga si fotografiral, zakaj in kje. Lahko narekuješ."></textarea>
    <p class="note">Ozadje vidi samo Claude, na spletno stran ne gre.</p>
    <div class="ai-row">
      <button type="button" class="pill" id="aiWrite">Napiši opis</button>
      <span class="ai-status" id="aiStatus" role="status" hidden><span class="spinner"></span>Pišem opis…</span>
    </div>
  </div>

  <div class="ai-msg" id="aiMsg" role="alert" hidden></div>
  <div class="row-full" id="aiAnswerBox" hidden>
    <div class="ai-row" style="margin-top:0">
      <input type="text" id="aiAnswer" aria-label="Odgovor na vprašanje" placeholder="Tvoj odgovor">
      <button type="button" class="pill" id="aiAnswerBtn">Odgovori</button>
    </div>
  </div>

  <div class="row-full">
    <label for="description">Opis</label>
    <textarea id="description" name="description" placeholder="En kratek stavek: za koga in zakaj. Če pustiš prazno, bo stran brez opisa."></textarea>
    <div class="ai-row" id="aiFixBox" hidden>
      <input type="text" id="aiFix" aria-label="Navodilo za popravek opisa" placeholder="Kaj naj popravim? npr. krajše">
      <button type="button" class="pill" id="aiFixBtn">Popravi</button>
    </div>
  </div>

  <div class="row-full">
    <label for="client">Stranka</label>
    <input type="text" id="client" name="client" placeholder="npr. Lesmont (brez naročnika pusti prazno)">
  </div>

  <div class="row">
    <div>
      <label for="date">Datum</label>
      <input type="text" id="date" name="date" placeholder="prazno = iz fotk (npr. MAREC 2025)">
    </div>
    <div>
      <label for="location">Lokacija</label>
      <input type="text" id="location" name="location" placeholder="npr. Cankarjev dom, Ljubljana">
    </div>
  </div>

  <div class="section-title">3. Fotografije</div>

  <div class="dropzone" id="dropzone">
    <div class="dropzone-icon">📸</div>
    <div class="dropzone-title">Povleci fotke sem</div>
    <div class="dropzone-sub">ali <span class="dropzone-click">klikni za izbor</span> — JPEG/PNG, poljubno število</div>
  </div>
  <input type="file" id="fileInput" multiple accept="image/jpeg,image/png,image/jpg,.heic">

  <div class="count-bar" id="countBar" style="display:none;">
    <span id="countLabel">0 fotk</span>
    <span class="clear" id="clearBtn">× počisti vse</span>
  </div>

  <div class="thumbs" id="thumbs"></div>

  <p class="note">Klikni fotko, ki naj bo <strong>naslovnica</strong> (slika na kartici projekta). Če ne izbereš, je naslovnica prva fotka.</p>

  <div class="submit-area">
    <button type="submit" class="submit" id="submitBtn" disabled>Objavi na splet</button>
  </div>

  <div id="progress">
    <span class="spinner"></span>
    <span id="progressText">Pripravljam...</span>
  </div>

  <div id="result"></div>

</form>

<div class="panel" id="coverView" hidden>
  <div class="section-title">1. Kategorija</div>
  <div class="pills" id="coverCats"></div>

  <div class="section-title">2. Projekt</div>
  <div class="proj-grid" id="coverProjects"><p class="empty">Nalagam projekte…</p></div>

  <div id="coverStep3" hidden>
    <div class="section-title">3. Nova naslovnica</div>
    <p class="note" style="margin:0 0 4px">Klikni fotko, ki naj bo na kartici projekta. Tista z oznako <strong>zdaj</strong> je trenutna naslovnica.</p>
    <div class="thumbs big" id="coverPhotos"></div>
    <div class="chosen" id="coverChosen" hidden>
      <div class="box"><img id="coverChosenImg" alt=""></div>
      <div>
        <div class="lbl">Tako bo izgledala kartica</div>
        <div class="txt" id="coverChosenTxt"></div>
      </div>
    </div>
    <div class="submit-area">
      <button type="button" class="submit" id="coverBtn" disabled>Objavi novo naslovnico</button>
    </div>
  </div>

  <div id="coverProgress">
    <span class="spinner"></span>
    <span>Menjam naslovnico in pošiljam na splet…</span>
  </div>
  <div id="coverResult"></div>
</div>

</div>

<script>
let files = [];
let coverName = null;   // ime fotke, ki je naslovnica (null = prva)

const dropzone = document.getElementById('dropzone');
const fileInput = document.getElementById('fileInput');
const thumbs = document.getElementById('thumbs');
const countBar = document.getElementById('countBar');
const countLabel = document.getElementById('countLabel');
const clearBtn = document.getElementById('clearBtn');
const submitBtn = document.getElementById('submitBtn');
const form = document.getElementById('form');
const progress = document.getElementById('progress');
const progressText = document.getElementById('progressText');
const result = document.getElementById('result');

// ─── Ali lokalni program teče? ─────────────────────────────
let online = true, pingFails = 0;
const offlineBox = document.getElementById('offline');
async function ping() {
  let ok = false;
  try {
    const r = await fetch('/api/ping', { cache: 'no-store', signal: AbortSignal.timeout(4000) });
    ok = r.ok && (await r.json()).app === 'objavi';
  } catch (err) { /* ne teče */ }
  pingFails = ok ? 0 : pingFails + 1;
  if (ok) online = true; else if (pingFails >= 2) online = false;
  offlineBox.hidden = online;
  if (online && $('aiMsg').textContent.startsWith('Vmesnik ni zagnan')) aiMessage('');
}
(async function watch() { await ping(); setTimeout(watch, 2000); })();
document.addEventListener('visibilitychange', () => { if (!document.hidden) ping(); });
// Prekinjena povezava: brskalnikovo "Failed to fetch" Janu ne pove ničesar.
function netErr(err) {
  if (!(err instanceof TypeError)) return err.message;
  ping();
  return 'Povezava z lokalnim programom se je prekinila. Preden poskusiš znova, preveri, ali se je sprememba že pojavila na spletni strani.';
}

function naturalCompare(a, b) {
  return a.localeCompare(b, undefined, { numeric: true, sensitivity: 'base' });
}

function updateUI() {
  thumbs.innerHTML = '';
  if (files.length === 0) {
    countBar.style.display = 'none';
    submitBtn.disabled = true;
    return;
  }
  files.sort((a, b) => naturalCompare(a.name, b.name));
  if (!files.some(f => f.name === coverName)) coverName = files[0].name;
  files.forEach((f, idx) => {
    const isCover = f.name === coverName;
    const t = document.createElement('div');
    t.className = 'thumb' + (isCover ? ' cover' : '');
    t.dataset.idx = idx;
    t.title = isCover ? 'Naslovnica' : 'Klikni za naslovnico';
    const num = isCover ? '★ naslovnica' : String(idx + 1).padStart(2, '0');
    const url = URL.createObjectURL(f);
    t.innerHTML = `
      <img src="${url}" onload="URL.revokeObjectURL(this.src)">
      <span class="num">${num}</span>
      <span class="star">☆ naslovnica</span>
      <span class="remove" data-idx="${idx}" title="Odstrani">×</span>
    `;
    thumbs.appendChild(t);
  });
  countBar.style.display = 'flex';
  countLabel.textContent = files.length + (files.length === 1 ? ' fotka' : (files.length < 5 ? ' fotke' : ' fotk'));
  submitBtn.disabled = false;
}

thumbs.addEventListener('click', (e) => {
  if (e.target.classList.contains('remove')) {
    const idx = parseInt(e.target.dataset.idx, 10);
    files.splice(idx, 1);
    updateUI();
    return;
  }
  const t = e.target.closest('.thumb');
  if (!t) return;
  coverName = files[parseInt(t.dataset.idx, 10)].name;
  updateUI();
});

clearBtn.addEventListener('click', () => { files = []; coverName = null; updateUI(); });

function addFiles(list) {
  for (const f of list) {
    if (/image\/(jpeg|jpg|png|heic)/i.test(f.type) || /\.(jpe?g|png|heic)$/i.test(f.name)) {
      files.push(f);
    }
  }
  updateUI();
}

dropzone.addEventListener('click', () => fileInput.click());
fileInput.addEventListener('change', () => { addFiles(fileInput.files); fileInput.value = ''; });

['dragenter', 'dragover'].forEach(ev => {
  dropzone.addEventListener(ev, (e) => { e.preventDefault(); e.stopPropagation(); dropzone.classList.add('drag'); });
});
['dragleave', 'drop'].forEach(ev => {
  dropzone.addEventListener(ev, (e) => { e.preventDefault(); e.stopPropagation(); dropzone.classList.remove('drag'); });
});
dropzone.addEventListener('drop', (e) => { addFiles(e.dataTransfer.files); });

// Prevent whole-document drag-drop (don't open the file in browser)
window.addEventListener('dragover', (e) => e.preventDefault());
window.addEventListener('drop', (e) => e.preventDefault());

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  if (files.length === 0) return;
  if (!online) { offlineBox.scrollIntoView({ block: 'center' }); return; }

  result.className = '';
  result.innerHTML = '';
  progress.classList.add('show');
  submitBtn.disabled = true;
  progressText.textContent = `Nalagam ${files.length} fotk...`;

  const fd = new FormData();
  fd.append('category', document.getElementById('category').value);
  fd.append('project_name', document.getElementById('project_name').value);
  fd.append('date', document.getElementById('date').value);
  fd.append('location', document.getElementById('location').value);
  fd.append('description', document.getElementById('description').value);
  fd.append('client', document.getElementById('client').value);
  fd.append('cover_name', coverName || '');
  files.forEach(f => fd.append('files', f, f.name));

  // Show "processing" after 2s
  setTimeout(() => { if (progress.classList.contains('show')) progressText.textContent = 'Resizam in generiram HTML...'; }, 2000);
  setTimeout(() => { if (progress.classList.contains('show')) progressText.textContent = 'Pušam na GitHub (lahko traja minuto)...'; }, 15000);

  try {
    const resp = await fetch('/publish', { method: 'POST', body: fd });
    const data = await resp.json();
    progress.classList.remove('show');

    if (data.ok && !data.pushed) {
      result.className = 'error';
      result.innerHTML = `<strong>⚠ Fotke so pripravljene, a NISO na spletu.</strong><br>`
        + `${data.push_detail}<br><br><small>Fotke in strani so shranjene lokalno, nič ni izgubljeno.</small>`
        + `<br><button type="button" class="reset" onclick="resetForm()">+ Dodaj nov projekt</button>`;
    } else if (data.ok) {
      let html = `<strong>✅ Objavljeno!</strong><br>`;
      html += `Projekt: <strong>${data.photo_count} fotk</strong> obdelanih<br>`;
      html += `<strong>Živi link:</strong> <a href="${data.project_url}" target="_blank">${data.project_url}</a><br>`;
      html += `<strong>Kategorija:</strong> <a href="${data.category_url}" target="_blank">${data.category_url}</a>`;
      if (!data.pushed) {
        html += `<br><br><em>⚠ ${data.push_detail}</em> — fajli so lokalno posodobljeni, ampak git push ni uspel. Preveri GitHub Desktop.`;
      } else {
        html += `<br><br><small>Netlify objavi v ~1 min, nato naredi hard refresh (Cmd+Shift+R).</small>`;
      }
      if (data.failed && data.failed.length) {
        html += `<br><br><small>Opozorilo: ${data.failed.length} fotk ni uspelo obdelati.</small>`;
      }
      html += `<br><button type="button" class="reset" onclick="resetForm()">+ Dodaj nov projekt</button>`;
      result.className = 'success';
      result.innerHTML = html;
    } else {
      result.className = 'error';
      result.innerHTML = `<strong>❌ Napaka:</strong> ${data.error || 'Nekaj je šlo narobe'}`;
      submitBtn.disabled = false;
    }
  } catch (err) {
    progress.classList.remove('show');
    result.className = 'error';
    result.innerHTML = `<strong>❌ Napaka:</strong> ${netErr(err)}`;
    submitBtn.disabled = false;
  }
});

function resetForm() {
  files = [];
  coverName = null;
  updateUI();
  form.reset();
  aiReset();
  document.getElementById('category').value = 'koncerti';
  result.className = '';
  result.innerHTML = '';
  submitBtn.disabled = true;
  window.scrollTo({ top: 0, behavior: 'smooth' });
}
window.resetForm = resetForm;

// ─── Opis s Claudom ────────────────────────────────────────
const $ = id => document.getElementById(id);
const AI_FIELDS = { description: 'description', title: 'project_name', client: 'client', location: 'location' };
let aiFilled = {};   // kar je v polje vpisal Claude (če Jan tega ni spremenil, se sme zamenjati)
let aiRun = 0;       // odgovor na staro zahtevo se zavrže

function aiSuggest(input, label, value) {
  const row = document.createElement('div');
  row.className = 'suggest';
  const txt = document.createElement('span');
  txt.textContent = label + ': ' + value;
  const btn = document.createElement('button');
  btn.type = 'button';
  btn.textContent = 'Uporabi';
  btn.addEventListener('click', () => { input.value = value; aiFilled[input.id] = value; row.remove(); aiShowFix(); });
  row.append(txt, btn);
  input.after(row);
}
function aiShowFix() { $('aiFixBox').hidden = !$('description').value.trim(); }
$('description').addEventListener('input', aiShowFix);

function aiMessage(text, isError) {
  $('aiMsg').textContent = text;
  $('aiMsg').className = 'ai-msg' + (isError ? ' error' : '');
  $('aiMsg').hidden = !text;
}
function aiBusy(on) {
  $('aiStatus').hidden = !on;
  ['aiWrite', 'aiFixBtn', 'aiAnswerBtn'].forEach(id => { $(id).disabled = on; });
}
function aiReset() {
  aiRun++; aiFilled = {};
  aiBusy(false); aiMessage('');
  $('aiAnswerBox').hidden = true;
  form.querySelectorAll('.suggest').forEach(x => x.remove());
  aiShowFix();
}

async function aiAsk(instruction) {
  const run = ++aiRun;
  const sent = $('description').value;
  aiBusy(true); aiMessage('');
  let data;
  try {
    const resp = await fetch('/api/describe', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        background: $('background').value, instruction: instruction || '', description: sent,
        category: $('category').value, title: $('project_name').value, client: $('client').value,
        location: $('location').value, date: $('date').value,
      }),
    });
    data = await resp.json();
  } catch (err) {
    data = { ok: false, error: 'Vmesnik ni zagnan. Na namizju dvoklikni »Objavi na spletno stran« in nato poskusi znova. Besedilo in fotke ostanejo tu.' };
    ping();
  }
  if (run !== aiRun) return;
  aiBusy(false);
  if (!data.ok) { aiMessage(data.error || 'Nekaj je šlo narobe. Opis lahko napišeš ročno.', true); return; }

  form.querySelectorAll('.suggest').forEach(x => x.remove());
  $('aiAnswerBox').hidden = !data.question;
  if (data.question) { aiMessage(data.question); $('aiAnswer').value = ''; $('aiAnswer').focus(); }

  for (const [key, id] of Object.entries(AI_FIELDS)) {
    const value = data[key], input = $(id), now = input.value;
    if (!value || value === now.trim()) continue;
    const fixing = instruction && id === 'description' && now === sent;
    if (!now.trim() || now === aiFilled[id] || fixing) {
      input.value = value;
      aiFilled[id] = value;
      if (fixing) aiSuggest(input, 'Prejšnji opis', now);
    } else {
      aiSuggest(input, 'Predlog', value);
    }
  }
  if (instruction && !data.question) $('aiFix').value = '';
  aiShowFix();
}

function aiFix() { const t = $('aiFix').value.trim(); if (t) aiAsk(t); else $('aiFix').focus(); }
function aiAnswer() {
  const t = $('aiAnswer').value.trim();
  if (!t) { $('aiAnswer').focus(); return; }
  // Odgovor postane del ozadja, da ga Jan vidi in lahko popravi.
  $('background').value = ($('background').value.trim() + '\n' + $('aiMsg').textContent + ' ' + t).trim();
  $('aiAnswerBox').hidden = true;
  aiAsk();
}
$('aiWrite').addEventListener('click', () => aiAsk());
$('aiFixBtn').addEventListener('click', aiFix);
$('aiAnswerBtn').addEventListener('click', aiAnswer);
// Enter v teh dveh poljih ne sme sprožiti objave.
[['aiFix', aiFix], ['aiAnswer', aiAnswer]].forEach(([id, fn]) => $(id).addEventListener('keydown', (e) => {
  if (e.key !== 'Enter') return;
  e.preventDefault();
  if (!$('aiWrite').disabled) fn();
}));

// ─── Zavihki ───────────────────────────────────────────────
const coverView = document.getElementById('coverView');
const HDR = {
  publish: ['Objavi projekt', 'Povleci fotke iz SSD-ja ali Finderja. Vse ostalo naredim jaz.'],
  cover:   ['Zamenjaj naslovnico', 'Izberi projekt in klikni fotko, ki naj bo na kartici.'],
};
document.querySelectorAll('.tab').forEach(btn => btn.addEventListener('click', () => {
  const v = btn.dataset.view;
  document.querySelectorAll('.tab').forEach(b => b.classList.toggle('active', b === btn));
  form.hidden = v !== 'publish';
  coverView.hidden = v !== 'cover';
  document.getElementById('hdrTitle').textContent = HDR[v][0];
  document.getElementById('hdrSub').textContent = HDR[v][1];
  if (v === 'cover') loadProjects();
}));

// ─── Zamenjaj naslovnico ───────────────────────────────────
const esc = s => String(s).replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let projData = null, curCat = null, curProj = null, curCover = null, pick = null;
const coverCats = document.getElementById('coverCats');
const coverProjects = document.getElementById('coverProjects');
const coverStep3 = document.getElementById('coverStep3');
const coverPhotos = document.getElementById('coverPhotos');
const coverBtn = document.getElementById('coverBtn');
const coverChosen = document.getElementById('coverChosen');
const coverProgress = document.getElementById('coverProgress');
const coverResult = document.getElementById('coverResult');

async function loadProjects(keep) {
  try {
    projData = await (await fetch('/api/projects')).json();
  } catch (err) {
    coverProjects.innerHTML = '<p class="empty">Projektov ne morem naložiti.</p>';
    return;
  }
  if (!curCat || !projData[curCat]) {
    curCat = Object.keys(projData).find(c => projData[c].projects.length) || 'komercialno';
  }
  renderCats();
  renderProjects();
  if (!keep) { curProj = null; coverStep3.hidden = true; }
}

function renderCats() {
  coverCats.innerHTML = Object.entries(projData).map(([slug, c]) =>
    `<button type="button" class="pill${slug === curCat ? ' active' : ''}" data-cat="${slug}">${esc(c.name)}<span class="n">${c.projects.length}</span></button>`
  ).join('');
}
coverCats.addEventListener('click', (e) => {
  const b = e.target.closest('.pill'); if (!b) return;
  curCat = b.dataset.cat; curProj = null;
  coverStep3.hidden = true; coverResult.className = ''; coverResult.innerHTML = '';
  renderCats(); renderProjects();
});

function renderProjects() {
  const list = projData[curCat].projects;
  if (!list.length) { coverProjects.innerHTML = '<p class="empty">V tej kategoriji še ni projektov.</p>'; return; }
  const t = Date.now();
  coverProjects.innerHTML = list.map(p => {
    const img = p.has_cover ? 'cover.jpg' : '01.jpg';
    return `<button type="button" class="proj${p.slug === curProj ? ' active' : ''}${p.visible ? '' : ' hidden-proj'}" data-slug="${p.slug}" title="${esc(p.title)}">
      <img src="/img/${curCat}/${p.slug}/${img}?t=${t}" alt="" loading="lazy">
      ${p.visible ? '' : '<span class="hid">ni na strani</span>'}
      <span class="t">${esc(p.title)}</span>
    </button>`;
  }).join('');
}
coverProjects.addEventListener('click', (e) => {
  const b = e.target.closest('.proj'); if (!b) return;
  curProj = b.dataset.slug;
  coverResult.className = ''; coverResult.innerHTML = '';
  coverProjects.querySelectorAll('.proj').forEach(x => x.classList.toggle('active', x === b));
  loadPhotos();
});

async function loadPhotos(noScroll) {
  coverStep3.hidden = false;
  coverPhotos.innerHTML = '<p class="empty">Nalagam fotke…</p>';
  pick = null; updatePick();
  const data = await (await fetch(`/api/photos?category=${curCat}&slug=${encodeURIComponent(curProj)}`)).json();
  curCover = data.cover;
  coverPhotos.innerHTML = data.photos.map((name, i) =>
    `<div class="thumb${name === curCover ? ' now' : ''}" data-name="${name}">
      <img src="/img/${curCat}/${curProj}/${name}" loading="lazy" alt="">
      <span class="num">${String(i + 1).padStart(2, '0')}${name === curCover ? ' · zdaj' : ''}</span>
      <span class="star">☆ naslovnica</span>
    </div>`).join('');
  if (!noScroll) coverStep3.scrollIntoView({ behavior: 'smooth', block: 'start' });
}
coverPhotos.addEventListener('click', (e) => {
  const t = e.target.closest('.thumb'); if (!t) return;
  pick = t.dataset.name;
  updatePick();
});

function updatePick() {
  coverPhotos.querySelectorAll('.thumb').forEach(t => {
    const on = t.dataset.name === pick;
    t.classList.toggle('cover', on);
    const num = t.querySelector('.num');
    num.textContent = num.textContent.replace(' · ★ nova', '') + (on ? ' · ★ nova' : '');
  });
  const same = pick && pick === curCover;
  coverBtn.disabled = !pick || same;
  coverChosen.hidden = !pick;
  if (pick) {
    const p = projData[curCat].projects.find(x => x.slug === curProj);
    document.getElementById('coverChosenImg').src = `/img/${curCat}/${curProj}/${pick}`;
    document.getElementById('coverChosenTxt').innerHTML = same
      ? 'To je že trenutna naslovnica.'
      : `<strong>${esc(p.title)}</strong><br>Klikni spodnji gumb in nova naslovnica gre na splet.`;
  }
}

coverBtn.addEventListener('click', async () => {
  if (!pick) return;
  if (!online) { offlineBox.scrollIntoView({ block: 'center' }); return; }
  coverBtn.disabled = true;
  coverResult.className = ''; coverResult.innerHTML = '';
  coverProgress.classList.add('show');
  try {
    const resp = await fetch('/api/set-cover', {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ category: curCat, slug: curProj, photo: pick }),
    });
    const data = await resp.json();
    coverProgress.classList.remove('show');
    if (!data.ok) {
      coverResult.className = 'error';
      coverResult.innerHTML = `<strong>❌ Napaka:</strong> ${esc(data.error || 'Nekaj je šlo narobe')}`;
      coverBtn.disabled = false;
      return;
    }
    if (!data.pushed) {
      coverResult.className = 'error';
      coverResult.innerHTML = `<strong>⚠ Naslovnica je zamenjana lokalno, a NI na spletu.</strong><br>${esc(data.push_detail)}`;
    } else {
      coverResult.className = 'success';
      coverResult.innerHTML = `<strong>✅ Nova naslovnica je objavljena.</strong><br>`
        + `<strong>Kategorija:</strong> <a href="${data.category_url}" target="_blank">${data.category_url}</a><br>`
        + (data.on_page ? '' : '<br><small>Ta projekt trenutno ni prikazan na kategorijski strani, zato se sprememba vidi šele, ko ga spet prikažemo.</small><br>')
        + `<br><small>Netlify objavi v ~1 min.</small>`;
    }
    curCover = pick;
    await loadProjects(true);
    await loadPhotos(true);
  } catch (err) {
    coverProgress.classList.remove('show');
    coverResult.className = 'error';
    coverResult.innerHTML = `<strong>❌ Napaka:</strong> ${esc(netErr(err))}`;
    coverBtn.disabled = false;
  }
});
</script>
</body>
</html>
"""

# ═══════════════════════════════════════════════════════════════════
# SERVER STARTUP
# ═══════════════════════════════════════════════════════════════════

def port_is_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        # Sicer je port po ustavitvi še nekaj časa "zaseden" in bi vmesnik dobil drug
        # naslov, že odprt zavihek pa se ne bi mogel spet povezati.
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", port))
            return True
        except OSError:
            return False

def running_url():
    """Naslov vmesnika, če že teče (drugi dvoklik), sicer None."""
    for p in range(PORT, PORT + 20):
        if port_is_free(p):
            continue
        url = f"http://localhost:{p}/"
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{p}/api/ping", timeout=2) as r:
                if json.loads(r.read(200)).get("app") == "objavi":
                    return url
        except (OSError, ValueError, AttributeError, http.client.HTTPException):
            pass
    return None

def find_free_port(start: int = PORT, limit: int = 20) -> int:
    for p in range(start, start + limit):
        if port_is_free(p):
            return p
    raise RuntimeError("Nobenega prostega porta med 8765 in 8784.")

class ThreadedHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True

def main():
    if not DST.is_dir():
        print(f"\n❌ Ne najdem {DST}")
        print("   Postavi se v PORTFOLIO mapo in zaženi ponovno.")
        sys.exit(1)

    running = running_url()
    if running:
        print("\n✅ Vmesnik že teče, odpiram ga v brskalniku: " + running)
        print("   To okno lahko zapreš. Drugo okno Terminala pusti odprto.\n")
        webbrowser.open(running)
        return

    port = find_free_port(PORT)
    url = f"http://localhost:{port}/"

    print("\n" + "═" * 60)
    print(f"  OBJAVI — Lokalni web UI")
    print("═" * 60)
    print(f"  URL:   {url}")
    print(f"  Repo:  {DST}")
    print("═" * 60)
    print("  Brskalnik se bo odprl avtomatsko.")
    print("  Za zapret: Ctrl+C v tem oknu (ali zapri Terminal).")
    print("═" * 60 + "\n")

    # Odpri brskalnik čez 1 sek (da server najprej štarta)
    threading.Timer(1.0, lambda: webbrowser.open(url)).start()

    server = ThreadedHTTPServer(("127.0.0.1", port), Handler)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n\n👋 Zaprto. Se vidiva.\n")
        server.shutdown()

if __name__ == "__main__":
    main()

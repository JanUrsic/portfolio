# SPLETNA STRAN — Jan Uršič Photography

**Namen tega dokumenta:** komplet handoff za vsako prihodnjo Claude sejo. Preberi tega preden karkoli delaš.

**Ustvarjeno:** december 2026
**Zadnja posodobitev:** 27. december 2026

---

## 🌐 LIVE STRAN

- **URL:** https://janursic.com (glavna domena; www.janursic.com preusmeri nanjo)
- **Netlify naslov:** https://portfolio-uing.netlify.app (še vedno deluje, preusmeri na janursic.com)
- **GitHub repo:** https://github.com/JanUrsic/portfolio
- **Hosting:** Netlify (povezan z GitHubom — auto-deploy on push na `main`)
- **Prejšnji URL (deprecated):** https://janursic.github.io/portfolio

---

## 👤 UPORABNIK

- **Ime:** Jan Uršič
- **Poklic:** profesionalni fotograf (šport, komercialno, dogodki, koncerti)
- **GitHub:** JanUrsic
- **OS:** macOS (Darwin 27.0.0, zsh)
- **Tech comfort level:** osnoven — ni developer, raje vizualno ko tehnično. Terminal uporablja minimalno. Poskusi ohraniti workflow brez Terminala kjer je možno.

---

## 📁 STRUKTURA MAP

```
~/Documents/PORTFOLIO/                 ← GIT REPO + SPLETNI VIR
├── index.html                          ← home: karusel štirih kategorij, fotke na slajdu se same menjajo (od 31. 12. 2026)
├── style.css                           ← vsi CSS
├── netlify.toml                        ← Netlify config (cache headers, security)
├── sinhronizacija.py                   ← CLI skripta (stara, še deluje)
├── objavi_web.py                       ← WEB UI skripta (nova, aktivna) — lokalni server na :8765
├── Objavi na spletno stran.command     ← dvojni-klik launcher za objavi_web.py
├── commit_and_push.sh                  ← stari git push helper (še deluje)
├── PROJEKT_STATUS.md                   ← TA DOKUMENT
├── README.md
├── images/
│   └── hero/
│       ├── komercialno.jpg             ← 4 hero fotke za domov
│       ├── dogodki.jpg
│       ├── sport.jpg
│       └── koncerti.jpg
├── komercialno/
│   ├── index.html                      ← grid kart projektov (regenerira skripta)
│   └── lelosi-chicline/
│       ├── index.html                  ← projekt page z galerijo + lightbox
│       └── photos/
│           ├── 01.jpg … 25.jpg         ← galerija
│           └── cover.jpg               ← cover (kopija 01.jpg)
├── dogodki/
│   ├── index.html
│   ├── naj-sportnik-obcine-kamnik-2025/
│   ├── animabit-zakljucni-nastop/
│   ├── ir-image-dogodek-za-poslovne-partnerje/
│   ├── kul-petek-2025/
│   ├── narodne-nose-2025/
│   └── pohod-ob-reki-2025/
├── sport/
│   └── index.html                      ← PRAZEN (še ni projektov)
└── koncerti/
    ├── index.html
    ├── fehtarji-turneja-zanga-dej-celje/   ← če je bilo objavljeno
    └── uros-tjasa-snemalna-turneja-*/      ← Domžale, Krško, Maribor, Velenje

~/Desktop/PORTFOLIO/                   ← VIR SLIK (user nalaga sem iz Lightroom-a / SSD-ja)
├── KOMERCIALNO/
│   ├── HERO/                           ← 1 hero slika
│   └── LELOSI:CHICLINE/                ← 25 fotk
├── DOGODKI/
│   ├── HERO/
│   ├── NAJ ŠPORTNIK OBČINE KAMNIK 2025/
│   ├── ANIMABIT ZAKLJUČNI NASTOP/
│   ├── IR IMAGE-DOGODEK ZA POSLOVNE PARTNERJE/
│   ├── KUL PETEK 2025/
│   ├── NARODNE NOŠE 2025/
│   └── POHOD OB REKI 2025/
├── KONCERTI/
│   ├── HERO/
│   ├── FEHTARJI - TURNEJA ZAN'GA DEJ CELJE/
│   ├── UROŠ & TJAŠA SNEMALNA TURNEJA-DOMŽALE/
│   ├── UROŠ & TJAŠA SNEMALNA TURNEJA-KRŠKO/
│   ├── UROŠ & TJAŠA SNEMALNA TURNEJA-MARIBOR/
│   └── UROŠ & TJAŠA SNEMALNA TURNEJA-VELENJE/
└── ŠPORT/
    └── HERO/                           ← samo hero, še ni projektov
```

---

## 🔄 WORKFLOW — kako objavi nov projekt

**Standardni postopek (user dela):**

1. Lightroom export fotk → `~/Desktop/PORTFOLIO/{KATEGORIJA}/{Ime projekta}/`
   (Ali drag-drop iz SSD-ja v web UI, glej spodaj)

2. Dvojni klik na **`Objavi na spletno stran.command`** v `~/Documents/PORTFOLIO/`

3. Terminal se odpre → server zažene → brskalnik odpre `http://localhost:8765/`

4. V web UI:
   - Izberi kategorijo (Komercialno / Dogodki / Šport / Koncerti)
   - Vpiši ime projekta
   - Opcijsko: Datum, Lokacija, kratek Opis
   - Drag-drop fotke v dropzone (iz Finderja, SSD-ja, Downloads, kjer koli)
   - Klik na fotko = naslovnica (označena z "★ naslovnica"); če ne izbereš, je naslovnica prva fotka
   - Lahko odstrani posamezne fotke z × gumbom
   - Klik **"Objavi na splet"**

5. Backend:
   - sips resize vsake fotke > 800KB na 2000px wide, quality 82
   - Kopira v `~/Documents/PORTFOLIO/{slug}/photos/01.jpg … NN.jpg`
   - Cover.jpg = kopija 01.jpg
   - Generira project `index.html` iz template-a
   - Regenerira kategorijski `index.html` (preskenira vse projekte v mapi)
   - `git add -A && git commit && git push origin main`

6. Netlify auto-detektira push → deploy v 20-30 sek

7. Hard refresh brskalnik → stran je live

**Zamenjava naslovnice obstoječega projekta (od 10. 12. 2026):** v istem vmesniku zavihek **"Zamenjaj naslovnico"** → kategorija → projekt → klik na fotko → "Objavi novo naslovnico". Skripta skopira izbrano `NN.jpg` v `photos/cover.jpg`, na kategorijski strani tej kartici posodobi samo `?v=` oznako slike (fotke so na Netlifyju v cache-u 1 leto, brez nove oznake bi obiskovalci videli staro naslovnico), nato commit + push. Projektnih `index.html` se ne dotika. Skriti projekti so v seznamu označeni "ni na strani".

**Opis s Claudom (od 25. 12. 2026):** pri novem projektu Jan v polje **"Ozadje"** po domače pove, za koga in zakaj je fotografiral → "Napiši opis" → Claude predlaga opis, naslov, stranko in lokacijo (ali postavi eno vprašanje). Opis se lahko popravi ročno ali z navodilom ("krajše"). Že vpisanih polj ne prepiše brez klika "Uporabi". Nič se ne objavi samodejno.
- Koda: `describe_project()` / `ask_claude()` v `objavi_web.py`, pravila pisanja v `DESCRIBE_RULES`. Kliče `claude -p` brez orodij, z Janovo prijavo (brez API ključa).
- `claude` išče najprej med običajnimi namestitvami, nato v aplikaciji Claude (`~/Library/Application Support/Claude/claude-code/`). Prijava aplikacije tam NE velja, potrebna je enkratna `claude auth login`. Dokler je ni, vmesnik to pove, ročni vnos in objava pa delujeta.
- Ozadje se ne shranjuje nikamor. Repo je javen, zato v `objavi_web.py`, ta dokument in druge datoteke ne piši zasebnih podatkov (tudi e-naslova ne). Dodatna zasebna pravila za opise so samo na Janovem Macu: `~/Documents/PORTFOLIO-nastavitve/pravila_opisov.txt`.
- Interne datoteke na spletni strani vrnejo 404 (pravila v `netlify.toml`). Novo interno datoteko v repu dodaj še tja.
- Novo polje **Stranka** se izpiše med podatki projekta. Brez opisa odstavka na strani ni.

**Zapiranje:** Ctrl+C v Terminal okno ali Cmd+Q.

---

## 🛠️ TECH STACK

- **Frontend:** vanilla HTML + CSS + JavaScript (no framework)
- **Fonti:** Inter (Google Fonts)
- **Domov (karusel, od 31. 12. 2026):** štirje slajdi (Komercialno, Dogodki, Šport, Koncerti). Prva fotka slajda je `images/hero/<kategorija>.jpg` (ozadje v CSS), ostale tri so iz galerij in so naštete v seznamu FOTKE v `index.html` (w = ležeča, t = pokončna), menjava na 5 s, manjše različice dela Netlify Image CDN. Ob izbrisu galerije popravi seznam FOTKE. Prejšnja naslovnica »Ujemi« je v commitu 7c2e895; njene slike v `images/naslovnica/` stran ne uporablja več, razen `deli.jpg` (slika za predogled povezav), ki mora ostati.
- **Project gallery:** »Zgodba« (gallery.js) v vseh galerijah, povečava v site.js
- **site.js (od 27. 12. 2026):** skupna skripta vseh kategorij in galerij (meni, povečava s potegom prsta in gumbom nazaj, naslednja galerija). Naloži se ZA gallery.js. Popravek v tej datoteki velja za vse podstrani, vanje ne piši več skript. Naslovnica in O meni imata svojo.
- **Manjše fotke:** `srcset` kaže na Netlify Image CDN (`/.netlify/images?url=…&w=…`), ki sam naredi WebP v pravi velikosti; v repu so samo izvirne fotke. Obseg se šteje v prenos podatkov. Lokalno teh naslovov ni, zato site.js naloži izvirno fotko. V predlogah: `srcset_attrs()`.
- **Naslednja galerija:** site.js jo ob drsenju prebere s strani kategorije (vrstni red kartic), zato je ni treba vpisovati.
- **404.html, favicon.svg, apple-touch-icon.png** so v korenu. Predogled povezav (og:image) ima vsaka stran, slika je naslovnica galerije.
- **Backend (local only):** Python 3 stdlib (http.server, socketserver) — no pip deps
- **Image processing:** macOS native `sips` (no ImageMagick dependency)
- **Hosting:** Netlify (povezan z GitHub repo-m)
- **Domena:** janursic.com, registrirana pri Hostingerju (hPanel), velja do 2027-05-12, auto-renew vklopljen
- **DNS (od 2026-12-10):** ostaja pri Hostingerju (nameserverja artemis/hermes.dns-parking.com). Zapisa: `A @ → 75.2.60.5` (Netlify load balancer) in `CNAME www → portfolio-uing.netlify.app`. V Netlifyju je janursic.com primary domain, www je alias. HTTPS: Let's Encrypt certifikat, ki ga Netlify ureja sam.
- **Opomba:** hPanel v Claudovem vgrajenem brskalniku ne gre čez Cloudflare preverjanje; za Hostinger uporabi Chrome.

---

## 🎨 DESIGN SISTEM

- **Barve:**
  - Background: `#0a0a0a` (temno)
  - Secondary bg: `#111`
  - Text primary: `#fff`
  - Text muted: `rgba(255,255,255,0.6)`
  - Border subtle: `rgba(255,255,255,0.08-0.18)`
  - Success: `#4ade80`
- **Fonti:**
  - Inter 300, 400, 500, 600, 700
  - All-caps + letter-spacing za nav labels
  - -0.02em letter-spacing za velike naslove
- **Komponente:**
  - **Kartice na kategorijskih straneh:** 3:2 aspect ratio, gap 16px (kot v galeriji), hover-reveal naslov (bottom-left overlay)
  - **Galerija v projektu:** CSS columns masonry (naravna aspect ratija fotk)
  - **Nav:** fixed top, logo-left + category-pills-center + socials-right, hamburger na mobile
  - **Hero (domov):** 4 full-viewport paneli, horizontalno slidanje

---

## ⚙️ ENKRATNE NASTAVITVE (že narejene)

- ✅ GitHub repo setup + auth via macOS Keychain (Personal Access Token)
- ✅ Xcode Command Line Tools nameščeni (`git`, `make`, itd.)
- ✅ Netlify povezan z GitHub repo — auto-deploy on push
- ✅ Netlify MCP connector povezan v Cowork (za direct deploy iz Cowork chatov)
- ✅ Objavi.command je `chmod +x` (izvršljiv)
- ✅ Site je **Public** na Netlify (ne več "private team")

---

## 📊 STATUS PO KATEGORIJAH (6. dec 2026)

| Kategorija | Status | Stvari |
|------------|--------|--------|
| **Domov** | ✅ Live | Karusel štirih kategorij z menjavo fotk |
| **Komercialno** | 🟡 Delno | 1 pravi projekt (Lelosi:Chicline, 25 fotk) + 0 placeholderjev. Potrebuje več projektov. |
| **Dogodki** | ✅ Full | 6 projektov: Naj športnik Kamnik (17), Animabit (12), IR Image (26), KUL petek (22), Narodne noše (33), Pohod ob reki (37). Vsi live. |
| **Šport** | 🔴 Prazen | Samo hero slika. Brez projektov. |
| **Koncerti** | 🟡 V izdelavi | 5 projektnih map v Desktop/PORTFOLIO/KONCERTI/ čaka na objavo preko web UI: Fehtarji (19), UROŠ & TJAŠA ×4 lokacije (~55-67 fotk vsak). ~2GB fotk za procesirati. |

---

## 🔗 SOCIAL LINKI

**Trenutno vsi placeholder `#`** — nujno zamenjati pred javno promocijo strani!

Mesta kjer so social linki v HTML-jih:
- `index.html` (domov) — nav-socials + mobile-menu-socials
- `style.css` ni relevanten (socials so inline SVG)
- Vsak `koncerti/*/index.html`, `dogodki/*/index.html`, itd. — vsak projekt page ima svoje socials v nav (so hardcoded v template-ih)

Za **globalno spremembo** vseh socials hkrati: uredi template v `objavi_web.py` (`nav_socials()` + `mobile_socials()` funkciji → zamenjaj `href="#"` z dejanskimi URL-ji), nato ob naslednji objavi projekta se bo cela kategorija regenerirala. Starejši project index.html pa ohranijo stare `#` dokler ne regeneriraš ročno.

**Boljša alternativa (TODO):** naredi `config.json` z social URL-ji ki jih template bere → ena sprememba povsod.

---

## 🚨 ZNANE TEŽAVE / QUIRKS

1. **macOS Spotlight indexing na SSD** — ko user doda nove fotke v Desktop/PORTFOLIO mapo, Spotlight jih indexira in za ~30 sek blokira file reads. Če skripta pade z "Resource deadlock avoided", počakaj minuto in retry.

2. **iCloud Desktop sync** — če ima user Desktop v iCloudu, novi fajli mogoče niso takoj lokalno. Preveri `stat file.jpg` — če `Blocks: 0`, je cloud stub.

3. **Žzvezdice v imenih map** — Slovene naslov folder-jev (š, č, ž) → slugify funkcija jih transliterira. "NARODNE NOŠE 2025" → slug "narodne-nose-2025". Preveri slug pred pushom, da se ujema z linki v index.html.

4. **Leading whitespace v imenu mape** — enkrat se je zgodilo, da je mapa imela presledek na začetku (" UROŠ & TJAŠA..."). Slugify to pobriše, ampak naslov projekta prikaže leading space. Skripta zdaj `.strip()` pred uporabo.

5. **Big files + sips crash** — originalne Canon R6 fotke (10-15MB) včasih sips ne zmore v enem try-u. Script ima retry 3-krat z backoff.

6. **GitHub Pages deprecated** — stari URL (janursic.github.io/portfolio) morda še kaže staro verzijo. **Disable GitHub Pages** v Settings → Pages → Source: None, da ne confuzira.

7. **Popravki iz oblaka + lokalna mapa (9. 12. 2026)** — če Claude popravlja stran direktno na GitHubu, lokalna mapa zaostane in push iz `objavi_web.py` je bil zavrnjen, vmesnik pa je vseeno javil "Objavljeno". Popravljeno: skripta zdaj pred objavo in pred pushem naredi `git pull --rebase`, ob napaki pa jasno izpiše "NISO na spletu". Backup veja pred združitvijo: `backup-pred-zdruzitvijo-2026-12-09`.

8. **Kategorijske strani so ročno urejene** — na GitHubu so skriti podvojeni projekti (npr. `animabit-zakljucni-nastop`, `naj-sportnik-obcine-kamnik-2025`, `narodne-nose-2025`), `lelosi-lelosport` je prikazan brez fotk. Zato `objavi_web.py` kategorijske strani NE generira več na novo, ampak samo doda/posodobi kartico novega projekta na vrh (`add_card_to_category`). `trgovina-mr-pet-btc` je skrit (podvojen z `mr-pet-btc`), mapa ostaja — čaka Janovo odločitev.

9. **Slugi s šumniki** — macOS da imena razstavljena (NFD), zato so nastali slugi kot `naj-s-portnik-obc-ine`. Popravljeno v `objavi_web.py` (unicodedata normalizacija). Obstoječe pokvarjene mape so ostale (živi linki), brisanje samo z Janovo potrditvijo.

---

## 📅 2027 SPRINT PLAN (december 2026 do januar 2027)

### Preostalo v decembru:
- [ ] **Objavi Koncerti projekte** (5 map × ~55 fotk = ~2GB processing)
- [ ] **Zamenjaj social placeholder linke** z dejanskimi profili
- [ ] **Dodaj manjkajoče Komercialne projekte** (vsaj 2-3 dodatne, da zapolniš grid)
- [ ] **Dodaj vsaj 2-3 Šport projekte** — kategorija je trenutno čisto prazna
- [ ] **Preveri/popravi meta** na 2-3 najpomembnejših projektih (specifični datumi, lokacije, opisi)

### Januar 2027:
- [x] **Custom domena** — janursic.com povezana z Netlify 2026-12-10
- [ ] **Launch email / socials post** strankam in sledilcem
- [ ] **About stran** — zdaj ni je, samo 4 kategorije + home
- [x] **Favicon** — mala ikona za browser tab
- [x] **Open Graph meta** — kako stran izgleda ko se share-a na Facebook/Instagram
- [ ] **Preveri mobile UX** — testiraj na dejanskem telefonu, ne samo browser emulatorju

### Nice-to-have za kasneje:
- [ ] **WebP format konverzija** — dodatnih -30% size vseh fotk
- [ ] **Preview linki** za nove deploy-e (Netlify to podpira iz branch-ov)
- [ ] **config.json za global settings** (social URLs, kontakt email, copyright year)
- [ ] **fswatch daemon** za truly auto-push (zdaj je Objavi.command manual trigger)

---

## 🔌 NETLIFY MCP (že povezan)

Netlify MCP connector je povezan v Cowork. Orodja:
- `netlify-project-services-reader` → get-project, get-projects, get-forms
- `netlify-project-services-updater` → update project settings
- `netlify-deploy-services-reader` → get-deploy info
- `netlify-deploy-services-updater` → **deploy-site** (trigger new deploy)
- `netlify-team-services-reader`
- `netlify-user-services-reader`
- `netlify-observability-services-reader`
- `netlify-extension-services-*`

**Kaj to omogoča:** direct deploy triggers iz Cowork chata brez GitHub push koraka. Še ni v celoti testirano — če potrebno, testirati v naslednji seji.

---

## 💾 POMEMBNE DATOTEKE ZA RAZUMEVANJE

Če hočeš razumeti, kako vse skupaj deluje, preberi po tem vrstnem redu:

1. **`PROJEKT_STATUS.md`** (ta dokument) — big picture
2. **`objavi_web.py`** — aktivna skripta, generira HTML in pusha
3. **`style.css`** — ves dizajn
4. **`index.html`** — home page struktura
5. **`dogodki/naj-sportnik-obcine-kamnik-2025/index.html`** — primer končnega project page-a
6. **`dogodki/index.html`** — primer kategorijskega page-a
7. **`netlify.toml`** — deploy config

---

## 🧠 KLJUČNE ODLOČITVE (zakaj je stvari tako kot je)

- **Postavitev "Zgodba" (gallery.js, 23. 12. 2026):** galerije z vsaj eno pokončno fotko: velika pokončna ob dveh ležečih, vmes vrste ležečih, brez obrezovanja. Potrebuje `width`/`height` na `<img>` (vpiše ju objavi_web.py) in se naloži pred skripto za povečavo. Od 31. 12. 2026 velja tudi za galerije s samimi ležečimi (vrste po tri in dve): v stolpcih se je v Safariju kak stolpec začel 16 px nižje. Vsaka projektna stran mora naložiti gallery.js pred site.js. Nad 1600 px širine dobi blok še tretjo enoto (pokončna ali dve ležeči).

- **Mreža čez cel zaslon (23. 12. 2026):** `.container` nima več omejitve 1400 px; robova sta poravnana z menijem (36 px).

- **Masonry galerija (ne fixed aspect ratio):** user želi da se fotke prikažejo v naravnem razmerju (portret stay portret, landscape stay landscape). CSS columns `column-count: 3` + `break-inside: avoid`.

- **Horizontal 3:2 cover kartice, gap 16px (od 23. 12. 2026, prej 0):** inspirirano z Rok Mlinar portfoliom (https://rokmlinar.com/commercial). User je to eksplicitno izbral.

- **Hover-reveal naslov na kartici:** naslov je skrit v mirovanju, pojavi se on hover (bottom-left overlay + brightness dim na sliki). Na mobile vedno viden pod sliko (ker touch nima hover).

- **Horizontalni hero carousel na domov:** namesto vertikalnega scroll-a. User rekel "bi se lahko scrolalo v stran in ne navzdol". Wheel-to-horizontal mapping za desktop, touch swipe za mobile.

- **Local web UI namesto CLI:** user ne želi Terminal workflow. Dvojni klik na .command → brskalnik → drag-drop UI. Pythonov http.server + vanilla JS, no framework.

- **sips (ne ImageMagick):** macOS native, nič installa. Hitro dovolj za batch resize.

- **Netlify (ne GitHub Pages):** hitrejši deploy (20-30 sek vs 1-2 min), bolj primeren za foto portfolio, boljše cache headers.

- **Kronološki vrstni red (dec 2026):** kartice na kategorijskih straneh so razvrščene od najnovejše do najstarejše po datumu dogodka. Vsaka kartica ima `data-date="LLLL-MM-DD"` (iz EXIF DateTimeOriginal fotk). `objavi_web.py` nov projekt vstavi na pravo mesto; če polje Datum ostane prazno, ga izpolni iz EXIF-a (npr. "JUNIJ 2025"). Za ročno premikanje kartice popravi njen `data-date`.

- **Stran O meni (dec 2026):** `o-meni/` (besedilo, portret, obrazec `povprasevanje` prek Netlify Forms). Gumb »O meni in kontakt« je v menijih vseh strani in v predlogah `objavi_web.py` in `sinhronizacija.py`; slog je v `style.css` in posebej v `index.html`. Zaznava obrazcev mora biti v Netlify vklopljena.

- **No Jekyll/Hugo/Astro:** static HTML je dovolj enostavno in bere se takoj. Build step samo doda friction.

---

## 🔖 OPOMBE ZA PRIHODNJO SEJO

Ko bo user prišel nazaj v nov chat:

1. **Najprej preberi ta PROJEKT_STATUS.md** — razumeš kontekst v 2 min.
2. **Ne zahtevaj od user-ja, da razlaga nazaj** cel workflow — poglej fajle sam.
3. **Workflow za user-ja = minimal friction** — on noče Terminal, noče manual drag-drop v GitHub UI. Objavi.command + web UI je center.
4. **Dizajn je user-jeva močna točka** — on ima okus, zaupaj njegovim odločitvam. Tech odločitve so tvoje.
5. **Jezik:** slovenščina, naraven ton (ne korporaten), kratko in konkretno.
6. **Fotografije so ogromne** — 10-15MB Canon R6 exports so norma. Vedno resize na 2000px / quality 82.
7. **Netlify URL:** `portfolio-uing.netlify.app` — če user kdaj spremeni site name, posodobi `PORTFOLIO_LIVE_URL` v `objavi_web.py`.
8. **GitHub repo:** JanUrsic/portfolio, `main` branch.

---

**Konec dokumenta.** Vprašanja? Pogleda kodo. Če ne razumeš, preberi ta dokument znova. Vse je tu.

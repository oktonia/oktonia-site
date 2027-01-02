#!/usr/bin/env python3
"""Συναρμολόγηση στατικού site Οκτωνιάς από content/pages/*.json + newspaper.json."""
import json, html, re, os, shutil
from pathlib import Path
try:
    from PIL import Image
except ImportError:
    Image = None

ROOT = Path(__file__).resolve().parent.parent
SITE = ROOT/"site"; CONTENT = ROOT/"content"
IMG_SRC = SITE/"assets/img"; IMG_WEB = SITE/"assets/img-web"
IMG_WEB.mkdir(parents=True, exist_ok=True)

def esc(s): return html.escape(s or "", quote=True)

# --- βελτιστοποιημένες εικόνες (max 1600px, JPEG q82) ---
def web_img(name):
    if name.startswith("/"): return name
    src = IMG_SRC/name
    out = IMG_WEB/(Path(name).stem + ".jpg")
    if out.exists() and (not src.exists() or out.stat().st_mtime >= src.stat().st_mtime):
        return f"/assets/img-web/{out.name}"
    if not src.exists() or Image is None: return f"/assets/img-web/{out.name}"
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        try:
            im = Image.open(src).convert("RGB")
            im.thumbnail((1400,1400))
            im.save(out, "JPEG", quality=78, optimize=True)
        except Exception:
            return f"/assets/img/{name}"
    return f"/assets/img-web/{out.name}"

NAV = [("/","Αρχική"),("/istoria/","Ιστορία"),("/axiotheata/","Αξιοθέατα"),
("/syndesmos/","Σύνδεσμος"),("/efimerida/","Εφημερίδα"),("/nea/","Νέα"),
("/arthra/","Άρθρα"),("/videos/","Videos"),("/touristikos-odigos/","Τουριστικός Οδηγός"),
("/plirofories/","Πληροφορίες"),("/epikoinonia/","Επικοινωνία")]

def head(title, desc, path="/"):
    full_title = "Οκτωνιά Ευβοίας — Σύνδεσμος Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή»" if path == "/" else f"{title} — Οκτωνιά Ευβοίας"
    canonical = "https://oktonia.org" + path
    og_image = "https://oktonia.org/assets/img-web/6323774_2_orig.jpg"
    org = {"@context":"https://schema.org","@type":"Organization",
      "name":"Σύνδεσμος Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή»",
      "url":"https://oktonia.org/","email":"info@oktonia.org",
      "address":{"@type":"PostalAddress","addressLocality":"Οκτωνιά","addressRegion":"Εύβοια","addressCountry":"GR"},
      "sameAs":["https://www.facebook.com/oktoniaevias","https://www.instagram.com/oktonia_evias","https://oktonia.substack.com"]}
    graph = [org, {"@context":"https://schema.org","@type":"WebSite","name":"Οκτωνιά Ευβοίας","url":"https://oktonia.org/","inLanguage":"el"}]
    if path == "/":
        graph += [
          {"@context":"https://schema.org","@type":"Event","name":"Τακτική Γενική Συνέλευση Συνδέσμου Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή»",
           "startDate":"2027-01-26T18:30:00+02:00","eventAttendanceMode":"https://schema.org/OfflineEventAttendanceMode",
           "location":{"@type":"Place","name":"Εταιρεία Ελλήνων Λογοτεχνών","address":"Γ. Γενναδίου 8 και Ακαδημίας, Αθήνα"},
           "organizer":{"@type":"Organization","name":org["name"],"url":"https://oktonia.org/"}},
          {"@context":"https://schema.org","@type":"Event","name":"Κοπή πίτας Συνδέσμου Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή»",
           "startDate":"2027-02-14T13:00:00+02:00","eventAttendanceMode":"https://schema.org/OfflineEventAttendanceMode",
           "location":{"@type":"Place","name":"Ταβέρνα «Φωλιά»","address":"Λεωφ. Λαυρίου 200"},
           "organizer":{"@type":"Organization","name":org["name"],"url":"https://oktonia.org/"}}]
    ld = "\n".join(f'<script type="application/ld+json">{json.dumps(g, ensure_ascii=False)}</script>' for g in graph)
    return f"""<!doctype html>
<html lang="el">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(full_title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{canonical}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="Οκτωνιά Ευβοίας">
<meta property="og:locale" content="el_GR">
<meta property="og:title" content="{esc(full_title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{og_image}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(full_title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{og_image}">
{ld}
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&family=Playfair+Display:ital,wght@0,400;0,500;0,600;0,700;1,400;1,500;1,700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/css/style.css?v=20270101i">
</head>
<body>
<a class="skip-link" href="#main">Μετάβαση στο περιεχόμενο</a>
"""

def header(current):
    items = "".join(
        f'<li><a href="{u}"{" aria-current=\"page\"" if u==current else ""}>{t}</a></li>'
        for u,t in NAV)
    mitems = "".join(
        f'<li><a href="{u}"{" aria-current=\"page\"" if u==current else ""}>{t} <span class="nav-num">{i+1:02d}</span></a></li>'
        for i,(u,t) in enumerate(NAV))
    return f"""<header class="site-header"><div class="header-inner">
<div class="header-left"><button class="nav-toggle" type="button" aria-expanded="false" aria-controls="mobile-nav" aria-label="Άνοιγμα μενού"><span class="nt-lines" aria-hidden="true"><i></i><i></i><i></i></span><span class="nt-word" aria-hidden="true">Μενού</span></button></div>
<a class="brand" href="/" aria-label="Οκτωνιά Ευβοίας — Αρχική"><span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 48 48" fill="none"><circle cx="24" cy="24" r="21.5" stroke="currentColor" stroke-width="2.4"/><path d="M10 29 L19 17 L25 24 L29 19 L38 29" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/><circle cx="33.5" cy="13.5" r="2.6" fill="#B97A3F"/><path d="M11 34.5c3-2.2 6-2.2 9 0s6 2.2 9 0 5.4-2 8-.6" stroke="#3E5C76" stroke-width="2.2" stroke-linecap="round"/></svg></span><span class="brand-text"><strong>Οκτωνιά Ευβοίας</strong></span></a>
<div class="header-actions"><a class="btn btn--ghost btn--small header-pill" href="/efimerida/">Εφημερίδα</a><div class="header-social"><a href="https://www.facebook.com/oktoniaevias" target="_blank" rel="noopener" aria-label="Facebook — Οκτωνιά Ευβοίας"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13.5 21v-7h2.4l.4-3h-2.8V9.1c0-.9.3-1.5 1.6-1.5h1.3V4.9c-.3 0-1.1-.1-2-.1-2 0-3.4 1.2-3.4 3.5V11H8.5v3H11v7h2.5z"/></svg></a><a href="https://www.instagram.com/oktonia_evias" target="_blank" rel="noopener" aria-label="Instagram — @oktonia_evias"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 8.8A3.2 3.2 0 1 0 12 15.2 3.2 3.2 0 0 0 12 8.8zm0-2.1a5.3 5.3 0 1 1 0 10.6 5.3 5.3 0 0 1 0-10.6zm6.9-.3a1.2 1.2 0 1 1-2.4 0 1.2 1.2 0 0 1 2.4 0zM12 4.2c2.5 0 2.8 0 3.8.1 2.6.1 3.8 1.3 3.9 3.9 0 1 .1 1.3.1 3.8s0 2.8-.1 3.8c-.1 2.6-1.3 3.8-3.9 3.9-1 .1-1.3.1-3.8.1s-2.8 0-3.8-.1c-2.6-.1-3.8-1.3-3.9-3.9-.1-1-.1-1.3-.1-3.8s0-2.8.1-3.8c.1-2.6 1.3-3.8 3.9-3.9 1-.1 1.3-.1 3.8-.1zM12 2.5c-2.6 0-2.9 0-3.9.1-3.4.2-5.2 2-5.4 5.4 0 1-.1 1.3-.1 4s0 3 .1 4c.2 3.4 2 5.2 5.4 5.4 1 .1 1.3.1 3.9.1s2.9 0 3.9-.1c3.4-.2 5.2-2 5.4-5.4.1-1 .1-1.3.1-4s0-3-.1-4c-.2-3.4-2-5.2-5.4-5.4-1-.1-1.3-.1-3.9-.1z"/></svg></a></div></div>
</div></header>
<nav class="mobile-nav" id="mobile-nav" aria-label="Μενού" aria-hidden="true"><ul>{mitems}</ul>
<p class="mobile-nav-foot">Σύνδεσμος Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή»</p></nav>
<main id="main">
"""

FOOTER = """</main>
<footer class="site-footer"><div class="container"><div class="footer-grid">
<div class="footer-brand">
<a class="brand" href="/" aria-label="Οκτωνιά Ευβοίας — Αρχική"><span class="brand-mark" aria-hidden="true"><svg viewBox="0 0 64 64" aria-hidden="true" focusable="false"><circle cx="32" cy="32" r="29" fill="none" stroke="#c9a86a" stroke-width="2.5"/><circle cx="42" cy="21" r="3.2" fill="#c9a86a"/><path d="M12 40 L25 24 L33 33 L39 27 L52 40" fill="none" stroke="#ece7dd" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/><path d="M14 47 q4.5-4 9 0 t9 0 t9 0 t9 0" fill="none" stroke="#c9a86a" stroke-width="2.6" stroke-linecap="round"/></svg></span><span class="brand-text"><strong>Οκτωνιά Ευβοίας</strong></span></a>
<p>Σύνδεσμος Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή». Η ιστορία, τα νέα και η εφημερίδα του χωριού μας.</p>
<div class="social-row">
<a href="https://www.facebook.com/oktoniaevias" target="_blank" rel="noopener" aria-label="Facebook — Οκτωνιά Ευβοίας"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M13.5 21v-7h2.4l.4-3h-2.8V9.1c0-.9.3-1.5 1.6-1.5h1.3V4.9c-.3 0-1.1-.1-2-.1-2 0-3.4 1.2-3.4 3.5V11H8.5v3H11v7h2.5z"/></svg></a>
<a href="https://www.instagram.com/oktonia_evias" target="_blank" rel="noopener" aria-label="Instagram — @oktonia_evias"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M12 8.8A3.2 3.2 0 1 0 12 15.2 3.2 3.2 0 0 0 12 8.8zm0-2.1a5.3 5.3 0 1 1 0 10.6 5.3 5.3 0 0 1 0-10.6zm6.9-.3a1.2 1.2 0 1 1-2.4 0 1.2 1.2 0 0 1 2.4 0zM12 4.2c2.5 0 2.8 0 3.8.1 2.6.1 3.8 1.3 3.9 3.9 0 1 .1 1.3.1 3.8s0 2.8-.1 3.8c-.1 2.6-1.3 3.8-3.9 3.9-1 .1-1.3.1-3.8.1s-2.8 0-3.8-.1c-2.6-.1-3.8-1.3-3.9-3.9-.1-1-.1-1.3-.1-3.8s0-2.8.1-3.8c.1-2.6 1.3-3.8 3.9-3.9 1-.1 1.3-.1 3.8-.1zM12 2.5c-2.6 0-2.9 0-3.9.1-3.4.2-5.2 2-5.4 5.4 0 1-.1 1.3-.1 4s0 3 .1 4c.2 3.4 2 5.2 5.4 5.4 1 .1 1.3.1 3.9.1s2.9 0 3.9-.1c3.4-.2 5.2-2 5.4-5.4.1-1 .1-1.3.1-4s0-3-.1-4c-.2-3.4-2-5.2-5.4-5.4-1-.1-1.3-.1-3.9-.1z"/></svg></a>
</div></div>
<nav aria-label="Πλοήγηση υποσέλιδου"><h3 class="footer-title">Πλοήγηση</h3><ul class="footer-links">
<li><a href="/istoria/">Ιστορία</a></li><li><a href="/axiotheata/">Αξιοθέατα</a></li>
<li><a href="/syndesmos/">Σύνδεσμος</a></li><li><a href="/touristikos-odigos/">Τουριστικός Οδηγός</a></li>
<li><a href="/plirofories/">Πληροφορίες</a></li></ul></nav>
<nav aria-label="Ενημέρωση υποσέλιδου"><h3 class="footer-title">Ενημέρωση</h3><ul class="footer-links">
<li><a href="/nea/">Νέα &amp; Ανακοινώσεις</a></li><li><a href="/efimerida/">Εφημερίδα — Αρχείο τευχών</a></li>
<li><a href="/arthra/">Άρθρα</a></li><li><a href="/videos/">Videos</a></li>
<li><a href="/epikoinonia/">Επικοινωνία</a></li></ul></nav>
</div>
<div class="footer-bottom"><span>© <span data-year>2026</span> Σύνδεσμος Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή»</span><span>Οκτωνιά Ευβοίας, Ελλάδα</span></div>
</div></footer>
<script src="/assets/js/main.js?v=20270101i" defer></script>
<script src="/assets/js/motion.js?v=20270101i" defer></script>
<script src="/assets/js/reader.js?v=20270101i" defer></script>
</body></html>
"""

NEWSLETTER = """<section class="section"><div class="container"><div class="newsletter">
<span class="eyebrow">Ενημέρωση</span>
<h2>Τα νέα της Οκτωνιάς στο email σας</h2>
<p>Οι ανακοινώσεις του Συνδέσμου και τα νέα του χωριού, απευθείας στα εισερχόμενά σας. Δωρεάν, χωρίς spam.</p>
<div class="newsletter-embed"><iframe src="https://oktonia.substack.com/embed" title="Εγγραφή στο newsletter της Οκτωνιάς" loading="lazy"></iframe></div>
</div></div></section>"""

def load(slug):
    return json.loads((CONTENT/"pages"/f"{slug}.json").read_text())

def clean_title(t):
    t = re.sub(r"\s*-\s*Οκτωνιά Ευβοίας\s*$","",t or "")
    t = re.sub(r"^Οκτωνιά Ευβοίας\s*\|\s*","",t)
    return t.strip() or "Οκτωνιά Ευβοίας"

def para_html(text):
    parts = [p.strip() for p in text.split("\n") if p.strip()]
    return "".join(f"<p>{esc(p)}</p>" for p in parts)

def blocks_html(blocks, skip_first_heading=False, gallery_images=False):
    out=[]; skipped=False; img_run=[]
    def flush_gallery():
        if img_run:
            items="".join(
                f'<button class="gallery-item" type="button" data-lightbox data-full="{web_img(b["src"])}" data-caption="{esc(b.get("caption") or b.get("alt") or "")}">'
                f'<img src="{web_img(b["src"])}" alt="{esc(b.get("alt") or "Φωτογραφία από την Οκτωνιά Ευβοίας")}" loading="lazy">'
                + (f'<figcaption>{esc(b["caption"])}</figcaption>' if b.get("caption") else "") + "</button>"
                for b in img_run)
            out.append(f'<div class="gallery">{items}</div>'); img_run.clear()
    for b in blocks:
        t=b["type"]
        if t=="image" and gallery_images:
            img_run.append(b); continue
        flush_gallery()
        if t=="heading":
            if skip_first_heading and not skipped: skipped=True; continue
            lvl=min(max(b.get("level",2),2),4)
            out.append(f"<h{lvl}>{esc(b['text'])}</h{lvl}>")
        elif t=="paragraph":
            if re.fullmatch(r"\d{1,2}/\d{1,2}/\d{4}", b["text"].strip()): continue
            out.append(para_html(b["text"]))
        elif t=="image":
            cap=f'<figcaption>{esc(b["caption"])}</figcaption>' if b.get("caption") else ""
            out.append(f'<figure><button class="gallery-item" type="button" data-lightbox data-full="{web_img(b["src"])}" data-caption="{esc(b.get("caption") or "")}"><img src="{web_img(b["src"])}" alt="{esc(b.get("alt") or "Φωτογραφία από την Οκτωνιά Ευβοίας")}" loading="lazy"></button>{cap}</figure>')
        elif t=="youtube":
            out.append(f'<div class="video-embed"><iframe src="https://www.youtube-nocookie.com/embed/{esc(b["video_id"])}" title="Video — Οκτωνιά Ευβοίας" loading="lazy" allowfullscreen></iframe></div>')
        elif t=="list":
            out.append("<ul>"+"".join(f"<li>{esc(i)}</li>" for i in b.get("items",[]))+"</ul>")
        elif t=="quote":
            out.append(f"<blockquote>{esc(b['text'])}</blockquote>")
        elif t=="link":
            href=b.get("href","")
            if "weebly.com" in href: continue
            out.append(f'<p><a href="{esc(href)}">{esc(b["text"])}</a></p>')
    flush_gallery()
    return "\n".join(out)

def write_page(rel, title, desc, current, body):
    p = SITE/rel; p.parent.mkdir(parents=True, exist_ok=True)
    path = "/" if rel == "index.html" else "/" + rel.removesuffix("index.html")
    p.write_text(head(title,desc,path)+header(current)+body+FOOTER)
    return rel

HEADER_PHOTOS = {
 "axiotheata": ("header-axiotheata.jpg","Η Οκτωνιά απλωμένη στους πρόποδες του βουνού, με θέα προς τα χωριά της Κύμης."),
 "istoria": ("header-istoria.jpg","Άποψη της Οκτωνιάς το 1920, φωτογραφία του Γεώργιου Βαφιαδάκη."),
 "touristikos-odigos": ("header-touristikos-odigos.jpg","Η παραλία στο Καλάμι, με τον επιβλητικό βράχο και τα καταγάλανα νερά."),
 "efimerida": ("header-efimerida.jpg","Το χωριό την άνοιξη, με θέα προς τη θάλασσα."),
 "nea": ("header-nea.jpg","Στιγμιότυπο από το πανηγύρι του χωριού."),
 "arthra": ("header-arthra.jpg","Οι τρεις από τις τέσσερις συνοικίες του χωριού, σε πρώτο πλάνο τ’ Αλώνια, πίσω αριστερά το Κατωχώρι και δεξιά στο βάθος η Παναγιά."),
 "syndesmos": ("header-syndesmos.jpg","Στιγμιότυπο από την ετήσια χοροεσπερίδα του Συνδέσμου."),
 "plirofories": ("header-plirofories.jpg","Η Οκτωνιά ντυμένη στα λευκά, τον Ιανουάριο του 2017."),
 "videos": ("header-videos.jpg","Ο ναός του Αγίου Αθανασίου, μια έναστρη νύχτα καλοκαιριού."),
 "epikoinonia": ("header-epikoinonia.jpg","Η Οκτωνιά απλωμένη στην καταπράσινη πλαγιά του λόφου, στους πρόποδες του Καλλιμανιού."),
}
def page_hero(title, eyebrow, img=None, alt="", photo=None):
    if photo and photo in HEADER_PHOTOS:
        f, a = HEADER_PHOTOS[photo]
        media = f'<div class="hero-media"><img src="/assets/img-web/{f}" alt="{esc(a)}" fetchpriority="high"></div>'
        return f"""<section class="page-hero page-hero--photo">{media}<div class="hero-content">
<span class="eyebrow">[ {esc(eyebrow)} ]</span><h1>{esc(title)}</h1></div></section>"""
    media = f'<div class="hero-media"><img src="{web_img(img)}" alt="{esc(alt)}" fetchpriority="high"></div>' if img else ""
    return f"""<section class="page-hero">{media}<div class="hero-content">
<span class="eyebrow">{esc(eyebrow)}</span><h1>{esc(title)}</h1></div></section>"""

def first_image(page):
    for b in page["blocks"]:
        if b["type"]=="image": return b["src"], b.get("alt","")
    return None,""

def excerpt(page, n=160):
    for b in page["blocks"]:
        if b["type"]=="paragraph" and len(b["text"])>60:
            t=" ".join(b["text"].split())
            return t[:n].rsplit(" ",1)[0]+"…" if len(t)>n else t
    return ""

pages_made=[]

# ---------- Αρχική (λιτή, ύφος Γ) ----------
idx = load("index"); sights = load("sights")
hero_src, hero_alt = first_image(sights)
welcome = excerpt(idx, 420)
home_body = f"""<section class="terra-hero">
<video class="hero-video" autoplay muted loop playsinline preload="metadata" poster="/assets/video/oktonia-hero-poster.jpg" aria-hidden="true" tabindex="-1"><source src="/assets/video/oktonia-hero.mp4" type="video/mp4"></video>
<div class="hero-shade" aria-hidden="true"></div>
<button class="hero-pause" id="hero-pause" type="button" aria-label="Παύση βίντεο"><span aria-hidden="true">❚❚</span></button>
<div class="container hero-foot">
<div class="hero-title">
<span class="eyebrow eyebrow--light" data-reveal>Σύνδεσμος Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή»</span>
<h1 class="split-words">Οκτωνιά<span class="hero-municipality">[ Δήμος Κύμης - Αλιβερίου ]</span><span class="h1-line">ανάμεσα στο <em>βουνό</em> και το Αιγαίο</span></h1>
</div>
<div class="hero-side" data-reveal style="--d:650ms">
<p>Ένα ημιορεινό χωριό στην ανατολική Εύβοια, πάνω από τον κόλπο της Κύμης — στους πρόποδες του Καλλιμανιού, ανάμεσα στα πλατάνια, τις βρύσες και τις παραλίες του Αιγαίου.</p>
<div class="hero-cta">
<a class="btn btn--light" href="/axiotheata/">Ανακαλύψτε το χωριό</a>
<a class="btn btn--glass" href="/istoria/">Η ιστορία του χωριού</a>
</div>
</div>
</div>
</section>

<section class="section"><div class="container">
<span class="num-label" data-reveal><b>01</b> Το χωριό</span>
<div class="intro-grid">
<h2 class="split-words">Ένα χωριό, <em>δύο τοπία.</em></h2>
<div data-reveal>
<p class="lead">Από την αρχαία Οιχαλία και τους πειρατές, ως το σημερινό χωριό στους πρόποδες του Καλλιμανιού.</p>
<p class="muted">Εκκλησίες, βρύσες, το Κάστρο και σπήλαια από τη μια· οι παραλίες της Μουρτερής και του Αγίου Μερκουρίου από την άλλη. Ανάμεσά τους, πλατάνια και τρεχούμενα νερά που ενώνουν το βουνό με τη θάλασσα.</p>
</div>
</div>
<div class="figures" data-reveal>
<div class="figure"><b>400</b><span>μέτρα υψόμετρο, κατά μέσο όρο</span></div>
<div class="figure"><b>750</b><span>μέτρα η κορυφή του Καλλιμανιού</span></div>
<div class="figure"><b>10</b><span>περίπου χιλιόμετρα ακτές στο Αιγαίο</span></div>
<div class="figure"><b>7</b><span>παραλίες στις ακτές του χωριού</span></div>
</div>
</div></section>

<section class="section section--tight"><div class="container">
<span class="num-label" data-reveal><b>02</b> Ανακαλύψτε</span>
<div class="index-list">
<a class="index-row" href="/axiotheata/">
<span class="index-num">[ 01 ]</span>
<span class="index-main"><strong>Αξιοθέατα</strong><span>Εκκλησίες, βρύσες, το Κάστρο, σπήλαια και οι παραλίες της Μουρτερής και του Αγίου Μερκουρίου.</span></span>
<span class="index-thumb"><img src="{web_img('6323774_2_orig.jpg')}" alt="Η Οκτωνιά απλωμένη στους πρόποδες του βουνού, με θέα προς τα χωριά της Κύμης." loading="lazy"></span>
<span class="index-arr" aria-hidden="true">→</span></a>
<a class="index-row" href="/istoria/">
<span class="index-num">[ 02 ]</span>
<span class="index-main"><strong>Ιστορία</strong><span>Από την αρχαία Οιχαλία και τους πειρατές, ως το σημερινό χωριό στους πρόποδες του Καλλιμανιού.</span></span>
<span class="index-thumb"><img src="{web_img('3990367_orig.jpg')}" alt="Το χωριό την άνοιξη γίνεται ακόμα πιο ωραίο." loading="lazy"></span>
<span class="index-arr" aria-hidden="true">→</span></a>
<a class="index-row" href="/touristikos-odigos/">
<span class="index-num">[ 03 ]</span>
<span class="index-main"><strong>Τουριστικός Οδηγός</strong><span>Μια γνωριμία με το χωριό, τις παραλίες και τα μονοπάτια του — ξεφυλλίστε τον ή κατεβάστε τον.</span></span>
<span class="index-thumb"><img src="{web_img('4869896_orig.jpg')}" alt="Ο όμορφος οικισμός της Μουρτερής." loading="lazy"></span>
<span class="index-arr" aria-hidden="true">→</span></a>
</div>
</div></section>

<section class="section section--alt">
<div class="container">
<div class="carousel-head">
<div>
<span class="num-label" data-reveal><b>03</b> Εικόνες</span>
<h2 class="split-words" style="margin-top:16px">Το χωριό, <em>καρέ καρέ</em></h2>
</div>
<div class="carousel-btns" data-reveal>
<button type="button" id="strip-pause" aria-label="Παύση κίνησης φωτογραφιών" aria-pressed="false"><span aria-hidden="true">❚❚</span></button>
</div>
</div>
</div>
<div class="strip" data-reveal><div class="strip-track"><a class="slide" href="/axiotheata/"><img src="{web_img('2923276_orig.jpg')}" alt="Η Οκτωνιά απλωμένη στην καταπράσινη πλαγιά του λόφου, στους πρόποδες του βουνού Καλλιμάνι." loading="lazy"><span class="slide-body"><span class="gc-num">[ 01 ]</span><strong>Στους πρόποδες του Καλλιμανιού</strong><span>Το χωριό απλωμένο στην καταπράσινη πλαγιά, πάνω από τον κόλπο της Κύμης.</span></span></a><a class="slide" href="/axiotheata/"><img src="{web_img('1416537462_2.png')}" alt="Η συναρπαστική θέα από την κορυφή του βουνού «Καλλιμάνι»." loading="lazy"><span class="slide-body"><span class="gc-num">[ 02 ]</span><strong>Από την κορυφή του Καλλιμανιού</strong><span>Η συναρπαστική θέα από την κορυφή του βουνού.</span></span></a><a class="slide" href="/axiotheata/"><img src="{web_img('618544_orig.jpg')}" alt="Ο Άγιος Αθανάσιος καλωσορίζει στην είσοδο του χωριού." loading="lazy"><span class="slide-body"><span class="gc-num">[ 03 ]</span><strong>Ο Άγιος Αθανάσιος</strong><span>Καλωσορίζει στην είσοδο του χωριού.</span></span></a><a class="slide" href="/plirofories/"><img src="{web_img('9084542_orig.jpg')}" alt="Η Βρύση Σκούρα" loading="lazy"><span class="slide-body"><span class="gc-num">[ 04 ]</span><strong>Η Βρύση Σκούρα</strong><span>Από τις ιστορικές βρύσες του χωριού.</span></span></a><a class="slide" href="/axiotheata/"><img src="{web_img('3394581_orig.jpg')}" alt="Ο παλιός ανεμόμυλος" loading="lazy"><span class="slide-body"><span class="gc-num">[ 05 ]</span><strong>Ο παλιός ανεμόμυλος</strong><span>Σημάδι μιας άλλης εποχής, πάνω από το χωριό.</span></span></a><a class="slide" href="/axiotheata/"><img src="{web_img('3943539_orig.jpg')}" alt="Αμέτρητες αποχρώσεις του πράσινου και στο βάθος η συνοικία Παναγιά." loading="lazy"><span class="slide-body"><span class="gc-num">[ 06 ]</span><strong>Προς τη συνοικία Παναγιά</strong><span>Αμέτρητες αποχρώσεις του πράσινου.</span></span></a><a class="slide" href="/axiotheata/" aria-hidden="true" tabindex="-1"><img src="{web_img('2923276_orig.jpg')}" alt="" loading="lazy"><span class="slide-body"><span class="gc-num">[ 01 ]</span><strong>Στους πρόποδες του Καλλιμανιού</strong><span>Το χωριό απλωμένο στην καταπράσινη πλαγιά, πάνω από τον κόλπο της Κύμης.</span></span></a><a class="slide" href="/axiotheata/" aria-hidden="true" tabindex="-1"><img src="{web_img('1416537462_2.png')}" alt="" loading="lazy"><span class="slide-body"><span class="gc-num">[ 02 ]</span><strong>Από την κορυφή του Καλλιμανιού</strong><span>Η συναρπαστική θέα από την κορυφή του βουνού.</span></span></a><a class="slide" href="/axiotheata/" aria-hidden="true" tabindex="-1"><img src="{web_img('618544_orig.jpg')}" alt="" loading="lazy"><span class="slide-body"><span class="gc-num">[ 03 ]</span><strong>Ο Άγιος Αθανάσιος</strong><span>Καλωσορίζει στην είσοδο του χωριού.</span></span></a><a class="slide" href="/plirofories/" aria-hidden="true" tabindex="-1"><img src="{web_img('9084542_orig.jpg')}" alt="" loading="lazy"><span class="slide-body"><span class="gc-num">[ 04 ]</span><strong>Η Βρύση Σκούρα</strong><span>Από τις ιστορικές βρύσες του χωριού.</span></span></a><a class="slide" href="/axiotheata/" aria-hidden="true" tabindex="-1"><img src="{web_img('3394581_orig.jpg')}" alt="" loading="lazy"><span class="slide-body"><span class="gc-num">[ 05 ]</span><strong>Ο παλιός ανεμόμυλος</strong><span>Σημάδι μιας άλλης εποχής, πάνω από το χωριό.</span></span></a><a class="slide" href="/axiotheata/" aria-hidden="true" tabindex="-1"><img src="{web_img('3943539_orig.jpg')}" alt="" loading="lazy"><span class="slide-body"><span class="gc-num">[ 06 ]</span><strong>Προς τη συνοικία Παναγιά</strong><span>Αμέτρητες αποχρώσεις του πράσινου.</span></span></a></div></div>
</section>

<section class="section"><div class="container">
<div class="issue-editorial">
<div>
<span class="num-label" data-reveal><b>04</b> Η εφημερίδα</span>
<h2 class="split-words" style="margin-top:18px">Η «Φωνή<br><em>της Οκτωνιάς».</em></h2>
<p data-reveal>Η εφημερίδα του Συνδέσμου είναι ένα κομμάτι της ζωής του χωριού: τα τεύχη της, από το 1980 έως σήμερα, κρατούν ζωντανή τη μνήμη της Οκτωνιάς και των ανθρώπων της, όπου κι αν βρίσκονται.</p>
<div class="btn-row" data-reveal>
<a class="btn btn--primary" href="/efimerida/">Δείτε την εφημερίδα</a>
<a class="btn btn--ghost" href="/syndesmos/">Ο Σύνδεσμος</a>
</div>
</div>
<div class="cover-stage" data-reveal>
<a class="cover-card" href="/efimerida/tefchos-197/" aria-label="Η Φωνή της Οκτωνιάς, τεύχος 197 — διαβάστε το online">
<img src="/assets/img-web/tefchos-197.jpg" alt="Εξώφυλλο της Φωνής της Οκτωνιάς, τεύχος 197" loading="lazy"></a>
<span class="cover-chip">Διαβάζεται <b>online</b></span>
</div>
</div>
</div></section>
{NEWSLETTER}"""
pages_made.append(write_page("index.html","Αρχική",
 "Η Οκτωνιά Ευβοίας: ιστορία, αξιοθέατα, νέα του Συνδέσμου Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή» και το αρχείο της εφημερίδας «Η Φωνή της Οκτωνιάς».",
 "/", home_body))

# ---------- Απλές σελίδες περιεχομένου ----------
SIMPLE = [
 ("history","istoria/index.html","Ιστορία","Ιστορία","/istoria/",True),
 ("sights","axiotheata/index.html","Αξιοθέατα","Αξιοθέατα","/axiotheata/",True),
 ("informations","plirofories/index.html","Πληροφορίες & Προτάσεις","Πληροφορίες","/plirofories/",False),
]
for slug,rel,title,eyebrow,cur,gallery in SIMPLE:
    pg=load(slug); img,alt=first_image(pg)
    body=page_hero(title,eyebrow,photo={"history":"istoria","sights":"axiotheata","informations":"plirofories"}[slug])+f'<section class="section"><div class="container"><div class="prose">{blocks_html(pg["blocks"],gallery_images=gallery)}</div></div></section>'
    pages_made.append(write_page(rel,title,excerpt(pg) or title,cur,body))

# Σύνδεσμος — σωστός τίτλος + σημείωση Δ.Σ. προς επιβεβαίωση
pg=load("sindesmos")
body=page_hero("Ο Σύνδεσμος","Σύνδεσμος Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή»",photo="syndesmos")+f"""<section class="section"><div class="container"><div class="prose">
{blocks_html(pg["blocks"])}
<p class="muted small"><em>Σημείωση: η παραπάνω σύνθεση Διοικητικού Συμβουλίου προέρχεται από τις εκλογές της 23/01/2019 και θα επικαιροποιηθεί μετά τις εκλογές της Γενικής Συνέλευσης της 26/01/2027.</em></p>
</div></div></section>"""
pages_made.append(write_page("syndesmos/index.html","Σύνδεσμος",
 "Ο Σύνδεσμος Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή»: σκοπός, καταστατικό και Διοικητικό Συμβούλιο.",
 "/syndesmos/",body))

# Τουριστικός Οδηγός
pg=load("tourist_guide")
body=page_hero("Τουριστικός Οδηγός","Επισκεφθείτε την Οκτωνιά",photo="touristikos-odigos")+f"""<section class="section"><div class="container"><div class="prose">
<p>Ο τουριστικός οδηγός της Οκτωνιάς, με την ιστορία, το φυσικό τοπίο και τα αξιοθέατα του χωριού και της ευρύτερης περιοχής, σε μορφή PDF.</p>
<div class="pdf-reader-head"><strong>Ξεφυλλίστε τον οδηγό</strong><a class="btn btn--primary" href="/assets/docs/oktonia-tourist-guide-2016.pdf" data-pdf-download data-filename="oktonia-tourist-guide-2016.pdf">Κατεβάστε τον οδηγό (PDF, 2016)</a></div>
<div class="flipbook" data-flipbook data-pdf="/assets/docs/oktonia-tourist-guide-2016.pdf" data-filename="oktonia-tourist-guide-2016.pdf" data-title="Τουριστικός Οδηγός Οκτωνιάς" data-aspect="1.45"></div>
<p>Για μια πρώτη γεύση, δείτε επίσης τα <a href="/axiotheata/">αξιοθέατα</a> και τις <a href="/plirofories/">πληροφορίες &amp; προτάσεις</a> για διαμονή και φαγητό.</p>
</div></div></section>"""
pages_made.append(write_page("touristikos-odigos/index.html","Τουριστικός Οδηγός",
 "Τουριστικός οδηγός Οκτωνιάς Ευβοίας σε PDF: ιστορία, φυσικό τοπίο και αξιοθέατα.",
 "/touristikos-odigos/",body))

# Videos
pg=load("videos")
vids=[]
seen=set()
for b in pg["blocks"]:
    if b["type"]=="youtube" and b["video_id"] not in seen:
        seen.add(b["video_id"]); vids.append(b)
for extra in ["IvZmxvCZyE4"]:
    if extra not in seen: vids.append({"video_id":extra})
body=page_hero("Videos","Η Οκτωνιά σε εικόνα",photo="videos")+ '<section class="section"><div class="container">' + "".join(
 f'<div class="video-embed"><iframe src="https://www.youtube-nocookie.com/embed/{v["video_id"]}" title="Video — Οκτωνιά Ευβοίας" loading="lazy" allowfullscreen></iframe></div>'
 for v in vids) + "</div></section>"
pages_made.append(write_page("videos/index.html","Videos",
 "Βίντεο από την Οκτωνιά Ευβοίας: οδοιπορικά και εικόνες του χωριού.","/videos/",body))

# Επικοινωνία + newsletter
body=page_hero("Επικοινωνία","Μιλήστε μαζί μας",photo="epikoinonia")+f"""<section class="section"><div class="container"><div class="prose">
<p>Σύνδεσμος Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή»</p>
<p>Email: <a href="mailto:info@oktonia.org">info@oktonia.org</a></p>
<form class="contact-form" id="contact-form" action="https://api.web3forms.com/submit" method="POST">
<input type="hidden" name="access_key" value="b4dbadbe-e11b-4715-a0a1-8c9ee5ed26db">
<input type="hidden" name="redirect" value="https://oktonia.org/epikoinonia/?sent=1">
<input type="hidden" name="from_name" value="oktonia.org — Φόρμα επικοινωνίας">
<input type="hidden" name="subject" value="[oktonia.org] Μήνυμα από τη φόρμα επικοινωνίας">
<label>Ονοματεπώνυμο<input type="text" name="name" required autocomplete="name"></label>
<label>Email<input type="email" name="email" required autocomplete="email"></label>
<label>Θέμα<input type="text" name="thema"></label>
<label>Μήνυμα<textarea name="message" rows="6" required></textarea></label>
<input type="text" name="botcheck" class="hp" tabindex="-1" autocomplete="off" aria-hidden="true">
<button class="btn btn--primary" type="submit">Αποστολή</button>
<p class="form-status" role="status" aria-live="polite"></p>
</form>
<script>if(new URLSearchParams(location.search).get('sent')){{document.querySelector('.form-status').textContent='Το μήνυμά σας στάλθηκε. Ευχαριστούμε!';}}</script>
<div class="video-embed"><iframe src="https://www.google.com/maps?q=%CE%9F%CE%BA%CF%84%CF%89%CE%BD%CE%B9%CE%AC+%CE%95%CF%85%CE%B2%CE%BF%CE%AF%CE%B1%CF%82&output=embed" title="Χάρτης — Οκτωνιά Ευβοίας" loading="lazy"></iframe></div>
</div></div></section>{NEWSLETTER}"""
pages_made.append(write_page("epikoinonia/index.html","Επικοινωνία",
 "Επικοινωνία με τον Σύνδεσμο Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή» και εγγραφή στο newsletter.",
 "/epikoinonia/",body))

# ---------- Εφημερίδα + αρχείο ----------
news_archive=json.loads((CONTENT/"newspaper.json").read_text())
latest=None
for dec in news_archive:
    for i in dec["issues"]:
        if "197" in i["title"]: latest=i
FILE_EXCEPTIONS={"80-81-82-83":"80-81","94-95-96-97":"94-95"}
reader_issues=[]
decades_html=""
for dec in reversed(news_archive):
    items=""
    for i in reversed(dec["issues"]):
        m=re.search(r"Φύλλο\s*\(?([\d\-–]+)\)?\s*(.*)",i["title"])
        num=(m.group(1) if m else "—").replace("–","-"); when=m.group(2) if m else i["title"]
        file=FILE_EXCEPTIONS.get(num,num)
        route=num
        if when.strip().startswith("Β ") and num=="150-152":
            file="150-152Β"; route="150-152b"
        reader_issues.append((route,file,num,when.strip()))
        items+=f'<a class="archive-item" href="/efimerida/tefchos-{route}/" aria-label="Τεύχος {esc(num)}, {esc(when)} — ξεφυλλίστε το online"><span class="num">{esc(num)}</span><span class="when">{esc(when)}</span><span class="fmt">Ξεφύλλισμα</span></a>'
    if dec["decade"]=="1991–2000":
        items+='<span class="archive-item is-missing"><span class="num">93</span><span class="when">Λείπει από το αρχείο</span><span class="fmt">—</span></span>'
    if dec["decade"]=="2011–2020":
        items+='<span class="archive-item is-missing"><span class="num">155</span><span class="when">Λείπει από το αρχείο</span><span class="fmt">—</span></span>'
    decades_html+=f'<section class="archive-decade"><div class="archive-decade-head"><h2>{dec["decade"]}</h2><span class="muted">{len(dec["issues"])} αρχεία PDF</span></div><div class="archive-grid">{items}</div></section>'

cms_tefchi=[]
tdir=CONTENT/"tefchi"
if tdir.exists():
    for f in sorted(tdir.glob("*.json")):
        t=json.loads(f.read_text()); num=str(t["number"]); when=f"{t.get('month','')} {t.get('year','')}".strip()
        reader_issues.append((num, num, num, when)); cms_tefchi.append((num,when,t.get("pdf_url") or f"https://archive.oktonia.org/tefchos-{num}.pdf"))
if cms_tefchi:
    items="".join(f'<a class="archive-item" href="/efimerida/tefchos-{n}/"><span class="num">{esc(n)}</span><span class="when">{esc(w)}</span><span class="fmt">Ξεφύλλισμα</span></a>' for n,w,u in reversed(cms_tefchi))
    decades_html=f'<section class="archive-decade"><div class="archive-decade-head"><h2>Νέα τεύχη</h2></div><div class="archive-grid">{items}</div></section>'+decades_html
body=page_hero("Η Φωνή της Οκτωνιάς","Εφημερίδα του Συνδέσμου · από το 1980",photo="efimerida")+f"""
<section class="section"><div class="container">
<div class="grid grid--2">
<article class="card issue-card"><div class="issue-cover"><img src="/assets/img-web/tefchos-197.jpg" alt="Εξώφυλλο τεύχους 197" loading="lazy"></div>
<div class="card-body"><span class="tag">Τελευταίο τεύχος</span><div class="issue-num">Τεύχος 197</div>
<p>Δεκέμβριος 2026 — πρόσκληση στη Γενική Συνέλευση της 26/01/2027, κοπή της πίτας στις 14/02/2027 και νέα από το χωριό.</p>
<div class="card-foot"><span class="muted small">PDF</span><a class="card-link" href="/efimerida/tefchos-197/">Ξεφυλλίστε το</a></div></div></article>
<div><span class="eyebrow">Αρχείο</span><h2>136 τεύχη, 46 χρόνια</h2>
<p>Από το πρώτο φύλλο του Μαΐου 1980 μέχρι σήμερα. Πολλά παλαιότερα τεύχη είναι συνδυασμένα σε ένα PDF. Τα τεύχη <strong>93</strong> και <strong>155</strong> λείπουν ακόμη από το ψηφιακό αρχείο — αν τα έχετε σε χαρτί, επικοινωνήστε μαζί μας.</p>
</div>
</div>
<div class="pdf-reader-head"><strong>Ξεφυλλίστε το τεύχος 197</strong><a class="btn btn--primary" href="https://archive.oktonia.org/tefchos-197.pdf" data-pdf-download data-filename="tefchos-197.pdf">Κατεβάστε το PDF</a></div>
<div class="flipbook" data-flipbook data-pdf="https://archive.oktonia.org/tefchos-197.pdf" data-filename="tefchos-197.pdf" data-title="Τεύχος 197" data-aspect="0.71"></div>
{decades_html}
</div></section>{NEWSLETTER}"""
pages_made.append(write_page("efimerida/index.html","Εφημερίδα — Αρχείο τευχών",
 "«Η Φωνή της Οκτωνιάς»: το τελευταίο τεύχος 197 και το πλήρες αρχείο 136 τευχών από το 1980.",
 "/efimerida/",body))

# Σελίδες reader ανά τεύχος
for route,file,num,when in reader_issues:
    pdf_url=next((u for n,w,u in cms_tefchi if n==route), f"https://archive.oktonia.org/tefchos-{file}.pdf")
    rbody=page_hero(f"Τεύχος {num}",f"Η Φωνή της Οκτωνιάς · {when}")+f"""
<section class="section"><div class="container">
<p><a class="card-link" href="/efimerida/">← Επιστροφή στο αρχείο τευχών</a></p>
<div class="pdf-reader-head"><strong>Ξεφυλλίστε το τεύχος {esc(num)}</strong><a class="btn btn--primary" href="{pdf_url}" data-pdf-download data-filename="tefchos-{esc(file)}.pdf">Κατεβάστε το PDF</a></div>
<div class="flipbook" data-flipbook data-pdf="{pdf_url}" data-filename="tefchos-{esc(file)}.pdf" data-title="Τεύχος {esc(num)}" data-aspect="0.71"></div>
</div></section>"""
    pages_made.append(write_page(f"efimerida/tefchos-{route}/index.html",f"Τεύχος {num} — Η Φωνή της Οκτωνιάς",
     f"«Η Φωνή της Οκτωνιάς», τεύχος {num} ({when}): ξεφυλλίστε το online ή κατεβάστε το σε PDF.",
     "/efimerida/",rbody))

# ---------- Νέα & Άρθρα ----------
def collection(prefix, rel_list, title, eyebrow, current, desc):
    files=sorted((CONTENT/"pages").glob(prefix+"-*.json"))
    posts=[]
    for f in files:
        pg=json.loads(f.read_text())
        slug=f.stem[len(prefix)+1:].strip("-") or "post"
        posts.append((pg.get("date") or "", slug, pg))
    cms_dir = CONTENT/rel_list
    if cms_dir.exists():
        for f in sorted(cms_dir.glob("*.json")):
            pg=json.loads(f.read_text())
            blocks=[]
            if pg.get("image"): blocks.append({"type":"image","src":pg["image"],"alt":pg.get("image_caption","")})
            import html as _html
            for para in re.split(r"\n\s*\n", _html.unescape(pg.get("body",""))):
                para=para.strip()
                if not para: continue
                if para.startswith("## "): blocks.append({"type":"heading","level":2,"text":para[3:]})
                else: blocks.append({"type":"paragraph","text":para.replace("**","")})
            pg=dict(pg); pg["blocks"]=blocks
            _d=(pg.get("date") or "")[:10]
            if "/" in _d:
                _a=_d.split("/"); _d=f"{_a[2]}-{_a[1]}-{_a[0]}" if len(_a)==3 else _d
            posts.append((_d, f.stem, pg))
    posts.sort(key=lambda x:x[0], reverse=True)
    items=""
    for date,slug,pg in posts:
        t=clean_title(pg["title"])
        d = "/".join(reversed(date.split("-"))) if date else ""
        items+=f'<li class="news-item"><a href="/{rel_list}/{slug}/"><span class="news-date">{d}</span><div><h3>{esc(t)}</h3><p>{esc(excerpt(pg,140))}</p></div><span class="news-arrow" aria-hidden="true">→</span></a></li>'
        img,alt=first_image(pg)
        body=page_hero(t,eyebrow,img,alt)+f'<section class="section"><div class="container"><div class="article"><div class="prose">{blocks_html(pg["blocks"],skip_first_heading=True)}</div><p><a class="card-link" href="/{rel_list}/">← Όλα τα {title.lower()}</a></p></div></div></section>'
        pages_made.append(write_page(f"{rel_list}/{slug}/index.html",t,excerpt(pg) or t,current,body))
    body=page_hero(title,eyebrow,photo=rel_list)+f'<section class="section"><div class="container"><ul class="news-list">{items}</ul></div></section>'
    pages_made.append(write_page(f"{rel_list}/index.html",title,desc,current,body))
    return len(posts)

n_news=collection("news","nea","Νέα & Ανακοινώσεις","Νέα","/nea/",
 "Νέα και ανακοινώσεις του Συνδέσμου Απανταχού Οκτωνιατών «Η Ζωοδόχος Πηγή».")
n_art=collection("articles","arthra","Άρθρα","Άρθρα","/arthra/",
 "Άρθρα για την Οκτωνιά Ευβοίας: ιστορία, άνθρωποι και μνήμες του χωριού.")

# 404 + sitemap + robots
write_page("404.html","Η σελίδα δεν βρέθηκε","Η σελίδα που ψάχνετε δεν υπάρχει.","",
 page_hero("Η σελίδα δεν βρέθηκε","Σφάλμα 404")+'<section class="section"><div class="container"><p>Η σελίδα που ψάχνετε δεν υπάρχει ή μετακινήθηκε.</p><p><a class="btn btn--primary" href="/">Επιστροφή στην αρχική</a></p></div></section>')
urls=["https://oktonia.org/"]+[f"https://oktonia.org/{p.replace('index.html','')}" for p in pages_made if p!="index.html"]
(SITE/"sitemap.xml").write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+
 "".join(f"<url><loc>{u}</loc></url>\n" for u in urls)+"</urlset>\n")
(SITE/"robots.txt").write_text("User-agent: *\nAllow: /\nSitemap: https://oktonia.org/sitemap.xml\n")
(SITE/"_redirects").write_text("/axiothesta /axiotheata/ 301\n/axiothesta/ /axiotheata/ 301\n")

print(f"pages={len(pages_made)+1} news={n_news} articles={n_art}")
for p in pages_made: print(p)

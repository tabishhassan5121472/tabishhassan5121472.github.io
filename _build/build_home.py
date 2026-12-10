"""Build index.html (v3 design: the 3D hand) from the site data.

Usage: python3 _build/build_home.py
Reads _build/data/*.json and writes index.html. The previous design is kept in _build/build_home_v2.py
(run that instead to go back). The 3D scene is assets/v3/hand.js, the page script assets/v3/home.js,
the styles assets/v3/home.css. Folders starting with "_" are not published by GitHub Pages.
"""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "_build" / "data"
APPS = json.loads((D / "apps.json").read_text())
N_APPS = len(APPS)
N_CATS = len({a["cat"] for a in APPS})
DETAILS = json.loads((D / "details.json").read_text())
WORK = json.loads((D / "work.json").read_text())
E = lambda s: html.escape(str(s), quote=True)
MAIL = "mailto:tabishhassan01998@gmail.com?subject=Project%20enquiry"
STORE = "sass-products-hub/"
N_TPL = len(WORK["templates"]) + 1  # plus Aurelo
TPL_FROM = min(float(t["price"]) for t in WORK["templates"])
V = "7"  # bump to refresh cached css/js

SYS_ORDER = ["GymWren", "ClinArbor", "Passwell", "Binwright", "Keyfold", "SlateOne", "StaffCairn", "PipeCore", "Sumwright",
             "LessonMoor", "Lettrove", "ChairTime", "RouteBase", "DispatchDesk", "GatherOps", "ShelfMark", "BillPath"]
SYS_CAT = {"GymWren": "Gym & fitness", "ClinArbor": "Clinic & healthcare", "Passwell": "Restaurant POS", "Binwright": "Inventory & warehouse",
           "Keyfold": "Hotel management", "SlateOne": "School management", "StaffCairn": "HR management", "PipeCore": "CRM & sales",
           "Sumwright": "Accounting & invoicing", "LessonMoor": "E-learning / LMS", "Lettrove": "Real estate & rentals", "ChairTime": "Salon & spa",
           "RouteBase": "Fleet & logistics", "DispatchDesk": "Field service", "GatherOps": "Events & ticketing", "ShelfMark": "Library management",
           "BillPath": "Retail & wholesale billing"}
N_SYS = len(SYS_ORDER)

# (state key, title, what, tags, meta, link)
SERVICES = [
    ("ios", "iOS apps", "Native SwiftUI apps with StoreKit 2 subscriptions, SwiftData and widgets, designed to pass App Review the first time.",
     ["SwiftUI", "StoreKit 2", "SwiftData", "Widgets"], "Fixed written quote · from $1,000", "services/ios-app-development/"),
    ("web", "SaaS & web apps", "Multi-tenant products with sign-in, two-factor, billing, dashboards and APIs, deployed and monitored.",
     ["Next.js", "React", "Node.js", "PostgreSQL"], "Fixed written quote · from $1,000", "services/web-app-development/"),
    ("systems", "Business systems", "ERP, POS, HR, inventory and billing systems with roles, approvals, audit logs and offline-ready phone apps.",
     ["MongoDB", "Expo", "PWA", "Audit logs"], "Fixed written quote · from $1,000", "services/custom-business-software/"),
    ("sites", "Websites that move", "Animated marketing sites for real businesses: fast, editable from one content file, and built to turn visitors into enquiries.",
     ["Next.js", "GSAP", "Lenis", "SEO"], f"{N_TPL} ready-made templates · from ${TPL_FROM:g}", "websites/"),
    ("ai", "AI inside your product", "Practical AI features: assistants, document reading, search and automations, on Claude, OpenAI or private on-device models.",
     ["Claude API", "OpenAI", "MLX", "RAG"], "Fixed written quote · from $1,000", "services/ai-integration/"),
    ("agency", "White-label for agencies", "Overflow development for web agencies: I build under your brand, to your process, and your client never needs to know.",
     ["Your brand", "Your process", "NDA-friendly"], "Per project or ongoing", "services/white-label-development/"),
]
PROCESS = [
    ("Scope", "We turn your idea or requirements into a written spec, so we agree on what gets built before any code."),
    ("Build", "I build in small steps and share a working demo you can click through, so there are no surprises."),
    ("Launch", "Deployment, App Store submission, data migration and handover documentation."),
    ("Support", "Fixes, updates and new features after launch, as your business grows."),
]
WORK_ROWS = [
    ("Manufacturing ERP + company website", "Client · AC-parts manufacturer", "Next.js · Express · MongoDB", None),
    ("Sales & distribution management", "Client · distribution business", "React · Node.js · PWA", None),
    ("Volunteer matchmaking platform", "Client · non-profit, United States", "React · Express · Render", None),
    ("MLX Caption", "Mac app · AI subtitles in 100 languages", "Python · MLX · Whisper", "mlx-caption/"),
    (f"{N_SYS} business management systems", "Multi-tenant SaaS with live demos", "MERN · Expo", "#systems"),
    (f"{N_APPS} iOS apps", f"Live on the App Store · {N_CATS} categories", "SwiftUI · StoreKit 2", "apps/"),
]
CARD_STATS = [(str(N_APPS), "iOS apps live\non the App Store"), (str(N_SYS), "business systems\nwith live demos"),
              (str(N_TPL), "animated website\ntemplates"), ("3", "client systems\nin production")]


def demo(name):
    acts = [a for a in DETAILS[f"system:{name}"].get("actions") or [] if "demo" in a[0].lower()]
    return acts[0][1] if acts else None


def services_html():
    out = []
    for i, (key, title, what, tags, meta, link) in enumerate(SERVICES, 1):
        out.append(f'''<article class="svc panel" data-state="{key}">
  <p class="eyebrow mono"><span class="pip"></span>What I build · {i:02d}/{len(SERVICES):02d}</p>
  <h3 class="svc-title">{E(title)}</h3>
  <p class="svc-what">{E(what)}</p>
  <ul class="tags">{"".join(f"<li>{E(t)}</li>" for t in tags)}</ul>
  <div class="svc-meta"><span class="mono">{E(meta)}</span><a class="link" href="{E(link)}">Details <span aria-hidden="true">→</span></a></div>
</article>''')
    return "\n".join(out)


def work_html():
    out = []
    for i, (title, who, kit, link) in enumerate(WORK_ROWS, 1):
        inner = f'<span class="n mono">{i:02d}</span><span class="t">{E(title)}</span><span class="c">{E(who)}</span><span class="k mono">{E(kit)}</span>'
        out.append(f'<a class="row" href="{E(link)}">{inner}<span class="go" aria-hidden="true">↗</span></a>' if link else f'<div class="row">{inner}<span class="go private mono">private</span></div>')
    return "\n".join(out)


def steps_html():
    names = ["one", "two", "three", "four"]
    return "\n".join(f'''<div class="step panel" data-state="{names[i]}" data-step="{i + 1}">
  <p class="eyebrow mono">Step {i + 1} of 4</p><h3>{E(t)}</h3><p>{E(p)}</p></div>''' for i, (t, p) in enumerate(PROCESS))


def systems_html():
    out = []
    for name in SYS_ORDER:
        d = DETAILS[f"system:{name}"]
        link = demo(name)
        out.append(f'''<article class="sys glass"><div class="shot"><img src="{E(WORK["systems"][name])}" alt="{E(name)} dashboard" loading="lazy" decoding="async"></div>
<div class="body"><span class="cat mono">{E(SYS_CAT[name])}</span><h3>{E(name)}</h3><p>{E(d["subtitle"])}</p>
<div class="acts">{f'<a href="{E(link)}" target="_blank" rel="noopener">Live demo ↗</a>' if link else ""}{f'<a class="buy" href="{E(d["buy"])}" target="_blank" rel="noopener">Source code · $99 ↗</a>' if d.get("buy") else ""}</div></div></article>''')
    return "\n".join(out)


def templates_html():
    out = [f'''<a class="tpl glass" href="{E(WORK["aurelo"]["url"])}" target="_blank" rel="noopener"><div class="img"><img src="assets/work/templates/aurelo.jpg" alt="Aurelo AI SaaS landing page" loading="lazy" decoding="async"><span class="badge mono">New · premium</span></div>
<div class="row"><h3>Aurelo — AI SaaS landing page</h3><span class="price mono">$49</span></div></a>''']
    for x in WORK["templates"]:
        name = E(x["name"].replace(" (Next.js)", ""))
        href = x.get("demo") or x["url"]
        out.append(f'''<a class="tpl glass" href="{E(href)}" target="_blank" rel="noopener"><div class="img"><img src="{E(x["img"])}" alt="{E(x["name"])}" loading="lazy" decoding="async"></div>
<div class="row"><h3>{name}</h3><span class="price mono">${E(x["price"])}</span></div></a>''')
    return "\n".join(out)


def apps_html():
    picks = sorted(APPS, key=lambda a: a.get("released", ""), reverse=True)[:18]
    return "\n".join(f'<a class="app" href="{E(a["url"])}" target="_blank" rel="noopener"><img src="{E(a["icon"])}" alt="" loading="lazy" decoding="async" width="72" height="72"><span class="nm">{E(a["name"])}</span><span class="ct mono">{E(a["cat"])}</span></a>' for a in picks)


def products_html():
    keys = ["product:mlx-caption", "product:shipkit-for-ios", "product:plinth", "product:ai-automation-templates"]
    out = []
    for k in keys:
        d = DETAILS[k]
        first = (d.get("actions") or [["", STORE]])[0]
        href = "mlx-caption/" if k == "product:mlx-caption" else first[1]
        out.append(f'''<a class="prod glass" href="{E(href)}"{'' if href.startswith(('mlx', '/')) else ' target="_blank" rel="noopener"'}><img src="{E(d.get("image") or "")}" alt="" loading="lazy" decoding="async"><div><p class="mono price">{E(dict(d["facts"]).get("Price", ""))}</p><h3>{E(d["title"].split(" — ")[0].split(":")[0])}</h3><p>{E(d["subtitle"])}</p></div></a>''')
    return "\n".join(out)


ICONS = [a["icon"] for a in sorted(APPS, key=lambda a: a.get("released", ""), reverse=True)[:12]]

page = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tabish Hassan — iOS apps, SaaS, business systems and websites</title>
<meta name="description" content="Independent developer in Pakistan: {N_APPS} iOS apps on the App Store, {N_SYS} business management systems with live demos, client systems in production, and animated website templates. Available for new projects.">
<meta name="theme-color" content="#120b2e">
<meta property="og:title" content="Tabish Hassan — iOS apps, SaaS, business systems and websites">
<meta property="og:description" content="{N_APPS} iOS apps on the App Store, {N_SYS} business systems with live demos, and production systems for clients. Available for new projects.">
<link rel="canonical" href="https://tabishapps.com/">
<meta property="og:type" content="website">
<meta property="og:url" content="https://tabishapps.com/">
<meta property="og:image" content="https://tabishapps.com/assets/work/templates/aurelo.jpg">
<script type="application/ld+json">{{"@context":"https://schema.org","@graph":[{{"@type":"Person","@id":"https://tabishapps.com/#me","name":"Tabish Hassan","url":"https://tabishapps.com/","jobTitle":"Software developer","email":"mailto:hello@tabishapps.com","address":{{"@type":"PostalAddress","addressLocality":"Rawalpindi","addressCountry":"PK"}},"sameAs":["https://github.com/tabishhassan5121472","https://x.com/TabishHassanDev","https://dev.to/tabishhassan5121472","https://tabishhassan.hashnode.dev","https://apps.apple.com/us/developer/tabish-hassan/id1885918100"]}},{{"@type":"WebSite","@id":"https://tabishapps.com/#site","url":"https://tabishapps.com/","name":"Tabish Hassan","publisher":{{"@id":"https://tabishapps.com/#me"}}}}]}}</script>
<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="assets/fonts/bricolage.woff2" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="assets/3d/hand-right.glb" as="fetch" crossorigin>
<link rel="stylesheet" href="assets/v3/home.css?v={V}">
<script type="importmap">{{"imports":{{"three":"./assets/vendor/three/three.module.min.js","three/addons/":"./assets/vendor/three/addons/"}}}}</script>
</head>
<body>
<canvas id="stage" aria-hidden="true"></canvas>
<div class="veil" aria-hidden="true"></div>

<header class="nav"><div class="bar glass">
  <a class="logo" href="#top" aria-label="Tabish Hassan, home"><span class="mark">TH</span><span>Tabish Hassan</span></a>
  <nav aria-label="Main"><ul>
    <li><a href="#services">Services</a></li><li><a href="#work">Work</a></li><li><a href="#systems">Systems</a></li><li><a href="#templates">Templates</a></li>
    <li><a href="apps/">Apps</a></li><li><a href="blog/">Blog</a></li><li><a href="{STORE}">Store</a></li>
  </ul></nav>
  <a class="btn primary hire" href="{MAIL}">Hire me <span aria-hidden="true">↗</span></a>
  <button class="menu-btn" type="button" aria-label="Open menu" aria-expanded="false"><span></span><span></span></button>
</div></header>
<nav class="mobile-menu glass" aria-label="Mobile">
  <a href="#services">Services</a><a href="#work">Work</a><a href="#systems">Systems</a><a href="#templates">Templates</a><a href="apps/">Apps</a><a href="services/">All services</a><a href="websites/">Websites</a><a href="blog/">Blog</a><a href="{STORE}">Store</a><a href="#contact">Contact</a>
</nav>

<main id="top">
<section class="hero" data-state="hero">
  <div class="wrap">
    <p class="eyebrow mono reveal"><span class="pip live"></span>Independent developer · available for projects</p>
    <h1 class="reveal"><span class="kicker">Tabish Hassan</span><span class="big">The whole build.<br><em>At your fingertip.</em></span></h1>
    <p class="sub reveal">iOS apps, SaaS platforms, business systems and websites that move. One developer from the first sketch to production, working remotely with clients worldwide.</p>
    <div class="cta reveal"><a class="btn primary" href="{MAIL}">Start a project <span aria-hidden="true">↗</span></a><a class="btn" href="#services">See what I build</a></div>
  </div>
  <dl class="ledger wrap">
    <div><dt>iOS apps live on the App Store</dt><dd data-count="{N_APPS}">{N_APPS}</dd></div>
    <div><dt>business systems with live demos</dt><dd data-count="{N_SYS}">{N_SYS}</dd></div>
    <div><dt>animated website templates</dt><dd data-count="{N_TPL}">{N_TPL}</dd></div>
    <div><dt>client systems in production</dt><dd data-count="3">3</dd></div>
  </dl>
  <p class="scroll-hint mono" aria-hidden="true">Scroll</p>
</section>

<section class="services" id="services" aria-label="Services">
  <div class="wrap">
{services_html()}
  </div>
  <div class="pager mono" aria-hidden="true">{"".join(f'<span data-for="{s[0]}">{i:02d}</span>' for i, s in enumerate(SERVICES, 1))}</div>
</section>

<section class="work" id="work" data-state="work">
  <div class="wrap">
    <p class="eyebrow mono">Selected work</p>
    <h2>Work that shipped.<br><em>Software running real businesses.</em></h2>
    <p class="lead">Client systems built requirement by requirement and tested end to end before handover, plus the products and platforms I ship on my own.</p>
    <div class="rows glass">
{work_html()}
    </div>
  </div>
</section>

<section class="process" id="process" aria-label="How I work">
  <div class="process-head wrap">
    <p class="eyebrow mono">How I work</p>
    <h2>Four steps.<br><em>Count them.</em></h2>
  </div>
  <div class="digits mono" aria-hidden="true"><span>1</span><span>2</span><span>3</span><span>4</span></div>
  <div class="wrap steps">
{steps_html()}
  </div>
</section>

<section class="ways" id="ways" data-state="ways">
  <div class="wrap">
    <p class="eyebrow mono">Working together</p>
    <h2>Three ways <em>to work with me.</em></h2>
    <div class="way-grid">
      <a class="way glass" href="services/"><span class="mono tag">01 · Custom build</span><h3>A fixed-price project</h3><p>A written quote with every feature listed before I start. You own all the code. Projects start from $1,000.</p><span class="link">See services →</span></a>
      <a class="way glass hot" href="services/white-label-development/"><span class="mono tag">02 · For agencies</span><h3>White-label development</h3><p>Overflow builds under your agency's brand. You keep the client; I do the development to your process.</p><span class="link">How it works →</span></a>
      <a class="way glass" href="#systems"><span class="mono tag">03 · Ready-made</span><h3>Start from a finished product</h3><p>{N_SYS} business systems as full source code for $99 each, and {N_TPL} website templates from ${TPL_FROM:g}. Then I adapt it to you.</p><span class="link">Browse them →</span></a>
    </div>
  </div>
</section>

<div class="library" data-state="rest">
<section class="block" id="systems">
  <div class="wrap">
    <p class="eyebrow mono">Business management systems</p>
    <h2>{N_SYS} complete platforms, <em>each with a live demo.</em></h2>
    <p class="lead">Multi-tenant SaaS with sign-in, two-factor, roles, billing plans and audit logs. Many come with phone apps for staff or customers. Each is sold as full source code for $99, paid once. Demos run on free hosting, so the first visit can take up to a minute to wake up; all demo data is made up.</p>
    <div class="sys-grid">
{systems_html()}
    </div>
  </div>
</section>

<section class="block" id="templates">
  <div class="wrap">
    <p class="eyebrow mono">Website templates</p>
    <h2>Sites that move, <em>ready to make yours.</em></h2>
    <p class="lead">Next.js templates with cinematic photo motion, built for real businesses: cafes, clinics, schools, gyms, restaurants and more. Every one is editable from a single content file and has a live demo. <a class="link" href="websites/">Websites for businesses →</a></p>
    <div class="tpl-grid">
{templates_html()}
    </div>
  </div>
</section>

<section class="block" id="apps">
  <div class="wrap">
    <p class="eyebrow mono">On the App Store</p>
    <h2>{N_APPS} iOS apps, <em>shipped since April 2026.</em></h2>
    <p class="lead">Native SwiftUI apps across {N_CATS} categories, from finance and health to education and sport. The newest are below.</p>
    <div class="app-grid">
{apps_html()}
    </div>
    <div class="more"><a class="btn" href="apps/">Browse all {N_APPS} apps <span aria-hidden="true">→</span></a><a class="btn" href="https://apps.apple.com/us/developer/tabish-hassan/id1885918100" target="_blank" rel="noopener">View on the App Store <span aria-hidden="true">↗</span></a></div>
  </div>
</section>

<section class="block" id="products">
  <div class="wrap">
    <p class="eyebrow mono">Products</p>
    <h2>Tools I build <em>and sell.</em></h2>
    <p class="lead">The kits and apps that came out of shipping everything above. <a class="link" href="{STORE}">See all in the Sass Products Hub store →</a></p>
    <div class="prod-grid">
{products_html()}
    </div>
  </div>
</section>
</div>
</main>

<section class="contact" id="contact" data-state="contact">
  <div class="wrap">
    <p class="eyebrow mono"><span class="pip live"></span>Let's talk</p>
    <h2 class="big">Have something<br><em>in mind?</em></h2>
    <p class="lead">Tell me what you want to build. I reply within two business days with questions, a plan and a quote.</p>
    <div class="cta"><a class="btn primary" href="{MAIL}">Email me <span aria-hidden="true">↗</span></a><a class="btn" href="https://apps.apple.com/us/developer/tabish-hassan/id1885918100" target="_blank" rel="noopener">My App Store page <span aria-hidden="true">↗</span></a></div>
    <a class="mail mono" href="{MAIL}">tabishhassan01998@gmail.com</a>
  </div>
  <footer class="wrap">
    <p class="word" aria-hidden="true">TABISH</p>
    <div class="foot">
      <span>© <span id="year">2026</span> Tabish Hassan</span>
      <nav aria-label="Footer"><a href="services/">Services</a><a href="websites/">Websites for businesses</a><a href="blog/">Blog</a><a href="apps/">iPhone apps</a><a href="about/">About</a><a href="mlx-caption/">MLX Caption</a><a href="{STORE}">Sass Products Hub</a><a href="privacy-policy.html">App privacy</a><a href="terms-of-service.html">App terms</a><a href="support.html">App support</a></nav>
    </div>
  </footer>
</section>

<script>window.HOME_ICONS = {json.dumps(ICONS)}; window.HOME_N_APPS = {N_APPS}; window.HOME_CARDS = {json.dumps(CARD_STATS)};</script>
<script src="assets/vendor/gsap.min.js" defer></script>
<script src="assets/vendor/ScrollTrigger.min.js" defer></script>
<script src="assets/vendor/lenis.min.js" defer></script>
<script src="assets/v3/home.js?v={V}" defer></script>
<script type="module" src="assets/v3/hand.js?v={V}"></script>
<!-- Cloudflare Web Analytics --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "baa3382c2e8f47f09e2a5a5f8474ebf0"}}'></script><!-- End Cloudflare Web Analytics -->
</body>
</html>
'''
(ROOT / "index.html").write_text(page)
print("wrote index.html", len(page) // 1024, "KB")

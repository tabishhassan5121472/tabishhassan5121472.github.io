#!/usr/bin/env python3
"""Builds the service pages at /services/ (one page per skill, each aimed at one kind of search).

Run from the repo root:  python3 _build/build_services.py
Writes services/index.html, services/<slug>/index.html and adds missing sitemap entries.
Facts used here come from the homepage and Tabish's CV; do not add claims that are not true.
"""
import html, json, os, re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = "https://tabishapps.com"
MAIL = "hello@tabishapps.com"
TODAY = "2026-11-21"

SYSTEMS = "https://tabishapps.com/#systems"

PAGES = [
  {
    "slug": "web-app-development",
    "nav": "Web apps",
    "title": "Custom web app development: React, Next.js, Node",
    "desc": "Hire a React and Next.js developer for your web app, SaaS or dashboard. Fixed quote before work starts, small paid test job welcome.",
    "eyebrow": "Web app development",
    "h1": "Custom web apps, <em>built with React, Next.js and Node.</em>",
    "sub": "Dashboards, portals, SaaS products, booking and ordering systems. I build the whole thing: screens, API, database, sign-in, payments and deployment, and I hand over clean code you own.",
    "facts": [("React &amp; Next.js", "4+ years building production React and TypeScript at a US software company."),
              ("Full stack", "Node.js, Express, Python, MongoDB and PostgreSQL APIs."),
              ("Fast and accessible", "Performance and WCAG 2.1 AA work on real client products."),
              ("From $1,000", "Fixed quote, agreed in writing before any code.")],
    "build": [("SaaS products", "Multi-tenant apps with sign-in, roles, billing, dashboards and an admin area."),
              ("Customer portals", "Places where your customers log in to see orders, bookings, documents or reports."),
              ("Internal dashboards", "Replace spreadsheets with a web app your team can use on any device."),
              ("Online ordering and booking", "Menus, carts, time slots, payments and email or SMS confirmations."),
              ("APIs and integrations", "Connect your app to Stripe, Google, Shopify, HubSpot or any REST API."),
              ("Rescue and speed-up", "Fix a slow or half-finished React app, add tests and make it ready to grow.")],
    "proof": [("Volunteer matchmaking platform", "Client, non-profit in the United States. React, Express, hosted on Render.", "https://volumpact.com"),
              ("17 business management systems", "Multi-tenant SaaS with live demos: gym, clinic, POS, inventory, hotel, school, HR, CRM and more.", SYSTEMS),
              ("Online ordering for a US restaurant chain", "Front-end work at my employer: 40% faster page loads and passed ADA audits.", ""),
              ("AR healthcare platform", "React and TypeScript across five portals for a US healthcare product, led the accessibility work.", "")],
    "faq": [("How much does a web app cost?", "It depends on the screens and features. After a short call or email about what you need, I send a written fixed quote with a list of every feature, so you know the full price before I start. Projects start from $1,000, and small apps and MVPs are usually a few weeks of work."),
            ("Can you work with my existing code?", "Yes. I often join existing React, Next.js and Node projects. I read the code first and tell you honestly what is good, what is risky and what I would change."),
            ("Who owns the code?", "You do. The code lives in your own GitHub account and hosting, and you get everything at handover."),
            ("How do we work together?", "By email, chat and short calls. I share a working demo link as I build, so you can click through it and give feedback early."),
            ("Can you also build the mobile app?", "Yes. I build native iOS apps in SwiftUI and can share one backend between the web app and the phone app.")],
    "mail_subject": "Web app project",
  },
  {
    "slug": "ios-app-development",
    "nav": "iOS apps",
    "title": "iOS app developer: SwiftUI apps for iPhone and iPad",
    "desc": "Hire an iOS developer with 75 apps live on the App Store. SwiftUI, StoreKit 2 subscriptions, widgets and App Store submission handled for you.",
    "eyebrow": "iOS app development",
    "h1": "iPhone and iPad apps, <em>from idea to the App Store.</em>",
    "sub": "I design and build native iOS apps in SwiftUI, set up in-app purchases and subscriptions, and handle App Store submission. 75 of my own apps are live on the App Store today.",
    "facts": [("75 apps live", "Published under my own developer account."),
              ("SwiftUI", "Native, fast apps that feel right on iPhone and iPad."),
              ("Subscriptions", "StoreKit 2 in-app purchases and paywalls."),
              ("Submission handled", "Screenshots, listing text and App Review.")],
    "build": [("Business apps", "Booking, ordering, loyalty, field-staff and customer apps that connect to your system."),
              ("Subscription apps", "Paywalls, free trials and StoreKit 2 subscriptions done properly."),
              ("Utility and productivity apps", "Trackers, planners, calculators, scanners and widgets."),
              ("Offline-first apps", "SwiftData storage that keeps working without a connection and syncs later."),
              ("AI features on device", "Text, image and speech features that run on the phone, with no server bill."),
              ("App Store launch", "Icons, screenshots, keywords and the listing, plus answers to App Review.")],
    "proof": [("75 iOS apps on the App Store", "Every app has its own page with screenshots and a link to the App Store.", "https://tabishapps.com/apps/"),
              ("71 apps in six months", "Built and shipped on my own account, so I know the App Review process well.", "https://apps.apple.com/us/developer/tabish-hassan/id1885918100")],
    "faq": [("How much does an iPhone app cost?", "It depends on the screens, the backend and whether you need subscriptions. I send a fixed written quote after we agree on the feature list. Apps start from $1,000, and a simple app can be ready in a few weeks."),
            ("Do you build Android apps too?", "My main focus is native iOS. For apps that must be on both, I can build with Expo (React Native) or pair the iOS app with a web app that works on Android."),
            ("Will you publish the app for me?", "Yes. I prepare the screenshots, description and keywords and submit it to Apple. The app is published under your own Apple developer account, so you own it."),
            ("Can you update or fix my existing app?", "Yes. I can take over an existing Swift or SwiftUI app, fix crashes, update it for the latest iOS and add features."),
            ("Can the app connect to my website or system?", "Yes. I build the API too, so the app and your web system share the same data.")],
    "mail_subject": "iOS app project",
  },
  {
    "slug": "custom-business-software",
    "nav": "Business software",
    "title": "Custom business software: ERP, POS, CRM, inventory",
    "desc": "Custom ERP, POS, CRM, inventory, HR and billing software for your business. Try 17 live demo systems, then get one built around how you work.",
    "eyebrow": "Custom business software",
    "h1": "Software that runs your business, <em>built around how you work.</em>",
    "sub": "ERP, point of sale, inventory, CRM, HR, billing and booking systems with roles, approvals, audit logs and reports. Start from one of my 17 working systems or build from scratch.",
    "facts": [("17 live demos", "Click through a working system before you decide."),
              ("3 client systems", "In daily use by real businesses."),
              ("Roles and audit logs", "Who did what, and who is allowed to."),
              ("Web and phone", "Works in the browser, with offline-ready phone apps.")],
    "build": [("ERP for manufacturers", "Orders, production, stock, purchasing, invoices and reports in one place."),
              ("Point of sale", "Restaurant and retail POS with receipts, stock and daily reports."),
              ("Inventory and warehouse", "Stock levels, transfers, barcodes, suppliers and low-stock alerts."),
              ("CRM and sales", "Leads, pipelines, quotes, follow-ups and sales team dashboards."),
              ("HR and payroll records", "Staff, attendance, leave, documents and approvals."),
              ("Booking and clinics", "Appointments, patient or client records, invoices and reminders.")],
    "proof": [("Manufacturing ERP and company website", "Client, AC-parts manufacturer in Pakistan. Next.js, Express and MongoDB.", ""),
              ("Sales and distribution management", "Client, distribution business in Pakistan. React, Node.js and an installable phone app (PWA).", ""),
              ("17 business management systems", "Gym, clinic, restaurant POS, inventory, hotel, school, HR, CRM, accounting, LMS, property, salon, fleet and more, each with a live demo.", SYSTEMS)],
    "faq": [("Why custom software instead of an off-the-shelf tool?", "Off-the-shelf tools make you change how you work and charge per user every month. Custom software follows your own process, has no per-user fee to me, and you own it. Projects start from $1,000."),
            ("Can I start from one of your existing systems?", "Yes. That is the fastest and cheapest way. We pick the closest of the 17 systems, then I change it to fit your business."),
            ("Can you move my data from spreadsheets or an old system?", "Yes. I import your existing customers, products, stock and history so you start with real data on day one."),
            ("Where is the software hosted?", "On low-cost cloud hosting in your own account, or on your own server. I set it up and show you how backups work."),
            ("What happens after launch?", "I fix any problems and add features as your business grows. Ongoing support is optional and agreed in writing.")],
    "mail_subject": "Business software project",
  },
  {
    "slug": "ai-integration",
    "nav": "AI integration",
    "title": "AI integration developer: Claude, OpenAI, local AI",
    "desc": "Add useful AI to your product: chat, document search, summaries, transcription and agents with Claude, OpenAI or private models on your own hardware.",
    "eyebrow": "AI integration",
    "h1": "Practical AI inside your product, <em>tested, not hyped.</em>",
    "sub": "I add AI features that do real work: answering questions from your documents, summarising, extracting data, transcribing and translating, and agents that use your tools. With Claude, OpenAI, or private models that never leave your machines.",
    "facts": [("Claude and OpenAI", "Tool use, structured output, prompt caching."),
              ("Private AI", "Open models running on your own Mac or server."),
              ("Measured", "I test cost, speed and accuracy before shipping."),
              ("Shipped product", "My own AI subtitle app runs fully offline.")],
    "build": [("Chat over your documents", "A chatbot that answers from your own files, policies or product data, with sources."),
              ("Data extraction", "Turn invoices, forms, emails and PDFs into clean structured data."),
              ("Transcription and subtitles", "Speech to text and translation in 100 languages, online or offline."),
              ("AI agents and automations", "Agents that call your APIs, fill in your systems and report back."),
              ("Private, on-device AI", "Models that run locally, so sensitive data never goes to a third party."),
              ("Cost and speed fixes", "Cut token bills with caching, smaller models and better prompts.")],
    "proof": [("MLX Caption", "My Mac app that makes subtitles in 100 languages with Whisper, fully offline on Apple silicon.", "https://tabishapps.com/mlx-caption/"),
              ("Tested AI articles", "Real tests of coding agents, prompt caching and AI tools, with numbers.", "https://tabishapps.com/blog/")],
    "faq": [("Which AI model should I use?", "It depends on the task, the budget and how private the data is. I test two or three options on your real examples and show you the accuracy, speed and cost of each before we choose."),
            ("Is my data safe?", "If the data is sensitive, I can use models that run on your own hardware, so nothing is sent outside. For cloud models, I use the providers' business APIs, which do not train on your data by default."),
            ("Can you add AI to my existing app?", "Yes. Most AI features are an API plus a few screens, so they fit into an existing web or iOS app without a rebuild."),
            ("How do you stop the AI making things up?", "By grounding answers in your own data, showing sources, checking outputs with rules, and testing on real cases before launch."),
            ("What does it cost?", "Building an AI feature starts from $1,000, as a fixed quote. I also estimate the monthly model cost up front from your expected usage, and design it to stay low, for example with caching and smaller models where they are good enough.")],
    "mail_subject": "AI project",
  },
  {
    "slug": "white-label-development",
    "nav": "For agencies",
    "title": "White-label web development for agencies",
    "desc": "A reliable white-label developer for web agencies: Figma to React, Next.js or HTML, web apps and iOS apps, built under your brand at a fixed price.",
    "eyebrow": "White-label development for agencies",
    "h1": "Extra development help <em>when you have more work than people.</em>",
    "sub": "I build websites, web apps and iOS apps for agencies, under your brand. You keep the client relationship; I deliver clean, tested work on time, and I never contact your clients.",
    "facts": [("Under your brand", "No credit, no contact with your clients."),
              ("Figma to code", "Pixel-accurate, fast, mobile-friendly builds."),
              ("Fixed price", "Agreed per job before I start."),
              ("Try me first", "Start with one small paid job.")],
    "build": [("Design to website", "Figma, Adobe XD or a sketch to a responsive site in Next.js, React or HTML/CSS."),
              ("Landing pages", "Fast campaign pages with animation, forms and tracking."),
              ("Web apps and portals", "Dashboards, client portals and booking systems in React and Node.js."),
              ("iOS apps", "Native SwiftUI apps for your clients, submitted to the App Store."),
              ("Fixes and speed-ups", "Performance, accessibility and bug-fix work on existing sites."),
              ("Overflow and deadlines", "An extra pair of hands for busy months, without hiring.")],
    "proof": [("18 animated website templates", "Next.js, GSAP and Lenis sites you can open and try.", "https://tabishapps.com/#templates"),
              ("17 business systems", "Full web apps with live demos, from POS to CRM.", SYSTEMS),
              ("75 iOS apps", "Live on the App Store under my developer account.", "https://tabishapps.com/apps/")],
    "faq": [("Will you contact our clients?", "No. I work only with your team, under your brand, and can sign an NDA."),
            ("What time zones do you cover?", "I am in Pakistan (UTC+5). I start work during the afternoon in Australia and New Zealand and overlap with mornings in the UK and Europe, so work often moves forward overnight for you."),
            ("How do you price work?", "A fixed price per job, agreed in writing before I start. For ongoing work we can agree a monthly block of hours."),
            ("Do you work with WordPress?", "My strength is React, Next.js and hand-written HTML/CSS, plus Node.js, Python and Swift. For WordPress-heavy jobs I will tell you honestly if I am not the right fit."),
            ("Can we start small?", "Yes, please do. A small paid test job is the best way to see how I work.")],
    "mail_subject": "White-label development",
  },
]

HUB_EXTRA = [("healthcare-accessibility", "Healthcare accessibility audits", "Keyboard and screen reader testing for patient portals, booking, intake forms and clinic websites. Free first check, $750 audit, and a sample report to read first.", "healthcare-accessibility/"),
             ("websites", "Websites for local businesses", "A modern website for a restaurant, clinic, gym or shop. Free preview before you pay, $499 one payment.", "../websites/")]

CSS = """
<style>
  .nav .bar { background: rgba(251, 250, 247, 0.86); border-color: var(--line); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px); }
  .s-hero { padding: 150px 0 60px; }
  .s-hero .eyebrow { margin-bottom: 22px; }
  .s-hero h1 { margin: 0; max-width: 17ch; font: 700 clamp(42px, 6.4vw, 96px)/0.95 var(--display); letter-spacing: -0.05em; }
  .s-hero h1 em { font-style: normal; color: var(--cobalt); }
  .s-hero .sub { max-width: 660px; margin: 30px 0 0; font-size: 20px; color: var(--ink-2); }
  .s-hero .cta { display: flex; flex-wrap: wrap; gap: 12px; margin-top: 34px; }
  .crumbs { font: 500 13px/1.4 var(--mono); color: var(--muted); margin-bottom: 18px; }
  .crumbs a { color: var(--muted); text-decoration: underline; text-underline-offset: 3px; }
  .facts { display: grid; grid-template-columns: repeat(4, 1fr); margin-top: 64px; border-top: 1px solid var(--ink); }
  .facts div { padding: 20px 20px 0 0; }
  .facts div + div { padding-left: 20px; border-left: 1px solid var(--line); }
  .facts b { display: block; font: 600 20px/1.2 var(--display); letter-spacing: -0.02em; }
  .facts span { display: block; margin-top: 6px; font-size: 15px; color: var(--muted); }
  section.block { padding: 90px 0; }
  .cards { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin: 0; padding: 0; list-style: none; }
  .cards li, .cards a.card { display: block; padding: 26px; border-radius: var(--r); background: var(--card); border: 1px solid var(--line); color: inherit; text-decoration: none; }
  .cards a.card:hover { border-color: var(--cobalt); }
  .cards h3 { margin: 0 0 10px; font: 600 22px/1.15 var(--display); letter-spacing: -0.02em; }
  .cards p { margin: 0; font-size: 16px; color: var(--ink-2); }
  .cards .go { display: inline-block; margin-top: 16px; font: 500 13px/1 var(--mono); color: var(--cobalt); }
  .proof { display: grid; gap: 0; max-width: 900px; }
  .proof div { display: grid; grid-template-columns: 1fr 1.4fr; gap: 24px; padding: 22px 0; border-top: 1px solid var(--line); }
  .proof div:last-child { border-bottom: 1px solid var(--line); }
  .proof b { font: 600 20px/1.25 var(--display); letter-spacing: -0.02em; }
  .proof p { margin: 0; color: var(--ink-2); }
  .proof a { color: var(--cobalt); text-decoration: underline; text-underline-offset: 3px; }
  .steps { display: grid; grid-template-columns: repeat(4, 1fr); gap: 20px; margin: 0; padding: 0; list-style: none; counter-reset: step; }
  .steps li { padding: 26px; border-radius: var(--r); background: var(--card); border: 1px solid var(--line); counter-increment: step; }
  .steps li::before { content: "0" counter(step); display: block; margin-bottom: 34px; font: 500 13px/1 var(--mono); color: var(--cobalt); }
  .steps h3 { margin: 0 0 10px; font: 600 22px/1.15 var(--display); letter-spacing: -0.02em; }
  .steps p { margin: 0; font-size: 16px; color: var(--ink-2); }
  .faq { max-width: 860px; }
  .faq details { border-top: 1px solid var(--line); }
  .faq details:last-child { border-bottom: 1px solid var(--line); }
  .faq summary { cursor: pointer; list-style: none; display: flex; justify-content: space-between; gap: 20px; padding: 24px 0; font: 600 21px/1.3 var(--display); letter-spacing: -0.02em; }
  .faq summary::-webkit-details-marker { display: none; }
  .faq summary::after { content: "+"; color: var(--cobalt); font-weight: 500; }
  .faq details[open] summary::after { content: "–"; }
  .faq p { margin: 0 0 24px; max-width: 720px; color: var(--ink-2); }
  .others { display: flex; flex-wrap: wrap; gap: 10px; }
  .others a { padding: 10px 16px; border: 1px solid var(--line); border-radius: 999px; font-size: 15px; color: var(--ink); text-decoration: none; background: var(--card); }
  .others a:hover { border-color: var(--cobalt); color: var(--cobalt); }
  .s-foot { padding: 28px 0 40px; background: var(--night); color: rgba(245, 244, 239, 0.55); font-size: 14px; }
  .s-foot .wrap { display: flex; flex-wrap: wrap; justify-content: space-between; gap: 12px; border-top: 1px solid rgba(255, 255, 255, 0.12); padding-top: 24px; }
  .s-foot a:hover { color: var(--bone); }
  @media (max-width: 1080px) { .cards { grid-template-columns: 1fr 1fr; } .steps { grid-template-columns: 1fr 1fr; } }
  @media (max-width: 640px) {
    .s-hero { padding: 120px 0 40px; }
    .s-hero .sub { font-size: 18px; }
    .facts { grid-template-columns: 1fr 1fr; }
    .facts div:nth-child(3) { padding-left: 0; border-left: 0; }
    .facts div:nth-child(n + 3) { margin-top: 20px; }
    .cards, .steps { grid-template-columns: 1fr; }
    .proof div { grid-template-columns: 1fr; gap: 6px; }
    .nav .bar .btn { padding: 10px 14px; font-size: 13px; }
    .logo .full { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); white-space: nowrap; }
  }
</style>"""

BEACON = """<!-- Cloudflare Web Analytics --><script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{"token": "baa3382c2e8f47f09e2a5a5f8474ebf0"}'></script><!-- End Cloudflare Web Analytics -->"""

STEPS = """  <ol class="steps">
    <li><h3>Tell me the idea</h3><p>Email me what you need, in your own words. A rough list or a sketch is enough. I reply within one working day.</p></li>
    <li><h3>Fixed quote</h3><p>I write down every feature, the price and the timeline. Nothing starts until you agree.</p></li>
    <li><h3>Build with demos</h3><p>I build in small steps and send working demo links, so you see progress and steer it early.</p></li>
    <li><h3>Launch and handover</h3><p>I deploy it, hand over the code and accounts, and fix anything that comes up after launch.</p></li>
  </ol>"""


def esc(s):
    return html.escape(s, quote=True)


def strip(s):
    return re.sub(r"<[^>]+>", "", html.unescape(s))


def head(title, desc, url, up, jsonld):
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="theme-color" content="#f5f4ef">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{SITE}/assets/work/templates/forgeworks-manufacturing.jpg">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="{up}assets/fonts/bricolage.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{up}assets/th.css">{CSS}
<link rel="canonical" href="{url}">
<script type="application/ld+json">{json.dumps(jsonld, ensure_ascii=False)}</script>
</head>
<body>"""


def nav(up, subject):
    return f"""<header class="nav"><div class="bar">
  <a class="logo" href="{up}"><span class="mark" aria-hidden="true">TH</span><span class="full">Tabish Hassan</span></a>
  <ul>
    <li><a href="{up}services/">Services</a></li><li><a href="{up}#work">Work</a></li><li><a href="{up}apps/">Apps</a></li><li><a href="{up}blog/">Blog</a></li>
  </ul>
  <div class="right"><a class="btn primary" href="mailto:{MAIL}?subject={subject.replace(' ', '%20')}">Get a quote <span class="arr">↗</span></a></div>
</div></header>"""


def foot(up):
    return f"""<footer class="s-foot"><div class="wrap">
  <span>© 2026 Tabish Hassan · Software developer · Rawalpindi, Pakistan · working worldwide</span>
  <span><a href="{up}">Main site</a> · <a href="{up}services/">Services</a> · <a href="{up}privacy-policy.html">Privacy</a> · <a href="mailto:{MAIL}">{MAIL}</a></span>
</div></footer>
{BEACON}
</body>
</html>
"""


def contact(subject, line):
    s = subject.replace(" ", "%20")
    return f"""<section class="contact" id="contact"><div class="wrap">
  <p class="eyebrow mono" style="color:var(--lime)">Get a quote</p>
  <h2 class="big">Tell me what you <em>want to build.</em></h2>
  <div class="row">
    <p>{line} I reply within one working day with questions or a fixed quote. Small paid test jobs are welcome.</p>
    <div>
      <a class="btn primary" href="mailto:{MAIL}?subject={s}">Email {MAIL} <span class="arr">↗</span></a><br>
      <span class="mail">Tabish Hassan · Software developer</span>
    </div>
  </div>
</div></section>"""


PERSON = {"@type": "Person", "@id": f"{SITE}/#me", "name": "Tabish Hassan", "url": f"{SITE}/", "jobTitle": "Software developer"}


def page(p):
    url = f"{SITE}/services/{p['slug']}/"
    up = "../../"
    others = [o for o in PAGES if o is not p]
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "Service", "name": strip(p["eyebrow"]), "serviceType": strip(p["eyebrow"]), "description": p["desc"], "url": url,
         "provider": PERSON, "areaServed": "Worldwide",
         "hasOfferCatalog": {"@type": "OfferCatalog", "name": strip(p["eyebrow"]),
                             "itemListElement": [{"@type": "Offer", "itemOffered": {"@type": "Service", "name": strip(n), "description": strip(d)}} for n, d in p["build"]]}},
        {"@type": "FAQPage", "mainEntity": [{"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in p["faq"]]},
        {"@type": "BreadcrumbList", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE}/"},
            {"@type": "ListItem", "position": 2, "name": "Services", "item": f"{SITE}/services/"},
            {"@type": "ListItem", "position": 3, "name": strip(p["eyebrow"]), "item": url}]},
    ]}
    s = p["mail_subject"].replace(" ", "%20")
    facts = "\n".join(f"    <div><b>{a}</b><span>{b}</span></div>" for a, b in p["facts"])
    build = "\n".join(f"    <li><h3>{esc(n)}</h3><p>{esc(d)}</p></li>" for n, d in p["build"])
    see = lambda l: ' <a href="%s">See it</a>' % l if l else ""
    proof = "\n".join(f"    <div><b>{esc(n)}</b><p>{esc(d)}{see(l)}</p></div>" for n, d, l in p["proof"])
    faq = "\n".join(f"    <details><summary>{esc(q)}</summary><p>{esc(a)}</p></details>" for q, a in p["faq"])
    oth = "".join(f'<a href="../{o["slug"]}/">{esc(strip(o["eyebrow"]))}</a>' for o in others) + '<a href="../../websites/">Websites for local businesses</a>'
    return head(p["title"], p["desc"], url, up, jsonld) + "\n" + nav(up, p["mail_subject"]) + f"""

<main id="top">
<section class="s-hero"><div class="wrap">
  <p class="crumbs"><a href="../../">Home</a> / <a href="../">Services</a> / {esc(strip(p['eyebrow']))}</p>
  <p class="eyebrow mono">{p['eyebrow']}</p>
  <h1>{p['h1']}</h1>
  <p class="sub">{p['sub']}</p>
  <div class="cta">
    <a class="btn primary" href="mailto:{MAIL}?subject={s}">Get a fixed quote <span class="arr">↗</span></a>
    <a class="btn" href="#work">See the work</a>
  </div>
  <div class="facts">
{facts}
  </div>
</div></section>

<section class="block" style="padding-top:40px"><div class="wrap">
  <div class="head"><div><p class="eyebrow mono">What I build</p><h2 class="title">Things I can build <em>for you.</em></h2></div>
  <p class="lead">Not on the list? Ask anyway. If it runs in a browser, on an iPhone or on a server, I can most likely build it.</p></div>
  <ul class="cards">
{build}
  </ul>
</div></section>

<section class="block" id="work" style="padding-top:40px"><div class="wrap">
  <div class="head"><div><p class="eyebrow mono">Proof</p><h2 class="title">Work you can <em>check.</em></h2></div></div>
  <div class="proof">
{proof}
  </div>
</div></section>

<section class="block" style="padding-top:40px"><div class="wrap">
  <div class="head"><div><p class="eyebrow mono">How it works</p><h2 class="title">Clear steps, <em>no surprises.</em></h2></div></div>
{STEPS}
</div></section>

<section class="block" style="padding-top:40px"><div class="wrap">
  <div class="head"><div><p class="eyebrow mono">Questions</p><h2 class="title">Good to <em>know.</em></h2></div></div>
  <div class="faq">
{faq}
  </div>
</div></section>

<section class="block" style="padding-top:20px"><div class="wrap">
  <p class="eyebrow mono">Other services</p>
  <div class="others">{oth}</div>
</div></section>

{contact(p['mail_subject'], 'Email me a few lines about your project: what it should do, who will use it, and any deadline.')}
</main>

""" + foot(up)


def hub():
    url = f"{SITE}/services/"
    up = "../"
    title = "Hire a software developer: web, iOS, AI, business apps"
    desc = "Tabish Hassan builds web apps, iOS apps, custom business software, AI features and websites for clients worldwide. Fixed quotes, code you own."
    items = [(p["slug"] + "/", strip(p["eyebrow"]), p["desc"]) for p in PAGES] + [(u, n, d) for _, n, d, u in HUB_EXTRA]
    jsonld = {"@context": "https://schema.org", "@graph": [
        {"@type": "ProfessionalService", "name": "Tabish Hassan, software development", "url": url, "email": MAIL,
         "address": {"@type": "PostalAddress", "addressLocality": "Rawalpindi", "addressCountry": "PK"}, "areaServed": "Worldwide", "priceRange": "$1,000+",
         "founder": PERSON, "knowsAbout": ["React", "Next.js", "TypeScript", "Node.js", "Python", "Swift", "SwiftUI", "MongoDB", "AI integration", "Claude API", "OpenAI API", "MLX"]},
        {"@type": "ItemList", "itemListElement": [{"@type": "ListItem", "position": i + 1, "name": n, "url": SITE + "/services/" + u if not u.startswith("..") else SITE + "/websites/"} for i, (u, n, _) in enumerate(items)]},
    ]}
    cards = "\n".join(f'    <li style="padding:0;border:0;background:none"><a class="card" href="{u}"><h3>{esc(n)}</h3><p>{esc(d)}</p><span class="go">Read more →</span></a></li>' for u, n, d in items)
    return head(title, desc, url, up, jsonld) + "\n" + nav(up, "Project enquiry") + f"""

<main id="top">
<section class="s-hero"><div class="wrap">
  <p class="crumbs"><a href="../">Home</a> / Services</p>
  <p class="eyebrow mono">Services</p>
  <h1>One developer for <em>your whole project.</em></h1>
  <p class="sub">I am Tabish Hassan, a software developer in Pakistan working with clients worldwide. I build web apps, iPhone apps, business software, AI features and websites, from the first sketch to launch, and you own all the code.</p>
  <div class="cta">
    <a class="btn primary" href="mailto:{MAIL}?subject=Project%20enquiry">Get a fixed quote <span class="arr">↗</span></a>
    <a class="btn" href="../#work">See the work</a>
  </div>
  <div class="facts">
    <div><b>4+ years</b><span>Production React and TypeScript for a US software company.</span></div>
    <div><b>75 iOS apps</b><span>Live on the App Store.</span></div>
    <div><b>17 systems</b><span>Business software with live demos.</span></div>
    <div><b>From $1,000</b><span>Fixed quotes, agreed in writing before any code. Local business websites $499.</span></div>
  </div>
</div></section>

<section class="block" style="padding-top:40px"><div class="wrap">
  <div class="head"><div><p class="eyebrow mono">What I do</p><h2 class="title">Pick what you <em>need built.</em></h2></div>
  <p class="lead">Not sure which one fits? Email me the idea in your own words and I will tell you the simplest way to build it.</p></div>
  <ul class="cards">
{cards}
  </ul>
</div></section>

<section class="block" style="padding-top:40px"><div class="wrap">
  <div class="head"><div><p class="eyebrow mono">How it works</p><h2 class="title">Clear steps, <em>no surprises.</em></h2></div></div>
{STEPS}
</div></section>

<section class="block" style="padding-top:40px"><div class="wrap">
  <div class="head"><div><p class="eyebrow mono">Skills</p><h2 class="title">Tools I use <em>every day.</em></h2></div></div>
  <p class="lead" style="max-width:820px">React, Next.js and TypeScript · Node.js, Express and Python · MongoDB and PostgreSQL · Swift, SwiftUI, StoreKit 2 and SwiftData · Expo and PWAs · Claude and OpenAI APIs, Whisper and MLX for on-device AI · GSAP animation · accessibility (WCAG 2.1 AA) and performance.</p>
</div></section>

{contact('Project enquiry', 'Email me what you want to build, in your own words.')}
</main>

""" + foot(up)


def main():
    out = {"services/index.html": hub()}
    for p in PAGES:
        assert len(p["title"]) <= 60, (p["slug"], len(p["title"]))
        assert len(p["desc"]) <= 160, (p["slug"], len(p["desc"]))
        out[f"services/{p['slug']}/index.html"] = page(p)
    for rel, text in out.items():
        path = os.path.join(ROOT, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        print("wrote", rel)
    sm = os.path.join(ROOT, "sitemap.xml")
    s = open(sm).read()
    add = ""
    for rel in out:
        loc = SITE + "/" + rel.replace("index.html", "")
        if f"<loc>{loc}</loc>" not in s:
            add += f"  <url><loc>{loc}</loc><lastmod>{TODAY}</lastmod></url>\n"
    if add:
        s = s.replace("</urlset>", add + "</urlset>")
        open(sm, "w").write(s)
        print("sitemap: added", add.count("<url>"))


if __name__ == "__main__":
    main()

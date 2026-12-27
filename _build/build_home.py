"""Build index.html (v4 design: marigold hero, real app screens and screenshots) from the site data.

Usage: python3 _build/build_home.py             writes index.html
       python3 _build/build_home.py --preview   writes _build/v4/index.html (local only, never published)
App screens are assets/work/apps/<app id>.jpg. The previous design (the 3D hand) is in _build/build_home_v3.py:
run that to go back. All links are root-relative, so both outputs work the same.
"""
import html
import json
import re
import shutil
import subprocess
import tempfile
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "_build" / "data"
APPS = json.loads((D / "apps.json").read_text())
DETAILS = json.loads((D / "details.json").read_text())
E = lambda s: html.escape(str(s), quote=True)
MAIL = "mailto:tabishhassan01998@gmail.com?subject=Project%20enquiry"
N_APPS, N_CATS = len(APPS), len({a["cat"] for a in APPS})
WORK = json.loads((D / "work.json").read_text())
N_SYS, N_TPL = len(WORK["systems"]), len(WORK["templates"]) + 1  # plus Aurelo
DEMO_DOWN = {"PipeCore"}  # 22 Dec 2026: Render answers "no-server". Empty this set when the demo is back.
N_DEMO = N_SYS - len(DEMO_DOWN)
LIVE = "--preview" not in sys.argv
STORE = "/sass-products-hub/"
APPSTORE = "https://apps.apple.com/us/developer/tabish-hassan/id1885918100"


def month(iso):
    y, m, _ = iso.split("-")
    return f"{date(int(y), int(m), 1):%b} {y}"


WALL_COLS = 15


def wall():
    """All app icons as one image (assets/apps/wall.webp, rebuilt here), so the band is a single download."""
    apps = sorted(APPS, key=lambda a: a.get("released") or "", reverse=True)
    rows = -(-len(apps) // WALL_COLS)
    with tempfile.TemporaryDirectory() as tmp:
        for n, a in enumerate(apps):
            shutil.copy(ROOT / "assets" / "apps" / f'{a["id"]}.jpg', Path(tmp) / f"{n:03d}.jpg")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{tmp}/%03d.jpg", "-vf", f"scale=112:112:flags=lanczos,tile={WALL_COLS}x{rows}:color=0x0d0d0f",
                        "-frames:v", "1", "-c:v", "libwebp", "-quality", "82", str(ROOT / "assets" / "apps" / "wall.webp")], check=True)
    out = []
    for n, a in enumerate(apps):
        label = f'{a["name"]} · {a["cat"]} · on the App Store since {month(a["released"])}' if a.get("released") else f'{a["name"]} · {a["cat"]}'
        x, y = n % WALL_COLS * 100 / (WALL_COLS - 1), n // WALL_COLS * 100 / max(1, rows - 1)
        out.append(f'<a href="{E(a["url"])}" target="_blank" rel="noopener" data-l="{E(label)}" aria-label="{E(a["name"])} on the App Store" style="background-position:{x:.4g}% {y:.4g}%"></a>')
    return f'<style>.wall .icons a{{background-size:{WALL_COLS * 100}% {rows * 100}%}}</style>' + "".join(out)


def demo(name):
    return next(a[1] for a in DETAILS[f"system:{name}"]["actions"] if "demo" in a[0].lower())


def plate(kind, title, what, facts, img, alt, links, flip=False, dark=False, band=""):
    lis = "".join(f"<li>{E(f)}</li>" for f in facts)
    ls = "".join(f'<a href="{E(u)}"{" target=_blank rel=noopener" if u.startswith("http") else ""}>{E(t)}</a>' for t, u in links)
    return f'''<article class="band {band}"><div class="w plate{" flip" if flip else ""}">
  <figure class="shot{" dark" if dark else ""}"><img src="{img}" alt="{E(alt)}" loading="lazy"></figure>
  <div class="cap">
    <p class="kind">{E(kind)}</p>
    <h3>{E(title)}</h3>
    <p>{E(what)}</p>
    <ul>{lis}</ul>
    <p class="links">{ls}</p>
  </div>
</div></article>'''


CSS = r"""
@font-face{font-family:"Bricolage";src:url("/assets/fonts/bricolage.woff2") format("woff2");font-weight:200 800;font-display:swap}
@font-face{font-family:"Inter Tight";src:url("/assets/fonts/inter-tight.woff2") format("woff2");font-weight:100 900;font-display:swap}
:root{--paper:#f5f4ef;--ink:#0d0d0f;--ink2:#3a3a40;--mute:#66655e;--rule:rgba(13,13,15,.16);--blue:#2f45ff;--sun:#ffc533}
*{box-sizing:border-box}html{background:var(--paper)}
body{margin:0;background:var(--paper);color:var(--ink);font:400 17px/1.55 "Inter Tight",system-ui,sans-serif;-webkit-font-smoothing:antialiased}
a{color:inherit}img{display:block;max-width:100%}
.w{width:min(1180px,100% - 48px);margin-inline:auto}
.m{font-size:15px;line-height:1.45;color:var(--mute)}
/* top bar: a plain ruled line, no floating pill */
.top{border-bottom:1px solid var(--rule)}
.top .w{display:flex;align-items:center;gap:28px;height:64px}
.top .name{font:650 17px "Bricolage",sans-serif;letter-spacing:-.01em;text-decoration:none;margin-right:auto}
.top nav{display:flex;gap:24px}.top nav a{font-size:15px;text-decoration:none;color:var(--ink2)}.top nav a:hover{color:var(--blue)}
.top .hire{font-size:15px;font-weight:600;text-decoration:none;border-bottom:2px solid var(--blue);padding-bottom:1px}
/* hero: flat marigold, three real apps */
.top,.hero{background:var(--sun)}.top{border-bottom-color:rgba(13,13,15,.25)}
.hero{padding:0;overflow:hidden}
.hero .g{display:grid;grid-template-columns:minmax(0,1.08fr) minmax(0,.92fr);gap:40px;align-items:center;min-height:640px}
.hero .g>div:first-child{padding:56px 0}
.hero h1{margin:12px 0 22px;font:700 clamp(42px,5.9vw,82px)/.98 "Bricolage",sans-serif;letter-spacing:-.042em}
.hero .sub{max-width:31em;margin:0 0 30px;font-size:19px;color:#2a2618}
.hero .m{color:#3d3720}
.cta{display:flex;gap:22px;align-items:center;flex-wrap:wrap}
.cta .go{padding:16px 26px;background:var(--ink);color:#fff;font-weight:600;text-decoration:none;border-radius:6px}.cta .go:hover{background:var(--blue)}
.cta .see{font-weight:600;text-decoration:none;border-bottom:2px solid var(--ink)}
.where{margin:32px 0 0;display:flex;gap:6px 18px;flex-wrap:wrap}.where b{color:var(--ink);font-weight:600}
.ph{display:block;text-decoration:none}
.ph .scr{display:block;padding:2.6%;border-radius:15% / 7%;background:#0b0b0d;box-shadow:0 26px 50px -22px rgba(13,13,15,.65)}
.ph img{width:100%;height:auto;border-radius:13% / 6%}
.trio{position:relative;align-self:stretch;min-height:640px}
.trio .ph{position:absolute;width:43%}.trio .nm{display:none}
.trio .h1{left:0;top:150px;--r:-7deg}.trio .h2{left:28.5%;top:44px;z-index:2;--r:0deg}.trio .h3{right:0;top:176px;--r:7deg}
.trio .ph{transform:translateY(var(--y,0)) rotate(var(--r))}
.trio .scr{transition:transform .3s ease}.trio .ph:hover .scr{transform:translateY(-14px)}
/* every app, one band */
.wall{position:relative;z-index:3;background:var(--ink);color:#fff;padding:22px 0 16px}
.wall .icons{display:grid;grid-template-columns:repeat(25,1fr);gap:8px}
.wall .icons a{display:block;aspect-ratio:1;border-radius:22%;overflow:hidden;transition:transform .15s ease;background:url(/assets/apps/wall.webp) no-repeat}
.wall a:hover,.wall a:focus-visible{transform:scale(1.45);position:relative;z-index:2}
.wall a.skip,.wall a.skip:focus-visible{transform:none;border-radius:8px;position:absolute;z-index:200}
.skip{position:absolute;left:-999px;top:8px;z-index:200;background:#fff;color:#0d0d0f;padding:10px 16px;border-radius:8px;font-weight:600;text-decoration:none}.skip:focus{left:8px}main:focus,[tabindex="-1"]:focus{outline:none}

.wall .tag{display:flex;justify-content:space-between;gap:16px;margin:14px 0 0;color:#a9a8a0}.wall .tag span:first-child{color:#fff}
.hero>.w:last-child{max-width:none;width:100%;background:var(--paper)}
/* phones that slide with the page */
.shelf{padding:92px 0 100px;overflow:hidden}
.shelf .head{display:flex;justify-content:space-between;align-items:baseline;gap:20px;flex-wrap:wrap;margin-bottom:40px}
.shelf h2{margin:0;font:650 clamp(30px,3.6vw,46px)/1.08 "Bricolage",sans-serif;letter-spacing:-.03em}
.rail{overflow-x:auto;scrollbar-width:none;padding:0 max(24px,calc((100vw - 1180px)/2))}.rail::-webkit-scrollbar{display:none}
.track{display:flex;gap:34px;width:max-content;transform:translateX(var(--x,0));will-change:transform}
.track .ph{width:236px}.track .ph:nth-child(even){margin-top:54px}
.track .nm{display:block;margin-top:16px;font-size:15px;color:var(--mute)}.track .nm b{display:block;font:650 18px "Bricolage",sans-serif;color:var(--ink)}
.track .ph:hover .nm b{color:var(--blue)}
/* the four numbers, as a ruled table row */
.facts{display:grid;grid-template-columns:repeat(4,1fr);width:min(1180px,100% - 48px);margin:0 auto;border-bottom:1px solid var(--rule)}
.facts div{padding:30px 20px 32px 0}.facts div+div{padding-left:20px;border-left:1px solid var(--rule)}
.facts b{display:block;font:700 64px/1 "Bricolage",sans-serif;letter-spacing:-.03em}
.facts span{display:block;margin-top:8px;font-size:15px;color:var(--ink2)}
/* work */
.work{padding:0}
.work h2{margin:10px 0 14px;font:650 clamp(32px,4vw,52px)/1.05 "Bricolage",sans-serif;letter-spacing:-.03em}
.work .lead{max-width:38em;margin:0 0 44px;font-size:19px;color:var(--ink2)}
.clients{width:100%;border-collapse:collapse;margin:0 0 14px}
.clients caption{text-align:left;padding:0 0 12px}
.clients th,.clients td{padding:16px 16px 16px 0;border-top:1px solid var(--rule);text-align:left;vertical-align:top;font-size:16px}
.clients tr:first-child th,.clients tr:first-child td{border-top:1px solid var(--ink)}
.clients th{font:650 19px/1.25 "Bricolage",sans-serif;width:34%}
.clients td.m{white-space:nowrap;padding-right:0;text-align:right}
.clients tr:last-child th,.clients tr:last-child td{border-bottom:1px solid var(--rule)}
.private{margin:0 0 84px;font-size:15px;color:var(--mute)}
.plate{display:grid;grid-template-columns:minmax(0,1.35fr) minmax(0,1fr);gap:48px;align-items:center}
.band{padding:88px 0}.band.blue{background:var(--blue);color:#fff}.band.black{background:#0d0d0f;color:#fff}
.band .cap p,.band .cap .kind{color:rgba(255,255,255,.86)}.band .cap li,.band .cap li:last-child{border-color:rgba(255,255,255,.28)}.band .links a{border-color:var(--sun)}.band .cap h3{font-size:clamp(36px,4.4vw,58px);line-height:1;font-weight:700}
.band .shot{border:0;box-shadow:0 34px 70px -30px rgba(0,0,0,.7)}.band .shot img{border-radius:4px}
.plate.flip .shot{order:2}
.plate.flip{grid-template-columns:minmax(0,1fr) minmax(0,1.35fr)}
.shot{margin:0;border:1px solid var(--rule);background:#fff}
.shot.dark{background:#111}
.shot img{width:100%;height:auto}
.cap .kind{margin:0 0 6px;font-size:15px;color:var(--mute)}
.cap h3{margin:0 0 10px;font:650 30px/1.1 "Bricolage",sans-serif;letter-spacing:-.02em}
.cap p{margin:0 0 14px;color:var(--ink2)}
.cap ul{margin:0 0 18px;padding:0;list-style:none}
.cap li{padding:8px 0;border-top:1px solid var(--rule);font-size:15.5px}
.cap li:last-child{border-bottom:1px solid var(--rule)}
.links{display:flex;gap:22px;flex-wrap:wrap}.links a{font-weight:600;text-decoration:none;border-bottom:2px solid var(--blue)}
.more{display:grid;grid-template-columns:repeat(4,1fr);gap:18px;margin:0 0 16px}
.more a{text-decoration:none}.more img{border:1px solid var(--rule);aspect-ratio:16/10;object-fit:cover;object-position:top left}
.more b{display:block;margin-top:9px;font:650 16px "Bricolage",sans-serif}.more span{font-size:14px;color:var(--mute)}
.all{font-weight:600;text-decoration:none;border-bottom:2px solid var(--ink)}
html{scroll-behavior:smooth;scroll-padding-top:24px}
a:focus-visible,summary:focus-visible{outline:3px solid var(--blue);outline-offset:3px}
.sec{padding:84px 0;border-top:1px solid var(--rule)}
#systems{background:#fff}.sec h2{margin:0 0 14px;font:650 clamp(30px,3.6vw,46px)/1.08 "Bricolage",sans-serif;letter-spacing:-.03em}
.sec .lead{max-width:40em;margin:0 0 36px;font-size:18px;color:var(--ink2)}
.tl{font-weight:600;text-decoration:none;border-bottom:2px solid var(--blue)}
.split{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,2fr);gap:64px;align-items:start}
/* services: a price list */
.svc{display:grid;grid-template-columns:minmax(0,15em) minmax(0,1fr) auto;gap:6px 32px;padding:22px 0;border-top:1px solid var(--rule);text-decoration:none}
.svc:last-child{border-bottom:1px solid var(--rule)}
.svc h3{margin:0;font:650 22px/1.2 "Bricolage",sans-serif;letter-spacing:-.015em}
.svc p{margin:0;color:var(--ink2)}.svc span{font-weight:600;white-space:nowrap}
.svc{transition:padding .18s ease,background .18s ease}.svc:hover{background:var(--sun);padding-inline:18px}
/* systems: an index with one screenshot beside it */
.idx{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,1fr);gap:56px;align-items:start}
.sys{display:grid;grid-template-columns:7.5em minmax(0,1fr) auto auto;gap:4px 18px;align-items:baseline;padding:11px 0;border-top:1px solid var(--rule)}
.sys:last-child{border-bottom:1px solid var(--rule)}
.sys b{font:650 18px "Bricolage",sans-serif}.sys span{color:var(--ink2);font-size:15.5px}
.sys a{font-size:15px;font-weight:600;text-decoration:none;white-space:nowrap}.sys a:hover{color:var(--blue)}.sys a+a{font-weight:400;color:var(--mute)}
.sys.on b{color:var(--blue)}
.look{position:sticky;top:28px;margin:0}.look img{width:100%;height:auto;aspect-ratio:16/10;object-fit:cover;object-position:top left;border:1px solid var(--rule);background:#fff}
.look figcaption{margin-top:12px;min-height:3.1em;color:var(--ink2)}
/* templates */
.tpls{display:grid;grid-template-columns:repeat(3,1fr);gap:30px 22px;margin:0 0 30px}
.tpls a{text-decoration:none}.tpls a:first-child{grid-column:span 2;grid-row:span 2}.tpls img{transition:transform .25s ease}.tpls a:hover img{transform:translateY(-6px)}.tpls img{width:100%;height:auto;aspect-ratio:16/10;object-fit:cover;object-position:top;border:1px solid var(--rule)}
.tpls b{display:block;margin-top:10px;font:650 17px "Bricolage",sans-serif}.tpls span{font-size:15px;color:var(--mute)}
/* process and history */
.steps{margin:0;padding:0;list-style:none;counter-reset:s}
.steps li{display:grid;grid-template-columns:2.2em minmax(0,1fr);padding:18px 0;border-top:1px solid var(--rule);counter-increment:s}
.steps li::before{content:counter(s);font:650 22px/1.2 "Bricolage",sans-serif;color:var(--blue)}
.steps li:last-child,.hist div:last-child{border-bottom:1px solid var(--rule)}
.steps h3,.hist h3{margin:0 0 4px;font:650 20px/1.25 "Bricolage",sans-serif}.steps p,.hist p{margin:0;color:var(--ink2)}
.hist{margin:0}.hist div{display:grid;grid-template-columns:9.5em minmax(0,1fr);gap:4px 24px;padding:20px 0;border-top:1px solid var(--rule)}.hist .yr{color:var(--mute)}
/* products */
.prods{display:grid;grid-template-columns:1fr 1fr;gap:0 48px;margin:0 0 28px}
.prods a{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:4px 20px;padding:18px 0;border-top:1px solid var(--rule);text-decoration:none}
.prods h3{margin:0;font:650 19px/1.25 "Bricolage",sans-serif}.prods a:hover h3{color:var(--blue)}.prods p{grid-column:1/-1;margin:0;font-size:15.5px;color:var(--ink2)}
/* contact */
.duo{display:grid;grid-template-columns:1fr 1fr;gap:64px}
.rows{margin:22px 0 26px}.rows a{display:block;padding:16px 0;border-top:1px solid var(--rule);text-decoration:none}.rows a:last-child{border-bottom:1px solid var(--rule)}
.rows h3{margin:0;font:650 19px/1.3 "Bricolage",sans-serif}.rows p{margin:4px 0 0;font-size:15.5px;color:var(--ink2)}.rows a:hover h3{color:var(--blue)}
.end{background:var(--sun);color:var(--ink);padding:96px 0 0}.end.tail{padding:0 0 34px}
.end h2{margin:0 0 16px;font:650 clamp(36px,5vw,64px)/1.04 "Bricolage",sans-serif;letter-spacing:-.035em}
.end .lead{max-width:34em;margin:0 0 30px;font-size:19px;color:#2a2618}
.end .mail{display:inline-block;font:650 clamp(19px,3vw,34px)/1.2 "Bricolage",sans-serif;text-decoration:none;border-bottom:3px solid var(--ink);overflow-wrap:anywhere}
.end .foot{display:flex;flex-wrap:wrap;gap:10px 22px;margin-top:88px;padding-top:22px;border-top:1px solid rgba(13,13,15,.3);font-size:15px;color:#3d3720}
.end .foot a{text-decoration:none}.end .foot a:hover{color:var(--ink);text-decoration:underline}.end .foot span{margin-right:auto}
.menu{display:none;position:relative}.menu summary{cursor:pointer;list-style:none;font-size:15px;padding:12px 0}.menu summary::-webkit-details-marker{display:none}
.menu div{position:absolute;right:0;top:46px;z-index:9;display:grid;min-width:210px;padding:8px 18px;background:var(--paper);border:1px solid var(--ink)}
.menu div a{padding:11px 0;text-decoration:none}.menu div a+a{border-top:1px solid var(--rule)}
@media (max-width:900px){
 .top nav{display:none}.menu{display:block}.sec{padding:64px 0}.split,.idx{grid-template-columns:1fr;gap:30px}.look{display:none}.svc{grid-template-columns:1fr auto}.svc p{grid-column:1/-1;grid-row:2}.tpls{grid-template-columns:1fr 1fr}.prods{grid-template-columns:1fr}.duo{grid-template-columns:1fr;gap:54px}.hero .g{grid-template-columns:1fr;gap:0;min-height:0}.hero .g>div:first-child{padding:44px 0 26px}.trio{min-height:0;height:min(104vw,620px);width:min(100%,560px);margin:0 auto}.trio .h1{top:22%}.trio .h2{top:4%}.trio .h3{top:26%}.wall .icons{grid-template-columns:repeat(15,1fr)}.band{padding:60px 0}.shelf{padding:64px 0 70px}.track{gap:22px}.track .ph{width:190px}
 .facts{grid-template-columns:1fr 1fr}.facts div:nth-child(3){border-left:0;padding-left:0}.facts div:nth-child(n+3){border-top:1px solid var(--rule)}
 .plate,.plate.flip{grid-template-columns:1fr;gap:26px}.plate.flip .shot{order:0}
 .clients th{width:auto}.clients td.m{display:none}.more{grid-template-columns:1fr 1fr}
}
@media (max-width:520px){.facts{width:calc(100% - 32px)}.sys{grid-template-columns:minmax(0,1fr) auto auto}.sys span{grid-column:1/-1;grid-row:2}.svc{grid-template-columns:1fr}.svc p{grid-row:auto}.tpls{gap:24px 14px}.hist div{grid-template-columns:1fr}.end .foot span{width:100%}.w{width:calc(100% - 32px)}.wall .icons{grid-template-columns:repeat(10,1fr);gap:6px}.wall .tag span:last-child{display:none}.facts b{font-size:48px}.tpls a:first-child{grid-row:auto}.clients tr{display:block;border-top:1px solid var(--rule);padding:14px 0}.clients tr:first-child{border-top:1px solid var(--ink)}.clients th,.clients td{display:block;border:0!important;padding:0}.clients td{margin-top:4px;color:var(--ink2)}.clients td.m{display:none}}
"""

SERVICES = [
    ("Web apps and SaaS", "Front end and back end: products with sign-in, billing, dashboards and an API, deployed and monitored. React, Next.js, TypeScript, Node.js, NestJS, MongoDB, PostgreSQL.", "from $1,000", "/services/web-app-development/"),
    ("Business systems", "ERP, point of sale, HR, stock and billing, with roles, approvals and an audit log.", "from $1,000", "/services/custom-business-software/"),
    ("iOS apps", "Native SwiftUI apps with subscriptions, widgets and offline storage, submitted to the App Store for you.", "from $1,000", "/services/ios-app-development/"),
    ("Websites", "Marketing sites for real businesses, built new or from one of my templates.", "templates from $29.99", "/websites/"),
    ("AI features", "Assistants, document reading and search inside a product you already have.", "from $1,000", "/services/ai-integration/"),
    ("White-label for agencies", "I build under your brand and to your process. The client stays yours.", "per project", "/services/white-label-development/"),
]
SYSTEMS = [("GymWren", "Gym and fitness"), ("ClinArbor", "Clinic"), ("Passwell", "Restaurant point of sale"), ("Binwright", "Stock and warehouse"),
           ("Keyfold", "Hotel"), ("SlateOne", "School"), ("StaffCairn", "HR"), ("PipeCore", "CRM and sales"), ("Sumwright", "Accounting"),
           ("LessonMoor", "Online courses"), ("Lettrove", "Property rentals"), ("ChairTime", "Salon and spa"), ("RouteBase", "Fleet and delivery"),
           ("DispatchDesk", "Field service"), ("GatherOps", "Events and tickets"), ("ShelfMark", "Library"), ("BillPath", "Retail billing")]
assert {n for n, _ in SYSTEMS} == set(WORK["systems"])
TEMPLATES = [("dastarkhwan-desi", "Dastarkhwan", "Restaurant"), ("amina-doctor-clinic", "Dr. Amina Rahman", "Clinic"), ("form-field-architecture", "Form / Field", "Architecture studio"),
             ("cedar-school", "Cedar School", "School"), ("rep-reset-gym", "Rep / Reset", "Gym")]
STEPS = [("Scope", "We turn your idea into a written spec and a fixed quote, so we agree on every feature before I write code."),
         ("Build", "I build in small steps and share a working demo you can click through as it grows."),
         ("Launch", "I handle deployment, App Store submission, data migration and handover notes. You own all the code."),
         ("Support", "Fixes, updates and new features after launch.")]
HISTORY = [("2023 to now", "Freelance developer", "A volunteer-matching platform for a US non-profit, plus business systems for clients in Pakistan. My own apps and products alongside."),
           ("July 2022 to Oct 2026", "Frontend developer, CitrusBits", "React and TypeScript across five portals of a US healthcare product, with WCAG 2.1 AA accessibility work. Before that, the online ordering site for Rubio's Coastal Grill: 40% faster page loads, and it passed ADA audits."),
           ("2017 to 2021", "BS Software Engineering, The University of Lahore", "")]
PRODUCTS = {
    "product:mlx-caption": "Subtitles for any video in up to 100 languages, made on your own Mac.",
    "product:shipkit-for-ios": "A SwiftUI starter kit with StoreKit 2 and SwiftData, plus an App Store compliance checklist.",
    "product:plinth": "A Next.js 15 starter with sign-in, a credit-based billing ledger and a streaming AI chat.",
    "product:ai-automation-templates": "Three Python automations on the Claude API: content repurposing, customer-voice mining and support drafts.",
}

BY_ID = {str(a["id"]): a for a in APPS}
HERO_PHONES = ["6795020153", "6802963628", "6788760648"]  # FamilyDinner, CurbNotes, TypeMaster
SHELF = ["6806553919", "6788760886", "6792655799", "6788760138", "6788760809", "6788760630", "6802781063", "6792656058"]


def phone(i, cls="", lazy=True):
    a = BY_ID[i]
    return (f'<a class="ph {cls}" href="{E(a["url"])}" target="_blank" rel="noopener"><span class="scr"><img src="/assets/work/apps/{i}.jpg" alt="{E(a["name"])} app screen" width="480" height="1044"{" loading=lazy" if lazy else ""}></span>'
            f'<span class="nm"><b>{E(a["name"])}</b> {E(a["cat"])}</span></a>')


heroph = "".join(phone(i, f"h{n}", False) for n, i in enumerate(HERO_PHONES, 1))
shelf = "".join(phone(i) for i in SHELF)
ext = lambda u: ' target="_blank" rel="noopener"' if u.startswith("http") else ""
services = "".join(f'<a class="svc" href="{u}"><h3>{E(t)}</h3><p>{E(d)}</p><span>{E(c)}</span></a>' for t, d, c, u in SERVICES)
systems = "".join(f'<div class="sys{" on" if i == 0 else ""}" data-img="/{E(WORK["systems"][n])}" data-t="{E(DETAILS["system:" + n]["subtitle"])}"><b>{E(n)}</b><span>{E(c)}</span>'
                  + ('<a></a>' if n in DEMO_DOWN else f'<a href="{E(demo(n))}" target="_blank" rel="noopener" aria-label="{E(n)} live demo">Demo</a>') +
                  
                  f'<a href="{E(DETAILS["system:" + n]["buy"])}" target="_blank" rel="noopener" aria-label="{E(n)} source code, $99">Code $99</a></div>' for i, (n, c) in enumerate(SYSTEMS))
TPL = {t["slug"]: t for t in WORK["templates"]}
templates = "".join(f'<a href="/{E(TPL[k]["demo"])}"><img src="/{E(TPL[k]["img"])}" alt="{E(n)} website template" loading="lazy" width="1000" height="625"><b>{E(n)}</b><span>{E(c)}, ${E(TPL[k]["price"])}</span></a>' for k, n, c in TEMPLATES)
steps = "".join(f"<li><div><h3>{E(t)}</h3><p>{E(d)}</p></div></li>" for t, d in STEPS)
history = "".join(f'<div><span class="yr">{E(y)}</span><section><h3>{E(t)}</h3>{f"<p>{E(d)}</p>" if d else ""}</section></div>' for y, t, d in HISTORY)


def product(k):
    d = DETAILS[k]
    u = "/mlx-caption/" if k == "product:mlx-caption" else (d.get("actions") or [["", STORE]])[0][1]
    return (f'<a href="{E(u)}"{ext(u)}><h3>{E(d["title"].split(" — ")[0].split(":")[0])}</h3><span class="m">{E(dict(d["facts"]).get("Price", ""))}</span><p>{E(PRODUCTS[k])}</p></a>')


products = "".join(map(product, PRODUCTS))

TOOLS = [("app-cost-calculator", "App Cost Calculator", "Pick platforms, screens and features. Get hours, price, timeline and yearly upkeep."),
         ("website-cost-calculator", "Website Cost Calculator", "Builder, WordPress, freelancer or agency: the first year and every year after."),
         ("clipping-tool", "Clipping Tool", "Turn a gameplay video into vertical clips for Shorts, TikTok and Reels, in your browser.")]
assert all((ROOT / "tools" / k / "index.html").exists() for k, _, _ in TOOLS)
tools = "".join(f'<a href="/tools/{k}/"><h3>{E(t)}</h3><p>{E(d)}</p></a>' for k, t, d in TOOLS)


def posts():
    """The business guides, then the newest tests. Trend and AI-tool articles are left off the home page."""
    found = []
    for f in (ROOT / "blog").glob("*/index.html"):
        h = f.read_text()
        sec, day, head = (re.search(rf'"{k}": "((?:[^"\\\\]|\\\\.)+)"', h) for k in ("articleSection", "datePublished", "headline"))
        if sec and day and head:
            found.append((day[1], sec[1], json.loads(f'"{head[1]}"'), f.parent.name))
    found.sort(reverse=True)
    pick = [x for x in found if x[1] == "Guides for businesses"][:3] + [x for x in found if x[1] == "Web performance"][:3]
    return "".join(f'<a href="/blog/{slug}/"><span class="m">{"Guide" if sec.startswith("Guides") else "Test"}</span><h3>{E(head)}</h3></a>' for _, sec, head, slug in pick)


LIVE_HEAD = """<link rel="canonical" href="https://tabishapps.com/">
<meta property="og:title" content="Tabish Hassan, software developer">
<meta property="og:type" content="website">
<meta property="og:url" content="https://tabishapps.com/">
<meta property="og:image" content="https://tabishapps.com/assets/home-card.jpg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:description" content="iOS apps on the App Store, business systems with live demos, and client systems in production. Open to new projects.">
<meta name="twitter:card" content="summary_large_image">
<script type="application/ld+json">{"@context":"https://schema.org","@graph":[{"@type":"Person","@id":"https://tabishapps.com/#me","name":"Tabish Hassan","url":"https://tabishapps.com/","jobTitle":"Software developer","email":"mailto:hello@tabishapps.com","address":{"@type":"PostalAddress","addressLocality":"Rawalpindi","addressCountry":"PK"},"sameAs":["https://github.com/tabishhassan5121472","https://x.com/TabishHassanDev","https://dev.to/tabishhassan5121472","https://tabishhassan.hashnode.dev","https://apps.apple.com/us/developer/tabish-hassan/id1885918100"]},{"@type":"WebSite","@id":"https://tabishapps.com/#site","url":"https://tabishapps.com/","name":"Tabish Hassan","publisher":{"@id":"https://tabishapps.com/#me"}}]}</script>"""
BEACON = """<script defer src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{"token": "baa3382c2e8f47f09e2a5a5f8474ebf0"}'></script>"""

PAGE = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Tabish Hassan: web apps, business systems and iOS apps</title>
<meta name="description" content="Full-stack developer in Pakistan: React, Next.js, Node.js and NestJS web apps, {N_SYS} business systems, {N_APPS} iOS apps and client systems in production.">
<meta name="theme-color" content="#f5f4ef">
{LIVE_HEAD if LIVE else '<meta name="robots" content="noindex">'}
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
<link rel="preload" href="/assets/fonts/bricolage.woff2" as="font" type="font/woff2" crossorigin>
<style>{CSS}</style>
</head>
<body>
<a class="skip" href="#top">Skip to content</a>
<header class="top"><div class="w">
  <a class="name" href="#top">Tabish Hassan</a>
  <nav aria-label="Main"><a href="#work">Work</a><a href="#services">Services</a><a href="#systems">Systems</a><a href="/apps/">Apps</a><a href="/tools/">Tools</a><a href="/blog/">Blog</a><a href="/about/">About</a></nav>
  <a class="hire" href="{MAIL}">Start a project</a>
  <details class="menu"><summary>Menu</summary><div><a href="#work">Work</a><a href="#services">Services</a><a href="#systems">Systems</a><a href="#templates">Templates</a><a href="/apps/">Apps</a><a href="/tools/">Tools</a><a href="/blog/">Blog</a><a href="/about/">About</a><a href="#contact">Contact</a></div></details>
</div></header>

<main id="top" tabindex="-1">
<section class="hero"><div class="w">
  <div class="g">
    <div>
      <p class="m">Full-stack developer · Rawalpindi, Pakistan</p>
      <h1>I build web apps, business systems and iOS apps.</h1>
      <p class="sub">Front end and back end in React, Next.js, Node.js and NestJS, with 4+ years of production React and TypeScript. 3 client systems in production, {N_SYS} business systems ({N_DEMO if DEMO_DOWN else "all"} with a live demo), and {N_APPS} apps on the App Store.</p>
      <div class="cta"><a class="go" href="{MAIL}">Start a project</a><a class="see" href="#work">See the work</a></div>
      <p class="where m"><span>Open to new projects</span><span>UTC+5</span><span>My time now: <b id="clock">--:--</b></span></p>
    </div>
    <div class="trio">{heroph}</div>
  </div>
</div>
<div class="wall" id="apps"><a class="skip" href="#after-apps">Skip the app icons</a><div class="w">
  <div class="icons">{wall()}</div>
  <p class="tag m"><span id="tag">All {N_APPS} apps, newest first. Every icon opens its App Store page.</span><span>{N_CATS} categories</span></p>
</div></div>
<div class="w" id="after-apps" tabindex="-1">
  <div class="facts">
    <div><b>{N_APPS}</b><span>iOS apps live on the App Store</span></div>
    <div><b>{N_SYS}</b><span>business systems{f", {N_DEMO} with live demos" if DEMO_DOWN else " with live demos"}</span></div>
    <div><b>{N_TPL}</b><span>website templates for businesses</span></div>
    <div><b>3</b><span>client systems in production</span></div>
  </div>
</div></section>

<section class="shelf" aria-label="Some of my iOS apps">
  <div class="w head"><h2>A few of the apps, up close</h2><a class="tl" href="/apps/">Browse all {N_APPS}</a></div>
  <div class="rail" tabindex="0"><div class="track">{shelf}</div></div>
</section>

<section class="work" id="work"><div class="w">
  <h2>Three client systems, and two products of mine</h2>
  <p class="lead">The client work comes first. Below it are products I built and sell myself, which you can open and click through.</p>

  <table class="clients">
    <caption class="m">Client systems in production</caption>
    <tr><th>Manufacturing ERP and company website</th><td>For an AC-parts manufacturer in Pakistan</td><td class="m">Next.js · Express · MongoDB</td></tr>
    <tr><th>Sales and distribution management</th><td>For a distribution business in Pakistan, with an installable phone app</td><td class="m">React · Node.js · PWA</td></tr>
    <tr><th>Volunteer matchmaking platform</th><td>For a non-profit in the United States</td><td class="m">React · Express · Render</td></tr>
  </table>
  <p class="private">These belong to the clients, so there are no public screenshots. Passwell, below, is the closest thing I can show in public.</p>

</div>
{plate("Restaurant point of sale", "Passwell", DETAILS["system:Passwell"]["subtitle"],
       ["Floor plan, orders and kitchen display", "Stock counted down per recipe", "Roles, shifts, cash drawer and audit trail"],
       "/assets/work/systems/passwell.jpg", "Passwell floor plan screen with twelve tables, five of them cooking",
       [("Open the live demo ↗", demo("Passwell")), (f"All {N_SYS} systems", "#systems")], band="blue")}

{plate("Mac app", "MLX Caption", "Turns a video into timed subtitles in up to 100 languages, entirely on the Mac. Nothing is uploaded.",
       ["Runs on Apple silicon with MLX and Whisper", "Transcript, scene notes and summary", "Sold once, no subscription"],
       "/mlx-caption/transcript.jpg", "MLX Caption showing a video with Welsh subtitles and a Japanese transcript",
       [("See MLX Caption", "/mlx-caption/")], flip=True, dark=True, band="black")}
</section>

<section class="sec" id="services"><div class="w">
  <h2>What I take on</h2>
  <p class="lead">You get a written quote with every feature listed before I start, and the price stays fixed.</p>
  <div>{services}</div>
</div></section>

<section class="sec" id="systems"><div class="w">
  <h2>{N_SYS} business systems</h2>
  <p class="lead">Each one has sign-in, roles, billing plans and an audit log, and is sold once as full source code for $99. I can also adapt one to your business. The demos run on free hosting, so the first visit can take up to a minute to wake up. All demo data is made up.</p>
  <div class="idx"><div id="syslist">{systems}</div>
    <figure class="look"><img id="lookimg" src="/{E(WORK["systems"][SYSTEMS[0][0]])}" alt="Screenshot of the selected system" width="1200" height="750" loading="lazy"><figcaption id="lookcap">{E(DETAILS["system:" + SYSTEMS[0][0]]["subtitle"])}</figcaption></figure></div>
</div></section>

<section class="sec" id="templates"><div class="w">
  <h2>Website templates</h2>
  <p class="lead">Next.js sites for cafes, clinics, schools, gyms and restaurants. All the text and photos live in one file, so they are quick to make yours. These open as live demos.</p>
  <div class="tpls">{templates}</div>
  <a class="tl" href="/websites/">More website templates</a>
</div></section>

<section class="sec" id="process"><div class="w split">
  <h2>How a project goes</h2>
  <ol class="steps">{steps}</ol>
</div></section>

<section class="sec" id="experience"><div class="w split">
  <div><h2>Where I've worked</h2><a class="tl" href="/about/">More about me</a></div>
  <div class="hist">{history}</div>
</div></section>

<section class="sec" id="products"><div class="w">
  <h2>Products I sell</h2>
  <p class="lead">These came out of building everything above.</p>
  <div class="prods">{products}</div>
  <a class="tl" href="{STORE}">Everything in the store</a>
</div></section>

<section class="sec" id="more"><div class="w duo">
  <div><h2>Free tools</h2><div class="rows">{tools}</div><a class="tl" href="/tools/">All the tools</a></div>
  <div><h2>From the blog</h2><div class="rows">{posts()}</div><a class="tl" href="/blog/">All the articles</a></div>
</div></section>

<section class="end" id="contact"><div class="w">
  <h2>Tell me what you want to build</h2>
  <p class="lead">I reply within two business days with questions, a plan and a quote.</p>
  <a class="mail" href="{MAIL}">tabishhassan01998@gmail.com</a>
</div></section>
</main>

<footer class="end tail"><div class="w">
  <div class="foot"><span>© 2026 Tabish Hassan</span><a href="/services/">Services</a><a href="/websites/">Websites</a><a href="/apps/">Apps</a><a href="{APPSTORE}" target="_blank" rel="noopener">App Store</a><a href="/mlx-caption/">MLX Caption</a><a href="{STORE}">Store</a><a href="/tools/">Free tools</a><a href="/blog/">Blog</a><a href="/about/">About</a><a href="/privacy-policy.html">App privacy</a><a href="/terms-of-service.html">App terms</a><a href="/support.html">App support</a></div>
</div></footer>
<script>
(() => {{
  const clock = document.getElementById('clock');
  const tick = () => clock.textContent = new Intl.DateTimeFormat('en-GB', {{hour: '2-digit', minute: '2-digit', timeZone: 'Asia/Karachi'}}).format(new Date());
  tick(); setInterval(tick, 20000);
  const tag = document.getElementById('tag'), idle = tag.textContent, wall = document.querySelector('.wall .icons');
  const show = e => {{ const a = e.target.closest('a'); if (a) tag.textContent = a.dataset.l; }};
  wall.addEventListener('mouseover', show); wall.addEventListener('focusin', show);
  wall.addEventListener('mouseleave', () => tag.textContent = idle);
  const list = document.getElementById('syslist'), img = document.getElementById('lookimg'), cap = document.getElementById('lookcap');
  const pick = e => {{ const r = e.target.closest('.sys'); if (!r || r.classList.contains('on')) return;
    list.querySelector('.on').classList.remove('on'); r.classList.add('on'); img.src = r.dataset.img; cap.textContent = r.dataset.t; }};
  list.addEventListener('mouseover', pick); list.addEventListener('focusin', pick);
  // Phones move with the scroll position; nothing moves on its own.
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches && matchMedia('(min-width: 901px)').matches) {{
    const shelf = document.querySelector('.shelf'), rail = shelf.querySelector('.rail'), track = shelf.querySelector('.track'), trio = document.querySelectorAll('.trio .ph');
    let queued = false;
    const move = () => {{ queued = false;
      const r = shelf.getBoundingClientRect(), t = Math.min(1, Math.max(0, (innerHeight - r.top) / (innerHeight + r.height)));
      const pad = parseFloat(getComputedStyle(rail).paddingLeft), far = Math.max(0, track.scrollWidth + pad * 2 - innerWidth);
      track.style.setProperty('--x', `${{-far * Math.min(1, Math.max(0, (t - .22) / .56))}}px`);
      if (scrollY < innerHeight) trio.forEach((p, i) => p.style.setProperty('--y', `${{-scrollY * [.05, .16, .09][i]}}px`)); }};
    addEventListener('scroll', () => {{ if (!queued) {{ queued = true; requestAnimationFrame(move); }} }}, {{passive: true}});
    addEventListener('resize', move); rail.style.overflowX = 'hidden'; move();
    track.addEventListener('focusin', e => {{ rail.scrollLeft = 0; const a = e.target.getBoundingClientRect(); if (a.right > innerWidth || a.left < 0) rail.scrollLeft = a.left - 60; }});
  }}
  const menu = document.querySelector('.menu'); menu.addEventListener('click', e => {{ if (e.target.closest('a')) menu.open = false; }});
}})();
</script>
{BEACON if LIVE else ''}
</body>
</html>
'''

out = ROOT / "index.html" if LIVE else ROOT / "_build" / "v4" / "index.html"
out.parent.mkdir(exist_ok=True)
out.write_text(PAGE)
print("wrote", out, f"({N_APPS} apps, {len(PAGE) // 1024} KB)")

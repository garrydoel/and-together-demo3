#!/usr/bin/env python3
"""T-067: builds About you, the &insights hub, 4 topic pages and 27 articles into build/pages/,
writes build/extra-pages.json (read by build.py) and patches the home page (beat links, press beat).
Real content only: the live About you copy and the T-061 build in /workspace/and-together/insights-build.
Excluded: the 2 Citywire stubs (DO NOT DEPLOY) and the 2 IN-10 magazine reprints (HOLD).
Run from the repo root, then run build/build.py."""
import json, re, html, shutil
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IB = Path("/workspace/and-together/insights-build")
SRCIMG = IB / "site" / "insights-assets" / "img"
PAGES = ROOT / "build" / "pages"
import os, sys
# Overwrite guard (T-066 motion, 13 Dec 2026): since T-067 the pages in build/pages have been edited by hand
# (hero CTA removals 958f670, About you and &insights motion, home redesigns). This generator now only writes a
# page that is missing or unchanged; pass --force (or GEN_FORCE=1) to overwrite hand edits deliberately.
FORCE = "--force" in sys.argv or os.environ.get("GEN_FORCE") == "1"
SKIPPED = []
def save_page(path, text):
    if path.exists() and not FORCE and path.read_text(encoding="utf-8") != text:
        SKIPPED.append(path.name)
        return
    path.write_text(text, encoding="utf-8")
IMG = ROOT / "assets" / "img" / "insights"
IMG.mkdir(parents=True, exist_ok=True)

data = {int(p["id"]): p for p in json.load(open(IB / "data" / "pages.json"))}
EXCLUDE = {3487, 3477, 3311, 3305}
BY_SLUG = {p["slug"]: int(p["id"]) for p in data.values()}
MONTHS = ["January","February","March","April","May","June","July","August","September","October","November","December"]
def e(s): return html.escape(s, quote=False)
def ea(s): return html.escape(s, quote=True)
def dfmt(iso):
    y, m, d = iso[:10].split("-"); return f"{int(d)} {MONTHS[int(m)-1]} {y}"
def plain(s): return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", s)).split())

CATS = [
  ("founders", "Founders’ wealth and financial freedom", "founders-wealth", [3322, 3841, 3327]),
  ("investing", "Investing", "investing", [3718,3715,3712,3708,3705,3757,3752,3773,3731,3325,3308,3457,3506,3236]),
  ("advice", "Advice, planning and fees", "advice-and-fees", [3682,3676,3673,3294,3670,3659]),
  ("about", "About &together: press and podcasts", "about-together", [3726,3523,3273,3679]),
]
DEPLOY = [i for c in CATS for i in c[3]]
assert len(DEPLOY) == 27 and len(set(DEPLOY)) == 27 and not set(DEPLOY) & EXCLUDE
CAT_OF = {i: c for c in CATS for i in c[3]}
ART_SLUGS = {data[i]["slug"] for i in DEPLOY}
def latest(ids): return sorted(ids, key=lambda i: (data[i]["date"][:10], i), reverse=True)
ACTION = {"guide": "Read the guide", "video": "Watch the video", "podcast": "Listen", "article": "Read the article", "press": "Read the article"}

def copyimg(name):
    stem = name.rsplit(".", 1)[0]
    for f in SRCIMG.glob(stem + ".*"):
        shutil.copy(f, IMG / f.name)
def size(name):
    return Image.open(SRCIMG / name).size
def picture(pid, alt="", lazy=True):
    copyimg(f"thumb-{pid}.jpg"); w, h = size(f"thumb-{pid}.jpg")
    return (f'<picture><source srcset="{{{{R}}}}assets/img/insights/thumb-{pid}.webp" type="image/webp">'
            f'<img src="{{{{R}}}}assets/img/insights/thumb-{pid}.jpg" alt="{ea(alt)}" width="{w}" height="{h}"{" loading=\"lazy\"" if lazy else ""}></picture>')

# ---------- link and flag rules ----------
MAP = {"": "", "contact": "contact/", "faqs": "faqs/", "our-fees": "our-fees/", "our-approach": "our-approach/",
       "our-purpose": "our-story/", "about-us": "our-story/", "about-you": "about-you/", "insights": "insights/",
       "about-us/our-team/matthew-abouzeid": "our-team/", "about-us/our-team/mohneet-dhir": "our-team/"}
UNLINKED = []
def link_map(h):
    if h.startswith("https://and-together.co.uk"): h = h[len("https://and-together.co.uk"):] or "/"
    if h.startswith(("http", "mailto:", "tel:", "//")): return None
    if h.startswith("#"): return h
    path = h.split("#")[0].strip("/")
    if path in MAP: return "{{R}}" + MAP[path]
    if path in ART_SLUGS: return "{{R}}" + path + "/"
    return None
def relink(s, where=""):
    def fn(m):
        attrs, inner = m.group(1), m.group(2)
        hm = re.search(r'href="([^"]*)"', attrs)
        new = link_map(html.unescape(hm.group(1))) if hm else None
        if new is None:
            UNLINKED.append((where, hm.group(1) if hm else "", plain(inner)[:60]))
            return inner
        cls = re.search(r'class="([^"]*)"', attrs)
        return f'<a href="{new}"{(" class=" + chr(34) + cls.group(1) + chr(34)) if cls else ""}>{inner}</a>'
    return re.sub(r'<a\b([^>]*)>(.*?)</a>', fn, s, flags=re.S)
TBC = []
def tbc(s, where=""):
    def one(m):
        TBC.append(where)
        return '<span class="tbc">to be confirmed</span>'
    def lab(m):
        TBC.append(where); x = m.group(1)
        if x.lower().startswith("page-level"):
            return '<span class="tbc">' + e(x[0].upper() + x[1:]) + ': to be confirmed</span>'
        return '<span class="tbc">' + e(x) + ': to be confirmed</span>'
    s = re.sub(r'<span class="tbc">\[client to confirm\]</span>', one, s)
    s = re.sub(r'<span class="tbc">\[client to confirm: ([^\]]+)\]</span>', lab, s)
    assert "client to confirm" not in s.lower(), where
    return s
def imgs(s):
    for n in re.findall(r'/insights-assets/img/([\w.-]+)', s): copyimg(n)
    return s.replace("/insights-assets/img/", "{{R}}assets/img/insights/")
def balanced_div(src, start):
    depth = 0
    for m in re.finditer(r'<div\b|</div>', src[start:]):
        depth += 1 if m.group(0) == "<div" else -1
        if depth == 0: return src[start: start + m.end()]
    raise ValueError("unbalanced")

# ---------- home beats (labels read from the home page itself) ----------
BEAT_OF = {"all-eggs-one-basket": 2, "personal-wealth-strategy-essential-when-building-a-business": 2,
           "when-can-i-stop-working-five-decisions-that-could-change-everything": 3, "why-financial-planning-matters-more-than-investments": 3,
           "3726-2": 4, "matts-video": 4, "day-in-the-life-of-a-fund-manager-vanguards-mohneet-dhir": 4,
           "investing-with-together": 5, "the-power-of-diversification": 5, "why-fees-matter-more-than-you-think": 5,
           # beats 1 and 7 from the t067/part1-insights-fit.md table (article template rollout, 13 Dec 2026)
           "the-real-value-of-financial-advice": 1, "choosing-the-right-financial-partner": 7, "the-price-of-advice-the-value-of-partnership": 7}
BEAT_DEFAULT = {"founders": 2, "investing": 5, "advice": 3, "about": 4}

CTA_CLOSE = '''<section class="dark breather"><div class="wrap g"><div class="c-1-9">
<h2 class="h-56">Ready to build your plan?</h2>
<p class="lead" style="color:var(--parch)">In 15 minutes, we'll get to know you and check we're the right fit.<br> No jargon, no sales pitch. If it makes sense for you,<br> we'll book a 90-minute deep dive into your finances.</p>
<div class="ctarow"><a class="btn" href="{{R}}contact/">Book your 15-minute call <i aria-hidden="true">›</i></a></div><div class="ticks"><span>No jargon, no sales pitch</span></div>
</div></div></section>'''

def href(slug): return f'href="{{{{R}}}}{slug}/"'
def card(pid):
    p = data[pid]
    return (f'<article class="acard"><div class="athumb">{picture(pid)}</div><div class="abody">'
            f'<p class="eyebrow">{e(p["kicker"])} · {dfmt(p["date"])}</p><h3 class="t">{e(p["title"])}</h3>'
            f'<a class="ulink" {href(p["slug"])} aria-label="{ea(ACTION[p["kind"]] + ": " + html.unescape(p["title"]))}">{ACTION[p["kind"]]}</a></div></article>')
def row(pid):
    p = data[pid]
    return (f'<article class="arow"><div class="athumb c-1-5">{picture(pid)}</div><div class="abody c-5-13">'
            f'<p class="eyebrow">{e(p["kicker"])} · {dfmt(p["date"])}</p><h2 class="t">{e(p["title"])}</h2>'
            f'<p class="fs16">{e(p["opening"])}</p>'
            f'<a class="ulink" {href(p["slug"])} aria-label="{ea(ACTION[p["kind"]] + ": " + html.unescape(p["title"]))}">{ACTION[p["kind"]]}</a></div></article>')
# Chip labels (Garry 13 Dec 15:03 UK: "that is not needed", circling "About &together:" on the chip): the chip reads "Press and podcasts".
# The topic hub's H1, title, description and URL keep the full category name.
CHIP_LABEL = {"about": "Press and podcasts"}
def chips(current=None):
    out = '<a class="chip" href="{{R}}insights/">All &amp;insights</a>' if current else ""
    for key, name, slug, ids in CATS:
        name = CHIP_LABEL.get(key, name)
        if key == current:
            out += f'<a class="chip on" href="{{{{R}}}}insights/{slug}/" aria-current="page">{e(name)}</a>'
        else:
            out += f'<a class="chip" href="{{{{R}}}}insights/{slug}/">{e(name)}</a>'
    # Videos chip at the end of every topic sub-hub (Garry 13 Dec 18:13 UK "videos vanished from the end of these filters")
    # and of the main &insights hub, so a --force rebuild keeps it there too.
    out += '<a class="chip" href="{{R}}insights/videos/">Videos</a>'
    return f'<nav class="chips" aria-label="Insights topics">{out}</nav>'

EXTRA = []   # slug, outdir, title, section, desc, dark, extra_head, bodycls

# ---------------- HUB ----------------
feat = data[3841]
hub = f'''<section class="hero hero-hub charcoal ampband ih-hero"><span class="amp-mark" aria-hidden="true">&amp;</span><div class="wrap g" style="align-items:center">
<div class="c-1-8"><p class="kicker"><span>Built by founders. For founders and leaders.</span><span>{len(DEPLOY)} articles, guides, videos and podcasts</span></p>
<h1>&amp;insights</h1>
<p class="lead" style="margin-top:24px;max-width:560px">Clear thinking on planning, investing and exit, for founders and leaders.</p>
<div class="ctarow hero-link"><a class="ulink" {href(feat["slug"])}>Read the latest guide</a></div><div class="ticks"><span>No jargon, no sales pitch</span></div></div>
<div class="c-8-13"><a class="photo mphoto featlink" {href(feat["slug"])} aria-label="Latest guide: {ea(html.unescape(feat["title"]))}">{picture(3841, "", lazy=False)}<span class="play"><b aria-hidden="true">›</b>Latest guide · {dfmt(feat["date"])}</span></a></div>
<div class="c-1-13">{chips()}</div>
</div></section>
'''
for n, (key, name, slug, ids) in enumerate(CATS):
    shown = latest(ids)[:3]
    bg = "" if n % 2 == 0 else ' linen'
    hub += f'''
<section class="catband{bg}" id="{slug}"><div class="wrap">
<div class="cathead"><div><p class="eyebrow">Topic</p><h2 class="mb0">{e(name)}</h2></div><a class="ulink" href="{{{{R}}}}insights/{slug}/">See all {len(ids)}</a></div>
<div class="agrid">{"".join(card(i) for i in shown)}</div>
</div></section>
'''
hub += "\n" + CTA_CLOSE + "\n"
save_page(PAGES / "insights.html", hub)
EXTRA.append(("insights", "insights", "&amp;insights – &amp;together (Demo)", "insights",
              "Clear thinking on planning, investing and exit, for founders and leaders.", False, "", "t-hub"))

# ---------------- TOPIC PAGES ----------------
for key, name, slug, ids in CATS:
    topic = f'''<section class="hero hero-topic ampband"><span class="amp-mark" aria-hidden="true">&amp;</span><div class="wrap g" style="align-items:center">
<div class="c-1-13"><nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="{{{{R}}}}">Home</a></li><li><a href="{{{{R}}}}insights/">&amp;insights</a></li><li aria-current="page">{e(name)}</li></ol></nav></div>
<div class="c-1-8"><h1 class="h1-wrap">{e(name)}</h1>
<div class="ctarow"><a class="btn" href="{{{{R}}}}contact/">Book your 15-minute call <i aria-hidden="true">›</i></a></div><div class="ticks"><span>No jargon, no sales pitch</span></div></div>
<div class="c-1-13">{chips(key)}</div>
</div></section>

<section class="linen topic-list"><div class="wrap">
{"".join(row(i) for i in latest(ids))}
</div></section>

{CTA_CLOSE}
'''
    if slug in ("founders-wealth", "investing", "advice-and-fees", "about-together"):
        # UX fix A2 (Garry 13 Dec 12:49 UK): no first-screen "Book your 15-minute call" button; keep "All &insights"
        _o = '<div class="ctarow"><a class="btn" href="{{R}}contact/">Book your 15-minute call <i aria-hidden="true">›</i></a><a class="ulink" href="{{R}}insights/">All &amp;insights</a></div><div class="ticks"><span>No jargon, no sales pitch</span></div>'
        assert topic.count(_o) == 1
        topic = topic.replace(_o, '<div class="ctarow"><a class="ulink" href="{{R}}insights/">All &amp;insights</a></div>')
    save_page(PAGES / f"insights-{slug}.html", topic)
    EXTRA.append((f"insights-{slug}", f"insights/{slug}", f"{name.replace('&together', '&amp;together')} – &amp;insights – &amp;together (Demo)".replace("&amp;amp;", "&amp;"), "insights",
                  f"{name.replace('&together', '&amp;together')}: articles, guides, videos and podcasts from &amp;together.", False, "", "t-topic"))

# ---------------- ARTICLES ----------------
# Article template (T-066, Garry 13 Dec 14:39 UK "Yes to all 27"; preview 52563ad). To regenerate the 27 article pages,
# delete build/pages/art-*.html and run this script (the overwrite guard only writes missing or unchanged pages).
QUESTIONS = {k: v for k, v in json.load(open(ROOT / "build" / "article-questions.json", encoding="utf-8")).items() if not k.startswith("_")}
def qnorm(s): return s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
REPORT = {"in_short_dropped": [], "author_tbc": [], "unlinked": UNLINKED, "tbc": TBC}
BEATS = {}
def build_article(pid):
    P = data[pid]; slug = P["slug"]; key, cname, cslug, _ = CAT_OF[pid]
    src = (IB / "site" / slug / "index.html").read_text(encoding="utf-8")
    head = src[:src.index("</head>")]
    ld = "\n".join(re.findall(r'<script type="application/ld\+json">.*?<\/script>', head, re.S))
    assert ld, slug
    dm = re.search(r'"dateModified":\s*"([^"]+)"', head); dp = re.search(r'"datePublished":\s*"([^"]+)"', head)
    main = src[src.index('<main'): src.index('</main>')]
    subtitle = re.search(r'<p class="subtitle">(.*?)</p>', main)
    org = 'author author--org' in main
    # meta line
    meta = re.search(r'<p class="post-meta">(.*?)</p>', main, re.S).group(1)
    meta = re.sub(r'<span class="sep"[^>]*>·</span>', "", meta)
    if org:
        before = meta
        meta = meta.replace('<span>By <a href="/about-us/">&amp;together</a></span>', '<span>By <span class="grey">Author to be confirmed</span></span>')
        assert meta != before, slug
        REPORT["author_tbc"].append(slug)
    meta = re.sub(r'(<time [^>]*>.*?</time>)', r'<span class="rec-d">Published \1</span>', meta, count=1)
    if dm and dp and dm.group(1)[:10] != dp.group(1)[:10]:
        meta += f'<span class="rec-d">Updated <time datetime="{dm.group(1)[:10]}">{dfmt(dm.group(1))}</time></span>'
    meta = tbc(relink(meta, slug), slug)
    # in short
    ans = re.search(r'<section class="answer"[^>]*><p class="answer__label">In short</p>(.*?)</section>', main, re.S)
    pi = main.index('<div class="prose">')
    prose = balanced_div(main, pi)
    prose = prose[len('<div class="prose">'):-len('</div>')].strip()
    answer = ""
    if ans:
        a_txt = plain(ans.group(1)); p_txt = plain(prose)[:2500]
        probe = a_txt[:90]
        if probe and probe in p_txt:
            REPORT["in_short_dropped"].append(slug)
        else:
            answer = f'<aside class="answer" aria-label="In short"><p class="eyebrow">In short</p>{tbc(relink(ans.group(1), slug), slug)}</aside>\n'
    prose = imgs(tbc(relink(prose, slug), slug))
    prose = prose.replace("===BODY_END_MARKER_REMOVED===", "").rstrip()  # leaked build marker (UX fix A1, Garry 13 Dec 12:49 UK)
    tr = re.search(r'<details class="transcript">.*?</details>', main, re.S)
    transcript = tbc(relink(tr.group(0), slug), slug) if tr else ""
    imp = re.search(r'<section class="important"[^>]*>(.*?)</section>', main, re.S).group(1)
    imp = re.sub(r'^\s*<h2[^>]*>.*?</h2>', '', imp, flags=re.S).strip()
    imp = tbc(relink(imp, slug), slug)
    # authors
    boxes = ""
    for a in re.findall(r'<section class="author[^"]*"[^>]*>.*?</section>', main, re.S):
        g = lambda c: (re.search(rf'<p class="{c}">(.*?)</p>', a, re.S) or [None, ""])[1]
        if "author--org" in a:
            # Article template (Garry 13 Dec 14:39 UK): no visible author box unless the article names a person
            boxes += ('<section class="authorbox" hidden aria-label="About the author"><div><p class="eyebrow">Author</p>'
                      '<p class="serif aname grey">Author to be confirmed</p>'
                      f'<p>{g("author__label")} {g("author__name")}. {g("author__role")}</p></div></section>\n')
        else:
            photo = re.search(r'author-[\w-]+\.jpg', a).group(0); copyimg(photo); stem = photo[:-4]
            link = re.search(r'<a class="author__link"[^>]*>(.*?)</a>', a).group(1)
            prof = re.search(r'<a class="author__link" href="/(about-us/our-team/[\w-]+/)"', a).group(1)
            assert (ROOT / prof / "index.html").exists(), prof
            boxes += (f'<section class="authorbox has-photo" aria-label="About {ea(plain(g("author__name")))}">'
                      f'<picture class="aphoto"><source srcset="{{{{R}}}}assets/img/insights/{stem}.webp" type="image/webp"><img src="{{{{R}}}}assets/img/insights/{photo}" alt="{ea(plain(g("author__name")))}" width="88" height="88" loading="lazy"></picture>'
                      f'<div><p class="eyebrow">{g("author__label")}</p><p class="serif aname">{g("author__name")}</p><p>{g("author__role")}</p>'
                      f'<p class="fs15">{tbc(g("author__cred"), slug)}</p><p class="alink"><a class="ulink" href="{{{{R}}}}{prof}">{link}</a></p></div></section>\n')
    # media
    yt = re.search(r'<span class="video__label">Watch on YouTube · ([^<]+)</span>', main)
    alt = ("Video still: " if yt else "Cover artwork for “") + html.unescape(P["title"]) + ("" if yt else "”")
    cap = f'<figcaption class="grey fs14">{"Podcast" if P["kind"] == "podcast" else "Video"} on YouTube · {e(yt.group(1))}</figcaption>' if yt else ""
    cover = f'<figure class="art-cover">{picture(pid, alt, lazy=False)}{cap}</figure>'
    ytid = re.search(r'(?:embed/|v=|youtu\.be/)([\w-]{11})', main)
    if yt and ytid:
        kind_w = "Podcast" if P["kind"] == "podcast" else "Video"
        cover = (f'<figure class="art-cover rec-player"><div class="ytp ytp-lg" data-yt="{ytid.group(1)}" data-yt-title="{ea(html.unescape(P["title"]))}">'
                 f'<button type="button" class="ytp-btn" aria-label="Play {kind_w.lower()}: {ea(html.unescape(P["title"]))}">{picture(pid, "", lazy=False)}'
                 f'<span class="play" aria-hidden="true"><b>&#9654;</b></span></button></div>'
                 f'<figcaption class="fs14">{kind_w} on YouTube · {e(yt.group(1))} · press play to watch it here</figcaption></figure>')
    # Questions: 2-4 Q&As whose answers are the article's own sentences, word for word (build/article-questions.json)
    questions = ""
    qa = QUESTIONS.get(slug, [])
    if len(qa) >= 2:
        ptxt = plain(prose); nt = qnorm(ptxt); items = ""
        for q, a in qa[:4]:
            i0 = nt.find(qnorm(a)); assert i0 >= 0, (slug, a[:60])
            ans = ptxt[i0:i0 + len(a)]
            assert "confirm" not in ans.lower(), slug
            items += f'<div class="rec-qa"><h3>{e(q)}</h3><p>{e(ans)}</p></div>'
        noun = {"guide": "guide", "video": "video", "podcast": "episode", "press": "article", "article": "article"}[P["kind"]]
        questions = f'<section class="rec-q" aria-labelledby="rec-q-h"><p class="eyebrow">Questions</p><h2 id="rec-q-h">Questions answered in this {noun}</h2>{items}</section>\n'
    else:
        REPORT.setdefault("no_questions", []).append(slug)
    # Related: three real articles, same topic first (newest first), then the newest from other topics
    rel = [i for i in latest(CAT_OF[pid][3]) if i != pid]
    rel += [i for i in latest(DEPLOY) if i != pid and i not in rel]
    related = (f'<section class="linen p80 rec-rel" aria-labelledby="rec-rel-h"><div class="wrap"><p class="eyebrow">Keep reading</p>'
               f'<h2 id="rec-rel-h" class="h-36">Related articles</h2><div class="agrid">{"".join(card(i) for i in rel[:3])}</div>'
               f'<p class="rec-more"><a class="ulink" href="{{{{R}}}}insights/{cslug}/">More on {e(cname)}</a></p></div></section>')
    mins = re.search(r'(\d+) min read', meta)
    kicker = "".join(f'<span>{e(x)}</span>' for x in P["kicker"].split(" · "))
    beat = BEAT_OF.get(slug, BEAT_DEFAULT[key])
    BEATS[slug] = beat
    body = f'''<section class="hero hero-art"><div class="wrap g" style="align-items:center">
<div class="c-1-8">
<nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="{{{{R}}}}">Home</a></li><li><a href="{{{{R}}}}insights/">&amp;insights</a></li><li><a href="{{{{R}}}}insights/{cslug}/">{e(cname)}</a></li><li aria-current="page">{e(P["title"])}</li></ol></nav>
<p class="kicker">{kicker}</p>
<h1 class="h1-wrap h1-art">{e(P["title"])}</h1>
{f'<p class="lead" style="margin-top:20px;max-width:560px">{subtitle.group(1)}</p>' if subtitle else ""}
<p class="meta">{meta}</p>
</div>
<div class="c-8-13">{cover}</div>
</div></section>

<section class="p80 artbody"><div class="wrap g" style="align-items:start">
<div class="c-1-9 post">
{answer}<div class="prose">
{prose}
</div>
<aside class="rec-beat" aria-label="Part of our story"><div><p class="eyebrow">Part of our story</p><p class="serif">@@BEAT{beat}@@</p></div><a class="ulink" href="{{{{R}}}}#beat-{beat}">Back to the story</a></aside>
{questions}{transcript}
{boxes}<section class="important" aria-labelledby="imp-h"><h2 id="imp-h">Important information</h2>
{imp}</section>
</div>

<aside class="c-9-13 rail" aria-label="Next steps"><div class="railin">
<div class="card bordered"><p class="eyebrow">Talk it through with us</p><p class="fs15" style="line-height:24px">Book a 15-minute intro call. A chance to get to know one another.</p>
<p style="margin-top:20px"><a class="btn" href="{{{{R}}}}contact/">Book your 15-minute call <i aria-hidden="true">›</i></a></p></div>
<ul class="explore"><li><a class="ulink" href="{{{{R}}}}insights/{cslug}/">More on {e(cname)}</a></li><li><a class="ulink" href="{{{{R}}}}insights/">All &amp;insights</a></li><li><a class="ulink" href="{{{{R}}}}faqs/">FAQs</a></li></ul>
</div></aside>
</div></section>

{related}

{CTA_CLOSE}
'''
    assert "[client to confirm" not in body and "mailto:" not in body and "tel:" not in body
    for h in re.findall(r'href="([^"]*)"', body):
        assert h.startswith(("{{R}}", "#")), (slug, h)
    # UX fix A1 (why-fees-matter) and QA R4 (all articles): hide every "to be confirmed" placeholder until the client fills it in.
    # Listed in /workspace/and-together/hidden-placeholders.md. Only the placeholder elements are hidden; no text is removed.
    for _o, _n in (('<span>By <span class="grey">Author to be confirmed</span></span>', '<span hidden>By <span class="grey">Author to be confirmed</span></span>'),
                   ('<p class="serif aname grey">Author to be confirmed</p>', '<p class="serif aname grey" hidden>Author to be confirmed</p>'),
                   ('<p class="fs15">Qualifications and credentials:', '<p class="fs15" hidden>Qualifications and credentials:'),
                   ('<span class="tbc">Page-level risk warning', '<span class="tbc" hidden>Page-level risk warning'),
                   ('<span class="tbc">to be confirmed</span></p>', '<span class="tbc" hidden>to be confirmed</span></p>'),
                   ('<span class="tbc">Nomura: to be confirmed</span>', '<span class="tbc" hidden>Nomura: to be confirmed</span>')):
        body = body.replace(_o, _n)
    name = f"art-{pid}"
    save_page(PAGES / f"{name}.html", body)
    title = html.escape(html.unescape(P["title"]), quote=False)
    EXTRA.append((name, slug, f"{title} – &amp;together (Demo)", "insights", ea(html.unescape(P["desc"])), False, ld, "t-article"))

for pid in DEPLOY: build_article(pid)

# ---------------- ABOUT YOU (live copy, live images) ----------------
for f in ["who-were-for-2", "your-challenges-1", "how-we-help-1"]:
    srcf = Path("/workspace/and-together/t067/aboutyou-img") / f"{f}.jpg"
    im = Image.open(srcf).convert("RGB")
    im.save(ROOT / "assets" / "img" / f"about-you-{f}.jpg", quality=78, optimize=True, progressive=True)
    im.save(ROOT / "assets" / "img" / f"about-you-{f}.webp", quality=78)
def ayimg(f, alt="", lazy=True):
    return (f'<picture><source srcset="{{{{R}}}}assets/img/about-you-{f}.webp" type="image/webp">'
            f'<img src="{{{{R}}}}assets/img/about-you-{f}.jpg" alt="{alt}" width="920" height="1552"{' loading="lazy"' if lazy else ''}></picture>')
about = f'''<section class="hero"><div class="wrap g" style="align-items:center">
<div class="c-1-8"><p class="kicker"><span>Built by founders. For founders and leaders.</span></p>
<h1>Who we're for</h1>
<p class="lead" style="margin-top:24px;max-width:580px">We specialise in helping <strong>creative entrepreneurs</strong> turn business success into personal financial freedom. Wherever you are on your journey—<strong>scaling up</strong>, <strong>preparing for an exit</strong>, or <strong>post-sale</strong>—we provide a clear financial plan and a confident partnership.</p>
<div class="ctarow"><a class="btn" href="{{{{R}}}}contact/">Book your 15-minute call <i aria-hidden="true">›</i></a><a class="ulink" href="{{{{R}}}}our-approach/">Our approach</a></div><div class="ticks"><span>No jargon, no sales pitch</span></div></div>
<div class="c-8-13"><div class="photo mphoto">{ayimg("who-were-for-2", lazy=False)}</div></div>
</div></section>

<section class="parch ay-band"><div class="wrap g"><div class="c-2-12">
<p class="quote">You focus on building your business; we’ll focus on building your financial security outside of it.</p>
<p style="margin-top:24px">If you’re ready to build lasting wealth with a partner who understands the founder’s journey, let’s talk.</p></div></div></section>

<section class="linen"><div class="wrap g" style="align-items:center">
<div class="c-1-6"><div class="photo mphoto">{ayimg("your-challenges-1")}</div></div>
<div class="c-7-13"><h2>Your challenges</h2>
<p class="lead">You’ve built something great, but your personal finances haven’t kept up.</p>
<p style="margin-top:20px">Founders often have nearly all their wealth tied to the business, with little savings or diversification outside of it.</p>
<p>This creates a high-stakes situation where your future depends on a single exit, leading to pressure to sell at the wrong time or make rushed decisions afterward. These aren’t just financial risks—they’re major obstacles to your freedom.</p></div>
</div></section>

<section><div class="wrap g" style="align-items:center">
<div class="c-1-7"><h2>How we help</h2>
<p>We help founders build personal financial security alongside their business, creating freedom and options for the future. This means the power to walk away, hold out for the right buyer, choose not to sell, or simply step back—all on your terms.</p>
<p class="quote ay-quote">The best exit strategy isn’t about timing the market; it’s about taking control of your future.</p>
<p style="margin-top:32px"><a class="ulink" href="{{{{R}}}}our-approach/">Our approach</a></p></div>
<div class="c-8-13"><div class="photo mphoto">{ayimg("how-we-help-1")}</div></div>
</div></section>

<section class="dark breather"><div class="wrap g"><div class="c-1-9">
<h2 class="h-56">Ready to build your plan?</h2>
<div class="ctarow"><a class="btn" href="{{{{R}}}}contact/">Book your 15-minute call <i aria-hidden="true">›</i></a></div><div class="ticks"><span>No jargon, no sales pitch</span></div>
</div></div></section>
'''
save_page(PAGES / "about-you.html", about)   # hand-redesigned (motion, Garry 13 Dec 12:17 UK): kept by the guard

# ---------------- HOME patch ----------------
hp = PAGES / "home.html"
h = hp.read_text(encoding="utf-8")
if 'id="beat-2"' not in h:
    def rep(old, new):
        global h
        assert h.count(old) >= 1, old[:70]
        h = h.replace(old, new, 1)
    def bl(slugs, cls=""):
        items = "".join(f'<li><span class="bl-type">{e(data[BY_SLUG[s]]["kicker"].split(" · ")[0])}</span><a class="arrow" {href(s)}>{e(data[BY_SLUG[s]]["title"])}</a></li>' for s in slugs)
        return f'<div class="beatlinks{cls}"><p class="eyebrow">From &amp;insights</p><ul>{items}</ul></div>'
    h = h.replace('<a class="arrow" href="#" aria-disabled="true">Who we\'re for</a>', '<a class="arrow" href="{{R}}about-you/">Who we\'re for</a>')
    rep('<section class="home-hero" aria-labelledby="hero-h">', '<section class="home-hero" id="beat-1" aria-labelledby="hero-h">')
    rep('<section class="linen"><div class="wrap g">', '<section class="linen" id="beat-2"><div class="wrap g">')
    rep('''<p class="b2-close" style="margin-top:24px;font-weight:600;font-size:20px">It doesn't have to rest on one exit.</p></div>''',
        '''<p class="b2-close" style="margin-top:24px;font-weight:600;font-size:20px">It doesn't have to rest on one exit.</p>''' + bl(["all-eggs-one-basket", "personal-wealth-strategy-essential-when-building-a-business"]) + '</div>')
    rep('<section class="dark breather"><div class="wrap g"><div class="c-1-11">', '<section class="dark breather" id="beat-3"><div class="wrap g"><div class="c-1-11">')
    rep('''<div class="ticks"><span>No jargon, no sales pitch</span></div></div></div></section>

<section><div class="wrap g" style="align-items:start">''',
        '''<div class="ticks"><span>No jargon, no sales pitch</span></div>''' + bl(["when-can-i-stop-working-five-decisions-that-could-change-everything", "why-financial-planning-matters-more-than-investments"], " on-dark") + '''</div></div></section>

<section id="beat-4"><div class="wrap g" style="align-items:start">''')
    rep('''<p style="margin-top:16px"><a class="arrow" href="#" aria-disabled="true">Meet Mohneet</a></p></div>
</div></div>''', '''<p style="margin-top:16px"><a class="arrow" href="#" aria-disabled="true">Meet Mohneet</a></p></div>
</div>''' + bl(["3726-2", "matts-video", "day-in-the-life-of-a-fund-manager-vanguards-mohneet-dhir"]) + '</div>')
    rep('<section class="parch"><div class="wrap">', '<section class="parch" id="beat-5"><div class="wrap">')
    rep('''<div class="ticks"><span>No jargon, no sales pitch</span></div>
</div></section>

<section class="linen"><div class="wrap">''', '''<div class="ticks"><span>No jargon, no sales pitch</span></div>''' + bl(["investing-with-together", "the-power-of-diversification", "why-fees-matter-more-than-you-think"]) + '''
</div></section>

<section class="linen" id="beat-6"><div class="wrap">''')
    rep('<div class="g"><div class="c-1-8"><h2>In the press and on air.</h2></div></div>',
        '<div class="cathead press-head"><h2 class="mb0">In the press and on air.</h2><a class="arrow" href="{{R}}insights/">All &amp;insights</a></div>')
    i0 = h.index('<div class="g presses"'); i1 = h.index('</div></div></section>', i0)
    P = data[3841]
    presses = f'''<div class="g presses" style="margin-top:32px">
<article class="press c-1-5"><p class="eyebrow">FTAdviser</p><h3 class="t">{e(data[3327]["title"])}</h3><a class="arrow" {href(data[3327]["slug"])}>Read the article</a></article>
<article class="press c-5-9"><p class="eyebrow">Podcast</p><h3 class="t">{e(data[3726]["title"])}</h3><a class="arrow" {href(data[3726]["slug"])}>Listen</a></article>
<article class="press c-9-13"><p class="eyebrow">Latest guide</p><h3 class="t">{e(P["title"])}</h3><a class="arrow" {href(P["slug"])}>Read the guide</a></article>
</div>
'''
    h = h[:i0] + presses + h[i1 + len('</div>'):]
    rep('<section class="dark breather"><div class="wrap g"><div class="c-1-9">\n<h2 class="h-56">Ready', '<section class="dark breather" id="beat-7"><div class="wrap g"><div class="c-1-9">\n<h2 class="h-56">Ready')
    save_page(hp, h)

# beat labels for the article rail: the home page's own headings
labels = {}
for n, inner in re.findall(r'id="beat-(\d)".*?<h[12][^>]*>(.*?)</h[12]>', h, re.S):
    labels[int(n)] = e(plain(inner))
for name in [x[0] for x in EXTRA if x[0].startswith("art-")]:
    f = PAGES / f"{name}.html"; t = f.read_text(encoding="utf-8")
    t2 = re.sub(r'@@BEAT(\d)@@', lambda m: labels[int(m.group(1))], t)
    if t2 != t: f.write_text(t2, encoding="utf-8")   # only fills in this script's own @@BEAT@@ tokens, so the guard doesn't apply

save_page(ROOT / "build" / "extra-pages.json", json.dumps(EXTRA, indent=1, ensure_ascii=False))
if SKIPPED: print("kept hand-edited (not overwritten):", len(SKIPPED), ", ".join(sorted(SKIPPED)[:8]), "..." if len(SKIPPED) > 8 else "")
REPORT["beats"] = BEATS; REPORT["beat_labels"] = labels
REPORT["tbc_count"] = len(TBC); REPORT["tbc_pages"] = sorted(set(TBC))
json.dump(REPORT, open("/workspace/and-together/t067/gen-report.json", "w"), indent=1, ensure_ascii=False)
print("pages:", len(EXTRA), "tbc:", len(TBC), "in-short dropped:", REPORT["in_short_dropped"], "unlinked:", len(UNLINKED))

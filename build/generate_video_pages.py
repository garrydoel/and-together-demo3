#!/usr/bin/env python3
"""T-174: renders the 8 "Latest from YouTube" video pages at /insights/videos/<slug>/.

Data: build/latest-videos-pages.json (real yt-dlp metadata: title, upload date, duration, chapters,
YouTube description and DISCLAIMER; page copy drawn only from those; related article cards).
Layout: the approved mock-up demo3-video-page-57-1m (article template: hero-art, answer, prose, rec-beat,
rec-q, transcript, authorbox, important, sticky rail, rec-rel, closing dark band).

Called from build/build.py (every page goes through build.page() with body_html, so header, footer,
closing band and cache-busting are identical to every other page). Can also be run on its own:
    python3 build/generate_video_pages.py
Body tokens: {{R}} = path prefix to the site root (build.py sets "../../../" for these pages).
"""
from __future__ import annotations

import html
import json
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "build" / "latest-videos-pages.json"
SITE_URL = "https://and-together.co.uk/"
# The approved mock-up uses the article look (olive Important box, linen body, Caslon prose). site.css scopes that
# look to .t-article:not(.t-video), so adding "t-video" here would drop it; site.css is out of scope for T-174.
BODYCLS = "t-article"
TRANSCRIPT_NOTE = ("[Transcript placeholder — to be pulled from YouTube before build "
                   "(YouTube returned HTTP 429 on automatic captions during intake).]")
ANSWER_PH = "[Exact answer to be added from the YouTube transcript before build.]"


# T-187b: Option 4 slim Linen jump bar (same markup as the /insights/ hub), linking to the hub sections;
# "Latest videos" is marked current on video pages. Styles come from insights-hub.css (linked just before the jumpbar).
HUB_CSS = '<link rel="stylesheet" href="{{R}}assets/css/insights-hub.css?v=bd0d237d">'
JUMPBAR = """<div class="ih-jumpbar" role="region" aria-label="Jump to section">
  <div class="ih-wrap ih-jumpbar__inner">
    <ul class="ih-jumpbar__links">
      <li><a class="ih-jump-link" href="{{R}}insights/#latest-videos" aria-current="page">Latest videos</a></li>
      <li><a class="ih-jump-link" href="{{R}}insights/#founders-wealth">Founders’ wealth (3)</a></li>
      <li><a class="ih-jump-link" href="{{R}}insights/#investing">Investing (14)</a></li>
      <li><a class="ih-jump-link" href="{{R}}insights/#advice-and-fees">Advice, planning and fees (6)</a></li>
      <li><a class="ih-jump-link" href="{{R}}insights/#about-together">Press and podcasts (4)</a></li>
    </ul>
    <a class="ih-yt-sub " href="https://www.youtube.com/channel/UCAUTKZsg0JtKXKmi6v2hUxQ" target="_blank" rel="noopener noreferrer" aria-label="Subscribe on YouTube (opens in a new tab)"><svg viewBox="0 0 24 17" aria-hidden="true" focusable="false"><rect width="24" height="17" rx="4.5" fill="#fff"/><path class="ih-yt-tri" d="M9.6 12.1V4.9L16 8.5z"/></svg><span>Subscribe on YouTube</span> <i aria-hidden="true">›</i></a>
  </div>
</div>
"""


def esc(s: str) -> str:
    """Text node: escape & < > only (apostrophes stay as typed, as in the mock-up)."""
    return html.escape(s, quote=False)


def attr(s: str) -> str:
    """Double-quoted attribute value."""
    return html.escape(s, quote=False).replace('"', "&quot;")


def long_date(ymd: str) -> str:
    d = date(int(ymd[:4]), int(ymd[4:6]), int(ymd[6:]))
    return f"{d.day} {d.strftime('%B')} {d.year}"


def iso_date(ymd: str) -> str:
    return f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:]}"


def dur_words(s: int) -> str:
    m, sec = divmod(int(s), 60)
    return f"{m} min {sec} sec" if m else f"{sec} sec"


def dur_iso(s: int) -> str:
    h, rest = divmod(int(s), 3600)
    m, sec = divmod(rest, 60)
    return "PT" + (f"{h}H" if h else "") + (f"{m}M" if m else "") + f"{sec}S"


def stamp(s: int) -> str:
    h, rest = divmod(int(s), 3600)
    m, sec = divmod(rest, 60)
    return f"{h}:{m:02d}:{sec:02d}" if h else f"{m}:{sec:02d}"


def page_url(v: dict) -> str:
    return f"{SITE_URL}insights/videos/{v['slug']}/"


def json_ld(v: dict, sp: dict) -> str:
    url = page_url(v)
    person_url = f"{SITE_URL}about-us/our-team/{sp['profile_slug']}/"
    published = iso_date(v["upload_date"]) + "T00:00:00+00:00"
    graph = [
        {"@type": "Organization", "@id": f"{SITE_URL}#organization", "name": "&together", "url": SITE_URL,
         "logo": {"@type": "ImageObject", "url": f"{SITE_URL}insights-assets/img/logo-olive.svg"}},
        {"@type": "VideoObject", "@id": f"{url}#video", "name": v["title"], "description": v["meta_description"],
         "thumbnailUrl": [v["thumbnail"], f"https://i.ytimg.com/vi/{v['id']}/hqdefault.jpg"],
         "uploadDate": published,
         "embedUrl": f"https://www.youtube-nocookie.com/embed/{v['id']}",
         "contentUrl": f"https://www.youtube.com/watch?v={v['id']}",
         "url": url, "publisher": {"@id": f"{SITE_URL}#organization"}, "inLanguage": "en-GB",
         "duration": dur_iso(v["duration"]),
         "author": {"@type": "Person", "@id": f"{person_url}#person", "name": sp["name"], "url": person_url},
         "actor": [{"@type": "Person", "name": sp["name"], "url": person_url}]},
        {"@type": "WebSite", "@id": f"{SITE_URL}#website", "url": SITE_URL, "name": "&together",
         "publisher": {"@id": f"{SITE_URL}#organization"}},
        {"@type": "WebPage", "@id": url, "url": url, "name": v["title"], "description": v["meta_description"],
         "datePublished": published, "inLanguage": "en-GB", "isPartOf": {"@id": f"{SITE_URL}#website"},
         "mainEntity": {"@id": f"{url}#video"}, "breadcrumb": {"@id": f"{url}#breadcrumb"}},
        {"@type": "BreadcrumbList", "@id": f"{url}#breadcrumb", "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": SITE_URL},
            {"@type": "ListItem", "position": 2, "name": "&insights", "item": f"{SITE_URL}insights/"},
            {"@type": "ListItem", "position": 3, "name": "Videos", "item": f"{SITE_URL}insights/videos/"},
            {"@type": "ListItem", "position": 4, "name": v["title"], "item": url}]},
    ]
    body = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
    return '<script type="application/ld+json">\n' + body.replace("</", "<\\/") + "\n</script>"


def chapters_html(v: dict) -> str:
    out = ["<h2>What this video covers</h2>"]
    if not v["chapters"]:
        out.append('<p class="vp-chapnote">No chapters have been published for this video on YouTube yet.</p>')
        return "\n".join(out)
    out.append('<ol class="vp-chaps">')
    for ch in v["chapters"]:
        s = int(ch["start"])
        out.append(f'<li><a class="ch-t" href="https://www.youtube.com/watch?v={v["id"]}&amp;t={s}s" target="_blank" rel="noopener">'
                   f'{stamp(s)}</a><span class="ch-n">{esc(ch["title"])}</span></li>')
    out.append("</ol>")
    out.append('<p class="vp-chapnote">Chapters as published on YouTube. Select a timestamp to open that point of the video on YouTube.</p>')
    return "\n".join(out)


def related_html(r: dict) -> str:
    # r["title"] and r["eyebrow"] are stored as HTML (e.g. "&amp;together"), exactly as on the article cards.
    return (f'<article class="acard"><div class="athumb"><picture><source srcset="{{{{R}}}}{r["thumb"]}.webp" type="image/webp">'
            f'<img src="{{{{R}}}}{r["thumb"]}.jpg" alt="" width="{r["width"]}" height="{r["height"]}" loading="lazy"></picture></div>'
            f'<div class="abody"><p class="eyebrow">{r["eyebrow"]}</p><h3 class="t">{r["title"]}</h3>'
            f'<a class="ulink" href="{{{{R}}}}{r["slug"]}/" aria-label="{r["cta"]}: {r["title"]}">{r["cta"]}</a></div></article>')


def body(v: dict, sp: dict) -> str:
    vid, t = v["id"], v["title"]
    profile = f'{{{{R}}}}about-us/our-team/{sp["profile_slug"]}/'
    dw = dur_words(v["duration"])
    summary = "\n".join(f"<p>{esc(p)}</p>" for p in v["summary"])
    qa = "".join(f'<div class="rec-qa"><h3>{esc(q)}</h3><p class="vp-ph">{ANSWER_PH}</p></div>' for q in v["questions"])
    important = "\n".join("<p>" + "<br>".join(esc(line) for line in para.split("\n")) + "</p>" for para in v["disclaimer"])
    return f'''<section class="hero hero-art"><div class="wrap g" style="align-items:center">
<div class="c-1-8">
<nav class="crumbs" aria-label="Breadcrumb"><ol><li><a href="{{{{R}}}}">Home</a></li><li><a href="{{{{R}}}}insights/">&amp;insights</a></li><li><a href="{{{{R}}}}insights/videos/">Videos</a></li><li aria-current="page">{esc(t)}</li></ol></nav>
<p class="kicker"><span>Video</span></p>
<h1 class="h1-wrap h1-art">{esc(t)}</h1>

<p class="meta"><span>Presented by <a href="{profile}">{esc(sp["name"])}</a></span><span class="rec-d">Published <time datetime="{iso_date(v["upload_date"])}">{long_date(v["upload_date"])}</time></span><span>{dw}</span></p>
</div>
<div class="c-8-13"><figure class="art-cover rec-player"><div class="ytp ytp-lg" data-yt="{vid}" data-yt-title="{attr(t)}"><button type="button" class="ytp-btn" aria-label="Play video: {attr(t)}"><img src="{{{{R}}}}assets/img/yt-16x9/{vid}.jpg" alt="" width="1280" height="720"><span class="play" aria-hidden="true"><b>&#9654;</b></span></button></div><figcaption class="fs14">Video on YouTube · {dw} · press play to watch it here</figcaption></figure></div>
</div></section>

''' + HUB_CSS + "\n" + JUMPBAR + f'''
<section class="p80 artbody"><div class="wrap g" style="align-items:start">
<div class="c-1-9 post">
<aside class="answer" aria-label="In short"><p class="eyebrow">In short</p><p>{esc(v["in_short"])}</p></aside>
<div class="prose">
<h2>Summary</h2>
{summary}
<p class="vp-note">{esc(v["summary_note"])}</p>
{chapters_html(v)}
</div>
<aside class="rec-beat" aria-label="Part of our story"><div><p class="eyebrow">Part of our story</p><p class="serif">Your plan, in three parts.</p></div><a class="ulink" href="{{{{R}}}}#beat-5">Back to the story</a></aside>
<section class="rec-q" aria-labelledby="rec-q-h"><p class="eyebrow">Questions</p><h2 id="rec-q-h">Questions answered in this video</h2>{qa}</section>
<details class="transcript"><summary>Transcript</summary><p class="transcript__note">{TRANSCRIPT_NOTE}</p></details>
<section class="authorbox has-photo" aria-label="{attr(sp["aria"])}"><picture class="aphoto"><source srcset="{{{{R}}}}{sp["photo"]}.webp" type="image/webp"><img src="{{{{R}}}}{sp["photo"]}.jpg" alt="{attr(sp["name"])}" width="88" height="88" loading="lazy"></picture><div><p class="eyebrow">Author</p><p class="serif aname">{esc(sp["name"])}</p><p>{esc(sp["role"])}</p><p class="alink"><a class="ulink" href="{profile}">{esc(sp["link_label"])}</a></p></div></section>
<section class="important" aria-labelledby="imp-h"><h2 id="imp-h">Important information</h2>
{important}
<p>The site-wide risk warning appears in the footer below.</p></section>
</div>

<aside class="c-9-13 rail" aria-label="Next steps"><div class="railin">
<div class="card bordered"><p class="eyebrow">Talk it through with us</p><p class="fs15" style="line-height:24px">Book a 15-minute intro call. A chance to get to know one another.</p>
<p style="margin-top:20px"><a class="btn" href="{{{{R}}}}contact/">Book your 15-minute call <i aria-hidden="true">›</i></a></p></div>
<ul class="explore"><li><a class="ulink" href="{{{{R}}}}insights/videos/">More videos</a></li><li><a class="ulink" href="{{{{R}}}}calculator/">Retirement calculator</a></li><li><a class="ulink" href="{{{{R}}}}insights/">All &amp;insights</a></li><li><a class="ulink" href="{{{{R}}}}faqs/">FAQs</a></li></ul>
</div></aside>
</div></section>

<section class="linen p80 rec-rel" aria-labelledby="rec-rel-h"><div class="wrap"><p class="eyebrow">Keep reading</p><h2 id="rec-rel-h" class="h-36">Related articles</h2><div class="agrid">{"".join(related_html(r) for r in v["related"])}</div><p class="rec-more"><a class="ulink" href="{{{{R}}}}insights/videos/">More videos</a></p></div></section>

<section class="dark breather"><div class="wrap g"><div class="c-1-9">
<h2 class="h-56">Ready to build your plan?</h2>
<p class="lead" style="color:var(--parch)">In 15 minutes, we'll get to know you and check we're the right fit.<br> No jargon, no sales pitch. If it makes sense for you,<br> we'll book a 90-minute deep dive into your finances.</p>
<div class="ctarow"><a class="btn" href="{{{{R}}}}contact/">Book your 15-minute call <i aria-hidden="true">›</i></a></div><div class="ticks"><span>No jargon, no sales pitch</span></div>
</div></div></section>
'''


def build_all(page_fn=None) -> list[str]:
    """Render every video page through build.page(); returns the output dirs."""
    if page_fn is None:
        import build  # build/ is on sys.path when this file is run directly
        page_fn = build.page
    data = json.loads(DATA.read_text(encoding="utf-8"))
    outs = []
    for v in data["videos"]:
        sp = data["speakers"][v["speaker"]]
        outdir = f"insights/videos/{v['slug']}"
        extra_head = '<link rel="stylesheet" href="../../../assets/css/video-page.css">\n' + json_ld(v, sp)
        page_fn(f"video-{v['slug']}", outdir, f"{esc(v['title'])} – &amp;together (Demo)", "insights",
                attr(v["meta_description"]), False, extra_head, BODYCLS, body_html=body(v, sp))
        outs.append(outdir)
    return outs


if __name__ == "__main__":
    build_all()

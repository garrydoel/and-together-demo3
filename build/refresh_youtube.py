#!/usr/bin/env python3
"""T-153: refresh the "Watch <founder> on YouTube" strips on the founder pages
(and, since T-161, the combined "Watch Matt & Mohneet on YouTube" strip on the homepage: entry "home").

Run from the repo root:  python3 build/refresh_youtube.py   (add --no-fetch to re-render from the stored JSON only)

For each entry (founder or page) in build/youtube-feeds.json it:
  1. fetches the channel or playlist RSS feed server-side (no API key) and takes the latest 8 entries,
  2. makes sure each video has a local poster in assets/yt-thumbs/<id>-poster.jpg
     (Shorts: centre 9:16 crop of maxresdefault.jpg, falling back to hqdefault.jpg; other videos: 16:9),
  3. reads the duration from the watch page (lengthSeconds); if that fails it keeps the stored duration,
     otherwise the badge is left out (never guessed),
  4. writes assets/data/youtube-<founder>.json,
  5. regenerates the <section class="yt-strip" ...> block in that entry's build/pages/*.html.
Then it runs build/build.py.

T-162: an entry with "type": "videos_tab" works differently. Since the T-162 final spec (Garry 18 Dec
17:45 UK) all three entries use it: the homepage ("home", every long-form video) and the founder pages
("matt", "mohneet", each limited to its own fixed "videos" list of IDs, kept in that order). It reads the
channel's Videos tab page (cfg["url"], e.g. https://www.youtube.com/@andtogetheruk/videos), parses the
lockupViewModel entries in ytInitialData (contentId, title, duration badge), keeps only long-form
videos (no Shorts, no live/upcoming) in the tab's order, makes self-hosted 1280x720 posters in
assets/img/yt-16x9/<id>.jpg (maxresdefault; else sddefault/hqdefault cropped to the picture rows so
there are no letterbox bars), takes the publish date from each new video's watch page (publishDate),
and renders the 16:9 card markup with the entry's "classes" (4-up compact: "yt16 yt16-compact") and
data-yt-per-page="<per_page>". An entry with a "videos" list keeps only those IDs, in the list's order;
a listed video that is missing from the tab keeps its stored data. The RSS Shorts path above is still
used for any entry whose type is "channel" or "playlist" (none at the moment).

Safe fallback: if a founder's feed or the Videos tab fails (network error, non-200, unparseable, 0 entries) the
existing JSON, thumbnails and page markup for that founder are kept, a warning is printed and the
script still exits 0.

Standard library + Pillow only.
"""
from __future__ import annotations

import html
import io
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "build" / "youtube-feeds.json"
THUMBS = ROOT / "assets" / "yt-thumbs"
MAX_VIDEOS = 8
TIMEOUT = 20
UA = "Mozilla/5.0 (compatible; site-youtube-refresh/1.0)"
LONDON = ZoneInfo("Europe/London")
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
# Matches the strip whatever extra classes it carries (Matt's is "yt-strip yt-linen", T-156); group 1 = class list.
STRIP_RE = re.compile(r'<section class="(yt-strip(?: [^"]*)?)"[^>]*>.*?</section>', re.S)


def warn(msg: str) -> None:
    print(f"WARNING: {msg}", file=sys.stderr)
    # Shows up as an annotation in GitHub Actions; harmless elsewhere.
    print(f"::warning::{msg}")


# ---------------------------------------------------------------- network
class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D401
        return None


def _req(url: str) -> urllib.request.Request:
    return urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "en-GB,en;q=0.8",
                                                # "Reject all" consent cookie, so EU/UK runners are not
                                                # bounced to consent.youtube.com.
                                                "Cookie": "SOCS=CAI"})


def get(url: str) -> bytes | None:
    try:
        with urllib.request.urlopen(_req(url), timeout=TIMEOUT) as r:
            if r.status != 200:
                return None
            return r.read()
    except (urllib.error.URLError, TimeoutError, OSError):
        return None


def feed_url(cfg: dict) -> str:
    key = "playlist_id" if cfg.get("type") == "playlist" else "channel_id"
    return f"https://www.youtube.com/feeds/videos.xml?{key}={cfg['feed_id']}"


def fetch_feed(cfg: dict) -> list[dict] | None:
    """Latest entries as [{id, title, published}], or None on any failure."""
    url = feed_url(cfg)
    raw = get(url)
    if raw is None:
        warn(f"{cfg['founder']}: feed request failed or was not 200 ({url})")
        return None
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as e:
        warn(f"{cfg['founder']}: feed could not be parsed ({e})")
        return None
    out = []
    for entry in root.findall("a:entry", NS):
        vid = entry.findtext("yt:videoId", default="", namespaces=NS).strip()
        title = entry.findtext("a:title", default="", namespaces=NS).strip()
        published = entry.findtext("a:published", default="", namespaces=NS).strip()
        if vid and title and published:
            out.append({"id": vid, "title": title, "published": published})
    if not out:
        warn(f"{cfg['founder']}: feed has 0 entries")
        return None
    return out


_short_cache: dict[str, bool | None] = {}
_len_cache: dict[str, int | None] = {}


def is_short(vid: str) -> bool | None:
    """True if /shorts/<id> serves the Short (200), False if it redirects to /watch, None if unknown."""
    if vid in _short_cache:
        return _short_cache[vid]
    res = None
    opener = urllib.request.build_opener(_NoRedirect)
    try:
        with opener.open(_req(f"https://www.youtube.com/shorts/{vid}"), timeout=TIMEOUT) as r:
            res = True if r.status == 200 else None
    except urllib.error.HTTPError as e:
        if 300 <= e.code < 400 and "/watch" in (e.headers.get("Location") or ""):
            res = False
    except (urllib.error.URLError, TimeoutError, OSError):
        pass
    _short_cache[vid] = res
    return res


def length_seconds(vid: str) -> int | None:
    if vid in _len_cache:
        return _len_cache[vid]
    res = None
    raw = get(f"https://www.youtube.com/watch?v={vid}")
    if raw:
        m = re.search(rb'"lengthSeconds"\s*:\s*"(\d+)"', raw)
        if m and int(m.group(1)) > 0:
            res = int(m.group(1))
    _len_cache[vid] = res
    return res


def make_poster(vid: str, short: bool) -> tuple[str, list[int]] | None:
    """Download and crop the poster if it is not there yet. Returns (source note, [w, h]) or None."""
    from PIL import Image

    dest = THUMBS / f"{vid}-poster.jpg"
    if dest.exists():
        with Image.open(dest) as im:
            return None, [im.width, im.height]
    for name in ("maxresdefault", "hqdefault"):
        raw = get(f"https://i.ytimg.com/vi/{vid}/{name}.jpg")
        if not raw:
            continue
        try:
            im = Image.open(io.BytesIO(raw)).convert("RGB")
        except Exception:
            continue
        w, h = im.size
        if name == "hqdefault" and not short:
            # hqdefault is 4:3 with letterbox bars: keep the centre 16:9 band.
            ch = int(w * 9 / 16)
            top = (h - ch) // 2
            im = im.crop((0, top, w, top + ch))
            note = "hqdefault (centre 16:9 crop; maxresdefault not available)"
        elif short:
            cw = int(h * 9 / 16) // 2 * 2
            left = (w - cw) // 2
            im = im.crop((left, 0, left + cw, h))
            note = f"{name} (centre 9:16 crop" + ("; maxresdefault not available)" if name == "hqdefault" else ")")
        else:
            note = f"{name} (16:9)"
        THUMBS.mkdir(parents=True, exist_ok=True)
        im.save(dest, "JPEG", quality=85, optimize=True, progressive=True)
        return note, [im.width, im.height]
    return None


# ---------------------------------------------------------------- formatting
def fmt_duration(sec: int) -> str:
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def date_label(published: str) -> str:
    d = datetime.fromisoformat(published.replace("Z", "+00:00")).astimezone(LONDON)
    return f"{d.day} {d.strftime('%b')} {d.year}"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


EYEBROW_SVG = ('<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path fill="#B8322E" d="M23 7.2a3 3 0 0 0-2.1-2.1C19 4.6 12 4.6 12 4.6s-7 0-8.9.5A3 3 0 0 0 1 7.2 31 31 0 0 0 .5 12 31 31 0 0 0 1 16.8a3 3 0 0 0 2.1 2.1c1.9.5 8.9.5 8.9.5s7 0 8.9-.5a3 3 0 0 0 2.1-2.1 31 31 0 0 0 .5-4.8 31 31 0 0 0-.5-4.8z"/><path fill="#fff" d="M9.8 15.1V8.9l5.7 3.1z"/></svg>')
NAV = ('<div class="yt-nav"><button type="button" class="yt-btn yt-prev" aria-label="Previous videos" disabled><svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M10 3 5 8l5 5"/></svg></button>'
       '<button type="button" class="yt-btn yt-next" aria-label="Next videos"><svg viewBox="0 0 16 16" width="16" height="16" aria-hidden="true" focusable="false" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3l5 5-5 5"/></svg></button></div>')
PLAY = '<span class="yt-play" aria-hidden="true"><svg viewBox="0 0 10 12"><path d="M0 0l10 6-10 6z"/></svg></span>'


def render_card(v: dict) -> str:
    t = esc(v["title"])
    short_attr = ' data-yt-short="1"' if v.get("short") else ""
    w, h = v["posterSize"]
    dur = f'<span class="yt-dur">{esc(v["duration"])}</span>' if v.get("duration") else ""
    kind = "Short" if v.get("short") else "Video"
    return (f'<button type="button" class="yt-card" data-yt="{esc(v["id"])}"{short_attr} data-yt-title="{t}" aria-label="Play video: {t}">\n'
            f'<span class="yt-thumb"><img src="{{{{R}}}}assets/yt-thumbs/{esc(v["id"])}-poster.jpg" alt="" width="{w}" height="{h}" loading="eager" decoding="async">{PLAY}{dur}</span>\n'
            f'<span class="yt-txt"><span class="yt-kind">{kind}</span><span class="yt-t">{t}</span><span class="yt-date">{esc(v["dateLabel"])}</span></span>\n'
            f'</button>\n')


def render_strip(cfg: dict, videos: list[dict], cls: str = "yt-strip") -> str:
    n = len(videos)
    dots = "".join('<i class="on"></i>' if i == 0 else "<i></i>" for i in range(n))
    return (f'<section class="{cls}" aria-labelledby="yt-strip-h" data-yt-strip data-founder="{esc(cfg["founder"])}" data-yt-feed="{esc(cfg["feed_id"])}">\n'
            f'<div class="wrap">\n'
            f'<div class="yt-head">\n'
            f'<div class="yt-head-l"><p class="yt-eyebrow">{EYEBROW_SVG}Latest on YouTube</p><h2 class="yt-title" id="yt-strip-h">{esc(cfg["heading"])}</h2></div>\n'
            f'<div class="yt-tools">\n'
            f'<span class="yt-count" aria-live="polite">1–{min(4, n)} of {n}</span>\n'
            f'{NAV}\n'
            f'<a class="yt-chan" href="{esc(cfg["channel_url"])}" target="_blank" rel="noopener">View channel on YouTube <span aria-hidden="true">↗</span></a>\n'
            f'</div>\n'
            f'</div>\n'
            f'<div class="yt-rail"><div class="yt-track">\n'
            + "".join(render_card(v) for v in videos)
            + f'</div></div>\n'
            f'<p class="yt-swipe"><span class="yt-dots" aria-hidden="true">{dots}</span>Swipe for all {n} videos <span aria-hidden="true">→</span></p>\n'
            f'</div>\n'
            f'</section>')


# ---------------------------------------------------------------- T-162: homepage 16:9 long-form strip
# "type": "videos_tab" entries (homepage, Matt, Mohneet) read the channel's Videos tab (long-form uploads
# only, in the tab's order, optionally filtered to the entry's fixed "videos" list) instead of the RSS feed,
# and render the 16:9 card (variants A/B/C of the T-162 mock-up, 4-up compact via the entry's classes). Posters are self-hosted 1280x720 JPEGs in assets/img/yt-16x9/<id>.jpg.
THUMBS_16X9 = ROOT / "assets" / "img" / "yt-16x9"
VIDEOS_TAB_MAX = 30   # the Videos tab's first page (ytInitialData) holds up to 30 uploads
BADGE_RE = re.compile(r"^\d{1,2}(?::\d{2}){1,2}$")
AVATAR_16X9 = '<span class="yt-avatar" aria-hidden="true"><svg viewBox="0 2.5 19 15.6" focusable="false"><path d="M11.6477 13.0397C12.1709 13.7366 12.6288 14.3722 13.5677 15.2746C14.3309 16.0128 15.0077 16.32 16.1415 16.32C17.2752 16.32 18.2352 15.5616 18.672 14.8848L18.8688 14.9674C18.4762 16.0742 16.8183 17.9405 14.1571 17.9405C11.7139 17.9405 10.536 16.608 9.53282 15.1517C8.52962 16.4227 6.69698 17.8378 4.29794 17.8378C1.59266 17.8378 0.000976562 16.1357 0.000976562 14.1475C0.000976562 11.7898 2.24738 10.3344 4.25474 9.39072C2.96738 8.16096 2.00834 7.5456 2.00834 5.7408C2.00834 3.936 3.88418 2.62464 6.21794 2.62464C8.29058 2.62464 10.1664 3.48576 10.1664 5.22816C10.1664 7.09344 8.20322 8.01696 7.33058 8.40576C8.2253 9.06144 8.96642 9.79968 9.68642 10.559C10.3191 11.2147 10.9517 12.0557 11.4749 12.7738C12.696 11.2771 13.5034 9.92352 13.5034 9.04224C13.5034 7.8528 12.216 7.81248 10.8855 7.7712V7.52544L18.4983 7.36128V7.60704C15.5751 7.95552 13.8739 10.5802 11.6487 13.0406L11.6477 13.0397ZM6.89282 11.7475C6.30434 11.0918 5.06018 10.0454 4.49378 9.57408C3.68642 10.415 3.16322 11.4806 3.16322 13.2029C3.16322 14.9251 4.40642 16.1146 5.9117 16.1146C7.54754 16.1146 8.13698 15.8275 9.38018 14.9251C8.5949 13.6944 7.96226 12.936 6.89378 11.7475H6.89282ZM6.26018 3.01344C5.27906 3.01344 4.77698 4.08 4.77698 4.71552C4.77698 5.5968 4.88642 5.9664 5.32226 6.54048C5.82434 7.19616 6.34754 7.58592 7.13282 8.24256C7.7213 7.58688 7.89602 6.76608 7.89602 5.63904C7.89602 4.38816 7.35074 3.0144 6.26018 3.0144V3.01344Z"/></svg></span>'
PLAY_16X9 = '<span class="yt-play" aria-hidden="true"><svg viewBox="0 0 68 48" focusable="false"><path class="yt-play-bg" d="M66.52 7.74c-.78-2.93-2.49-5.41-5.42-6.19C55.79.13 34 0 34 0S12.21.13 6.9 1.55C3.97 2.33 2.27 4.81 1.48 7.74.06 13.05 0 24 0 24s.06 10.95 1.48 16.26c.78 2.93 2.49 5.41 5.42 6.19C12.21 47.87 34 48 34 48s21.79-.13 27.1-1.55c2.93-.78 4.64-3.26 5.42-6.19C67.94 34.95 68 24 68 24s-.06-10.95-1.48-16.26z"/><path d="M45 24 27 14v20" fill="#fff"/></svg></span>'


def _initial_data(raw: bytes) -> dict | None:
    text = raw.decode("utf-8", "replace")
    m = re.search(r"var ytInitialData\s*=\s*(\{.*?\});\s*</script>", text, re.S)
    if not m:
        return None
    try:
        return json.loads(m.group(1))
    except ValueError:
        return None


def _walk(o, keys: tuple[str, ...], out: list) -> None:
    if isinstance(o, dict):
        for k in keys:
            if k in o:
                out.append((k, o[k]))
                return
        for v in o.values():
            _walk(v, keys, out)
    elif isinstance(o, list):
        for v in o:
            _walk(v, keys, out)


def _badges(o) -> list[str]:
    found: list = []
    _walk(o, ("thumbnailBadgeViewModel",), found)
    return [b.get("text", "").strip() for _, b in found if isinstance(b, dict)]


def _urls(o) -> list[str]:
    s = json.dumps(o)
    return re.findall(r'"url": "(/(?:watch|shorts)[^"]*)"', s)


def badge_seconds(badge: str) -> int:
    sec = 0
    for part in badge.split(":"):
        sec = sec * 60 + int(part)
    return sec


_tab_cache: dict[str, list[dict] | None] = {}


def fetch_videos_tab(cfg: dict) -> list[dict] | None:
    """Long-form uploads from the channel's Videos tab as [{id, title, duration}] in the tab's order, or None.
    The result is cached per URL, so the three entries share one request."""
    url = cfg["url"]
    if url not in _tab_cache:
        _tab_cache[url] = _fetch_videos_tab(cfg)
    return _tab_cache[url]


def _fetch_videos_tab(cfg: dict) -> list[dict] | None:
    url = cfg["url"]
    raw = get(url)
    if raw is None:
        warn(f"{cfg['founder']}: Videos tab request failed or was not 200 ({url})")
        return None
    data = _initial_data(raw)
    if data is None:
        warn(f"{cfg['founder']}: ytInitialData not found or not parseable on {url}")
        return None
    items: list = []
    _walk(data, ("lockupViewModel", "videoRenderer"), items)
    out, seen = [], set()
    for kind, o in items:
        if kind == "lockupViewModel":
            vid = o.get("contentId", "")
            if o.get("contentType") != "LOCKUP_CONTENT_TYPE_VIDEO":
                continue
            title = (((o.get("metadata") or {}).get("lockupMetadataViewModel") or {}).get("title") or {}).get("content", "")
            badges = _badges(o.get("contentImage"))
        else:  # older renderer, kept as a fallback in case YouTube serves it
            vid = o.get("videoId", "")
            title = "".join(r.get("text", "") for r in (o.get("title") or {}).get("runs", []))
            badges = [(o.get("lengthText") or {}).get("simpleText", "")]
        dur = next((b for b in badges if BADGE_RE.match(b)), None)
        urls = _urls(o)
        # Long-form only: no Shorts (a /shorts/ link or a SHORTS badge), no live/upcoming (no duration badge).
        if not vid or not title.strip() or dur is None or vid in seen:
            continue
        if any(u.startswith("/shorts/") for u in urls) or any(b.upper() == "SHORTS" for b in badges):
            continue
        seen.add(vid)
        out.append({"id": vid, "title": title.strip(), "duration": dur})
        if len(out) >= VIDEOS_TAB_MAX:
            break
    if not out:
        warn(f"{cfg['founder']}: Videos tab has 0 long-form videos")
        return None
    return out


_pub_cache: dict[str, str | None] = {}


def publish_date(vid: str) -> str | None:
    """publishDate from the watch page as an ISO string in UTC, or None."""
    if vid in _pub_cache:
        return _pub_cache[vid]
    res = None
    for attempt in range(4):   # the watch page sometimes comes back as a bot check (LOGIN_REQUIRED); retry
        if attempt:
            time.sleep(2 * attempt)
        raw = get(f"https://www.youtube.com/watch?v={vid}")
        m = re.search(rb'"publishDate"\s*:\s*"([^"]+)"', raw) if raw else None
        if not m:
            continue
        try:
            d = datetime.fromisoformat(m.group(1).decode().replace("Z", "+00:00"))
        except ValueError:
            continue
        if d.tzinfo is None:
            d = d.replace(tzinfo=ZoneInfo("UTC"))
        res = d.astimezone(ZoneInfo("UTC")).isoformat()
        break
    if res is None:
        warn(f"publish date not found for {vid}; the card shows no date until a later run finds it")
    _pub_cache[vid] = res
    return res


def _letterbox_to_16x9(im):
    """Crop a letterboxed 4:3 YouTube poster (sddefault/hqdefault) to its picture rows, then scale and
    centre-trim to 1280x720 so there are no black bars."""
    from PIL import Image

    w, h = im.size
    g = im.convert("L")
    px = g.load()
    rows = [y for y in range(h) if sum(px[x, y] for x in range(w)) / w > 20]
    if not rows:
        return None
    top, bot = rows[0] + 1, rows[-1]   # step 1px past the soft edge row on each side
    if bot - top < h // 3:
        return None
    im = im.crop((0, top, w, bot))
    if im.width / im.height >= 16 / 9:
        nw = round(im.width * 720 / im.height)
        im = im.resize((nw, 720), Image.LANCZOS)
        left = (nw - 1280) // 2
        return im.crop((left, 0, left + 1280, 720))
    nh = round(im.height * 1280 / im.width)
    im = im.resize((1280, nh), Image.LANCZOS)
    top = (nh - 720) // 2
    return im.crop((0, top, 1280, top + 720))


def make_poster_16x9(vid: str) -> tuple[str | None, list[int]] | None:
    """Self-hosted 1280x720 poster in assets/img/yt-16x9/<id>.jpg; existing files are kept as they are."""
    from PIL import Image

    dest = THUMBS_16X9 / f"{vid}.jpg"
    if dest.exists():
        with Image.open(dest) as im:
            return None, [im.width, im.height]
    for name in ("maxresdefault", "sddefault", "hqdefault"):
        raw = get(f"https://i.ytimg.com/vi/{vid}/{name}.jpg")
        if not raw:
            continue
        try:
            im = Image.open(io.BytesIO(raw)).convert("RGB")
        except Exception:
            continue
        if name == "maxresdefault":
            if im.size != (1280, 720):
                im = im.resize((1280, 720), Image.LANCZOS)
            note = "maxresdefault 1280x720"
        else:
            im = _letterbox_to_16x9(im)
            if im is None:
                continue
            note = f"{name} (cropped to the picture rows, scaled and trimmed to 1280x720; maxresdefault not available)"
        THUMBS_16X9.mkdir(parents=True, exist_ok=True)
        im.save(dest, "JPEG", quality=90, optimize=True, progressive=True)
        return note, [im.width, im.height]
    return None


def refresh_data_videos_tab(cfg: dict, stored: list[dict]) -> list[dict] | None:
    entries = fetch_videos_tab(cfg)
    if entries is None:
        return None
    prev = {v["id"]: v for v in stored}
    wanted = cfg.get("videos")
    if wanted:
        # Fixed per-page list (founder pages): keep only these IDs, in the list's order. A listed video
        # that is not on the tab's first page keeps its stored entry; with no stored entry it is skipped.
        on_tab = {e["id"]: e for e in entries}
        picked = []
        for vid in wanted:
            if vid in on_tab:
                picked.append(on_tab[vid])
            elif vid in prev:
                warn(f"{cfg['founder']}: {vid} is not on the Videos tab; keeping its stored data")
                picked.append({"id": vid, "stored": prev[vid]})
            else:
                warn(f"{cfg['founder']}: {vid} is not on the Videos tab and has no stored data; skipping it")
        entries = picked
    videos = []
    for e in entries:
        if "stored" in e:
            videos.append(e["stored"])
            continue
        vid, old = e["id"], prev.get(e["id"], {})
        poster = make_poster_16x9(vid)
        if poster is None:
            warn(f"{cfg['founder']}: no thumbnail could be made for {vid}; skipping this video")
            continue
        note, size = poster
        published = old.get("published") or publish_date(vid)
        videos.append({
            "id": vid,
            "title": e["title"],
            "published": published,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "short": False,
            "poster": f"assets/img/yt-16x9/{vid}.jpg",
            "posterSource": note or old.get("posterSource") or "existing local poster",
            "posterSize": size,
            # The badge exactly as the Videos tab shows it (YouTube rounds, so it can be 1s off lengthSeconds).
            "durationSec": badge_seconds(e["duration"]),
            "duration": e["duration"],
            "dateLabel": date_label(published) if published else None,
        })
    if not videos:
        warn(f"{cfg['founder']}: no usable videos on the Videos tab")
        return None
    return videos


def render_card_16x9(v: dict) -> str:
    t = esc(v["title"])
    w, h = v["posterSize"]
    dur = f'<span class="yt-dur">{esc(v["duration"])}</span>' if v.get("duration") else ""
    date = (f'<span class="yt-dot" aria-hidden="true">·</span><span class="yt-date">{esc(v["dateLabel"])}</span>'
            if v.get("dateLabel") else "")
    return (f'<button type="button" class="yt-card" data-yt="{esc(v["id"])}" data-yt-wide="1" data-yt-title="{t}" aria-label="Play video: {t}">\n'
            f'<span class="yt-thumb"><img src="{{{{R}}}}assets/img/yt-16x9/{esc(v["id"])}.jpg" alt="" width="{w}" height="{h}" loading="eager" decoding="async">{PLAY_16X9}{dur}</span>\n'
            f'<span class="yt-meta">{AVATAR_16X9}<span class="yt-txt"><span class="yt-t">{t}</span><span class="yt-sub"><span class="yt-chn">&amp;together</span>{date}</span></span></span>\n'
            f'</button>\n')


def render_strip_16x9(cfg: dict, videos: list[dict], cls: str = "yt-strip yt16 yt-white") -> str:
    n = len(videos)
    per = int(cfg.get("per_page") or (4 if "yt16-compact" in cls.split() else 3))
    per_attr = f' data-yt-per-page="{per}"' if cfg.get("per_page") else ""
    dots = "".join('<i class="on"></i>' if i == 0 else "<i></i>" for i in range(n))
    return (f'<section class="{cls}" aria-labelledby="yt-strip-h" data-yt-strip{per_attr} data-founder="{esc(cfg["founder"])}" data-yt-feed="{esc(cfg["feed_id"])}">\n'
            f'<div class="wrap">\n'
            f'<div class="yt-head">\n'
            f'<div class="yt-head-l"><p class="yt-eyebrow">{EYEBROW_SVG}Latest on YouTube</p><h2 class="yt-title" id="yt-strip-h">{esc(cfg["heading"])}</h2></div>\n'
            f'<div class="yt-tools">\n'
            f'<span class="yt-count" aria-live="polite">1–{min(per, n)} of {n}</span>\n'
            f'{NAV}\n'
            f'<a class="yt-chan" href="{esc(cfg["channel_url"])}" target="_blank" rel="noopener">View channel on YouTube <span aria-hidden="true">↗</span></a>\n'
            f'</div>\n'
            f'</div>\n'
            f'<div class="yt-rail"><div class="yt-track">\n'
            + "".join(render_card_16x9(v) for v in videos)
            + f'</div></div>\n'
            f'<p class="yt-swipe"><span class="yt-dots" aria-hidden="true">{dots}</span>Swipe for all {n} videos <span aria-hidden="true">→</span></p>\n'
            f'</div>\n'
            f'</section>')

# ---------------------------------------------------------------- per founder
def load_json(path: Path):
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return None


def write_if_changed(path: Path, text: str) -> bool:
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True


def refresh_data(cfg: dict, stored: list[dict]) -> list[dict] | None:
    entries = fetch_feed(cfg)
    if entries is None:
        return None
    prev = {v["id"]: v for v in stored}
    videos = []
    for e in entries:
        if len(videos) >= MAX_VIDEOS:
            break
        vid, old = e["id"], prev.get(e["id"], {})
        short = old.get("short")
        if short is None:
            short = is_short(vid)
            if short is None:
                short = False  # unknown: use the 16:9 treatment rather than cropping a landscape video
        poster = make_poster(vid, short)
        if poster is None:
            warn(f"{cfg['founder']}: no thumbnail could be downloaded for {vid}; skipping this video")
            continue
        note, size = poster
        sec = length_seconds(vid)
        if sec is None:
            sec = old.get("durationSec")
        v = {
            "id": vid,
            "title": e["title"],
            "published": datetime.fromisoformat(e["published"].replace("Z", "+00:00")).isoformat(),
            "url": f"https://www.youtube.com/watch?v={vid}",
            "short": bool(short),
            "poster": f"assets/yt-thumbs/{vid}-poster.jpg",
            "posterSource": note or old.get("posterSource") or "existing local poster",
            "posterSize": size,
            "durationSec": sec,
            "duration": fmt_duration(sec) if sec else None,
            "dateLabel": date_label(e["published"]),
        }
        videos.append(v)
    if not videos:
        warn(f"{cfg['founder']}: no usable videos in the feed")
        return None
    return videos


def update_page(cfg: dict, videos: list[dict]) -> bool:
    page = ROOT / cfg["page"]
    src = page.read_text(encoding="utf-8")
    found = STRIP_RE.findall(src)
    if len(found) != 1:
        warn(f"{cfg['founder']}: expected exactly one <section class=\"yt-strip\"> in {cfg['page']}, found {len(found)}; page left as is")
        return False
    if cfg.get("type") == "videos_tab":
        # T-162: 16:9 long-form strip; the config's classes win so a Shorts strip is always replaced.
        new = STRIP_RE.sub(lambda m: render_strip_16x9(cfg, videos, cfg.get("classes") or m.group(1)), src, count=1)
    else:
        # Keep the section's existing classes (e.g. yt-linen) when regenerating.
        new = STRIP_RE.sub(lambda m: render_strip(cfg, videos, m.group(1)), src, count=1)
    return write_if_changed(page, new)


def main(argv: list[str]) -> int:
    fetch = "--no-fetch" not in argv
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    for key, cfg in config.items():
        cfg.setdefault("founder", key)
        data_path = ROOT / cfg["data"]
        stored = load_json(data_path) or []
        videos = None
        if fetch:
            try:
                if cfg.get("type") == "videos_tab":
                    videos = refresh_data_videos_tab(cfg, stored)
                else:
                    videos = refresh_data(cfg, stored)
            except Exception as e:  # safety net: never fail the run, keep the last good state
                warn(f"{cfg['founder']}: refresh failed ({e!r})")
                videos = None
            if videos is None:
                warn(f"{cfg['founder']}: keeping the existing data, thumbnails and page markup")
                continue
            else:
                text = json.dumps(videos, ensure_ascii=False, indent=1) + "\n"
                if write_if_changed(data_path, text):
                    print(f"updated {cfg['data']}")
        else:
            if not stored:
                warn(f"{cfg['founder']}: no stored data in {cfg['data']}")
                continue
            videos = stored
        if update_page(cfg, videos):
            print(f"updated {cfg['page']}")
        else:
            print(f"{cfg['page']}: strip unchanged")
    subprocess.run([sys.executable, str(ROOT / "build" / "build.py")], cwd=ROOT, check=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

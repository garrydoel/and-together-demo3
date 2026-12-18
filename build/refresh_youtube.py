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

Safe fallback: if a founder's feed fails (network error, non-200, unparseable, 0 entries) the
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

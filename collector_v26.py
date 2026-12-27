"""Sign Checker v26: deepen official-site + LivePocket discovery.

v25 remains the authoritative Mangaoh parser. This layer adds focused discovery
for official announcement pages whose application URL (often LivePocket)
appears after the first announcement.
"""
from __future__ import annotations

import hashlib
import json
import re
from datetime import datetime
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

import collector_v25 as previous_collector

OUT = previous_collector.OUT
JST = previous_collector.JST
UA = {"User-Agent": "Mozilla/5.0 (compatible; SignChecker/1.0)"}

WATCH_PAGES = [
    {
        "source": "SHAFT TEN",
        "url": "https://shaften.shop/news/new/2026/10/02/news_20261002/",
        "creator": "梅津泰臣",
        "category": "autograph_event",
        "location": "原宿 ACG_Labo",
        "title_hint": "梅津泰臣監督 サイン会",
        "event_start": "2026-10-31T00:00:00+09:00",
    },
]

SIGN_WORDS = re.compile(r"サイン会|直筆サイン|サイン本|直筆色紙|イラスト色紙|原画|スケブ|在廊|セミオーダー")
ACTION_WORDS = re.compile(r"申込|応募|受付|整理券|チケット|先着|抽選|締切|定員|キャンセル|追加枠|当日枠|購入条件|対象商品")
LIVEPOCKET_RE = re.compile(r"https?://(?:t\.)?livepocket\.jp/[^\s\"'<>]+", re.I)


def tidy(v):
    return re.sub(r"\s+", " ", str(v or "")).strip()


def sid(url, creator):
    return hashlib.sha1(("official-watch|" + creator + "|" + url).encode("utf-8")).hexdigest()[:16]


def fetch(url):
    r = requests.get(url, timeout=25, headers=UA)
    r.raise_for_status()
    return r.text, r.url


def parse_watch(spec, previous_payload, now):
    raw, final_url = fetch(spec["url"])
    soup = BeautifulSoup(raw, "html.parser")
    text = tidy(soup.get_text(" ", strip=True))
    if not SIGN_WORDS.search(text):
        return None

    links = []
    for a in soup.find_all("a", href=True):
        href = urljoin(final_url, a.get("href"))
        label = tidy(a.get_text(" ", strip=True))
        if "livepocket.jp" in href.lower() or ACTION_WORDS.search(label):
            links.append((label, href))
    for m in LIVEPOCKET_RE.findall(raw):
        links.append(("LivePocket", m.rstrip(").,]")))

    live = next((u for _, u in links if "livepocket.jp" in u.lower()), None)
    action_evidence = " / ".join(x for x in [
        "LivePocket受付URL検出" if live else "",
        "先着" if "先着" in text else "",
        "抽選" if "抽選" in text else "",
        "整理券" if "整理券" in text else "",
        "応募受付記載" if re.search(r"応募|申込|受付", text) else "",
    ] if x)

    item_id = sid(spec["url"], spec["creator"])
    prior = {str(x.get("id") or ""): x for x in previous_payload.get("items", [])}
    old = prior.get(item_id) or {}
    first_seen = old.get("first_seen_at") or now.isoformat()

    acquisition = "first_come" if "先着" in text else ("lottery_open" if "抽選" in text else "unknown")
    action_state = "accepting" if live and re.search(r"受付|応募|申込", text) else "upcoming"
    score = 118 if acquisition == "first_come" else (105 if live else 92)
    tags = ["公式サイト", "サイン会", "重点監視"]
    if live: tags += ["LivePocket", "受付URL検出"]
    if acquisition == "first_come": tags += ["先着"]
    elif acquisition == "lottery_open": tags += ["抽選"]
    if not old: tags.insert(0, "新着")

    return {
        "id": item_id,
        "title": spec["title_hint"],
        "source": spec["source"],
        "source_tag": spec["source"],
        "creator": spec["creator"],
        "location": spec["location"],
        "category": spec["category"],
        "method": "first_come" if acquisition == "first_come" else ("lottery" if acquisition == "lottery_open" else "unknown"),
        "acquisition": acquisition,
        "score": score,
        "reasons": "公式告知からサイン会を重点監視" + ((" / " + action_evidence) if action_evidence else ""),
        "url": spec["url"],
        "apply_url": live,
        "status": "open",
        "dates": [],
        "event_start": spec.get("event_start"),
        "apply_start": None,
        "apply_end": None,
        "event_end": None,
        "price_yen": None,
        "fetched_at": now.isoformat(),
        "expired": False,
        "tags": tags,
        "lifecycle": "active",
        "lifecycle_reason": "official_signing_watch",
        "action_state": action_state,
        "first_seen_at": first_seen,
        "last_seen_at": now.isoformat(),
        "watch_fingerprint": hashlib.sha1((action_evidence + "|" + (live or "")).encode()).hexdigest()[:12],
    }


FALLBACK_ROOTS = {
    "melonbooks": "https://www.melonbooks.co.jp/",
    "animate": "https://www.animate.co.jp/",
    "gamers": "https://www.gamers.co.jp/",
}


def discover_candidates(root):
    from urllib.parse import urlsplit, urldefrag
    host = urlsplit(root).hostname
    queue, seen, hits, errors = [root], set(), {}, []
    fetched = 0
    while queue and len(seen) < 4:
        url = queue.pop(0)
        if url in seen:
            continue
        seen.add(url)
        try:
            response = requests.get(url, headers=UA, timeout=(4, 8), allow_redirects=False)
            response.raise_for_status()
            if response.status_code != 200:
                raise ValueError(str(response.status_code))
            soup = BeautifulSoup(response.content, "html.parser")
            if not soup.select_one("a[href]"):
                raise ValueError("no links")
            fetched += 1
            for a in soup.select("a[href]"):
                link = urldefrag(urljoin(url, a["href"]))[0]
                parsed = urlsplit(link)
                if parsed.scheme != "https" or parsed.netloc != host:
                    continue
                label = tidy(" ".join([a.get_text(" ", strip=True), a.get("title", "")] +
                                      [img.get("alt", "") for img in a.select("img")]))
                if re.search("サイン会|サイン本|直筆|在廊|サイン色紙", label):
                    hits[link] = label[:200]
                elif url == root and re.search("イベント|フェア|お知らせ", label):
                    if link not in queue and link not in seen:
                        queue.append(link)
        except Exception as exc:
            errors.append(f"{url}: {type(exc).__name__} {str(exc)[:100]}")
    return {"pages": fetched, "errors": errors,
            "candidates": [{"url": k, "title": v} for k, v in list(hits.items())[:30]]}


def audit_sources(payload):
    sources = payload.get("sources", {})
    failed = {}
    for key, root in FALLBACK_ROOTS.items():
        status = sources.get(key) or {}
        if not status.get("enabled") or not status.get("count"):
            failed[key] = discover_candidates(root)
            print(f"::warning::Check {key}, fallback candidates: {len(failed[key]['candidates'])}")
    payload["collection_health"] = {"needs_review": failed}


WANI = {
    "booth": "https://wanimaga.booth.pm/items",
    "store": "https://store.wani.com/",
    "publisher": "https://wanimagazine.com/",
    "gallery": "https://space-caiman.com/",
}
PLATFORMS = ("booth.pm", "base.shop", "thebase.in", "stores.jp", "fanbox.cc",
             "fantia.jp", "ci-en.dlsite.com", "pixiv.net", "livepocket.jp", "x.com")


PUBLISHERS = {
    "コアマガジン": {"booth": "https://coremaga-goods.booth.pm/items",
                  "hotmilk_booth": "https://comic-hotmilk.booth.pm/items",
                  "store": "https://shop.cmz.jp/", "editor": "https://r18.cmz.jp/"},
    "クロエ出版・真激": {"booth": "https://kuroeshop.booth.pm/items", "editor": "https://shingeki.jp/"},
    "キルタイムコミュニケーション": {"publisher": "https://www.ktcom.jp/index2.htm"},
}


def publisher_scan(previous, now, roots=WANI):
    from urllib.parse import urlsplit, urldefrag
    stamp = now.isoformat()
    state = {"roots": roots, "x": "https://x.com/wanimagazine" if roots is WANI else None, "checks": {},
             "changes": list(previous.get("changes", [])),
             "links": dict(previous.get("links", {})),
             "snapshot": dict(previous.get("snapshot", {}))}
    for key, root in roots.items():
        try:
            r = requests.get(root, headers=UA, timeout=(4, 10))
            r.raise_for_status()
            soup = BeautifulSoup(r.content, "html.parser")
            found = {}
            for a in soup.select("a[href]"):
                url = urldefrag(urljoin(r.url, a["href"]))[0]
                u = urlsplit(url)
                if u.scheme != "https" or not u.hostname or u.username or u.password:
                    continue
                label = tidy(" ".join([a.get_text(" ", strip=True), a.get("title") or ""] +
                                      [i.get("alt") or "" for i in a.select("img")]))[:240]
                if any(u.hostname == h or u.hostname.endswith("." + h) for h in (*PLATFORMS, "twitter.com")):
                    if not re.search(r"/(intent|share|login|signup)(/|$)", u.path):
                        state["links"][url.split("?")[0]] = key
                if key.endswith("booth"):
                    m = re.fullmatch(r"/(?:ja/)?items/([0-9]+)/?", u.path)
                    if not m or u.hostname not in (urlsplit(root).hostname, "booth.pm"):
                        continue
                    url = root + "/" + m[1]
                elif not re.search("直筆|サイン|色紙|在廊|追加枠|再販", label):
                    continue
                if len(label) >= len(found.get(url, "")):
                    found[url] = label
            if key.endswith("booth") and urlsplit(r.url).hostname == urlsplit(root).hostname:
                for card in soup.select("[data-item-id]"):
                    item_id = card.get("data-item-id", "")
                    if re.fullmatch(r"[0-9]+", item_id):
                        target = root + "/" + item_id
                        title = tidy(card.get("data-item-name") or card.get_text(" ", strip=True))
                        if title:
                            found[target] = title[:240]
            if not found and (key.endswith("booth") or not soup.select_one("a[href]")):
                raise ValueError(f"no listing: HTTP {r.status_code}, anchors={len(soup.select('a[href]'))}, bytes={len(r.content)}")
            old = state["snapshot"].get(key)
            if old is not None:
                for url, title in found.items():
                    if old.get(url) != title:
                        state["changes"].append(dict(at=stamp, source=key, url=url,
                            title=title, kind="掲載文変更" if url in old else "一覧に追加"))
            state["snapshot"][key] = found
            state["checks"][key] = dict(count=len(found), baseline=old is None, last_ok=stamp)
        except Exception as exc:
            state["checks"][key] = {"error": str(exc)[:140], "last_ok": previous.get("checks", {}).get(key, {}).get("last_ok")}
            print(f"::warning::{root} unavailable")
    state["changes"] = state["changes"][-80:]
    state["links"] = dict([(url, src) for url, src in state["links"].items()
                           if urlsplit(url).hostname not in ("booth.pm", "manage.booth.pm")
                           and not re.search(r"/(sign_in|carts|conversations|settings|guide|about|booth_pm)(/|$)", url)][-100:])
    return state


def main():
    previous_payload = {}
    if OUT.exists():
        try:
            previous_payload = json.loads(OUT.read_text(encoding="utf-8"))
        except Exception:
            previous_payload = {}

    previous_collector.main()
    payload = json.loads(OUT.read_text(encoding="utf-8"))
    now = datetime.now(JST)
    errors, focused = [], []

    for spec in WATCH_PAGES:
        if spec.get("event_start", "")[:10] and spec["event_start"][:10] < now.date().isoformat():
            continue
        try:
            item = parse_watch(spec, previous_payload, now)
            if item:
                item = previous_collector.previous_collector.current.radar.normalize_opportunity(item, now)
                focused.append(item)
        except Exception as exc:
            errors.append(f'{spec["source"]}: {type(exc).__name__}: {exc}')

    watched_ids = {sid(s["url"], s["creator"]) for s in WATCH_PAGES}
    base = [x for x in payload.get("items", []) if x.get("id") not in watched_ids]
    payload["items"] = focused + base
    payload["items"].sort(key=lambda x: (
        0 if x.get("top_priority") else 1,
        -int(x.get("value_score") or 0),
        -int(x.get("score") or 0),
        x.get("apply_end") or "9999",
    ))
    payload.setdefault("sources", {})["official_livepocket_watch"] = {
        "enabled": True,
        "count": len(focused),
        "active_count": len(focused),
        "watch_pages": [s["url"] for s in WATCH_PAGES if s.get("event_start", "9999")[:10] >= now.date().isoformat()],
        "errors": errors,
        "parser_version": 26,
        "mode": "official_announcement_to_livepocket",
    }
    payload = previous_collector.previous_collector.current.history_util.rebuild_counts(payload)
    payload = previous_collector.previous_collector.current.radar.rebuild_opportunity_meta(
        payload, payload.get("shosen_deep_quality") or {}
    )
    payload["count"] = len(payload["items"])
    payload["new_count"] = sum("新着" in (x.get("tags") or []) for x in payload["items"])
    audit_sources(payload)
    payload = {"collection_health": payload["collection_health"], **payload}
    payload.pop("wani_watch", None)
    payload = {"wani_watch": publisher_scan(previous_payload.get("wani_watch", {}), now), **payload}
    payload.pop("publisher_watch", None)
    watches = {name: publisher_scan(previous_payload.get("publisher_watch", {}).get(name, {}), now, roots)
               for name, roots in PUBLISHERS.items()}
    payload = {"publisher_watch": watches, **payload}
    payload["schema_version"] = 26
    payload["feed_policy"] = str(payload.get("feed_policy") or "") + "_official_livepocket_watch"
    OUT.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    print("Official/LivePocket focused", len(focused), "errors", errors)


if __name__ == "__main__":
    main()

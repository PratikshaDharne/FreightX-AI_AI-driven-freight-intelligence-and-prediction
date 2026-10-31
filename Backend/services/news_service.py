"""Live maritime news from public RSS/Atom feeds of established shipping publications.
Only headline, a short summary, date and link are stored; every item links back to the publisher.
This is the only part of FreightX AI that uses the internet (the Xkai chatbot never does)."""
import re, html, hashlib, threading, datetime as dt, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
import requests
from Backend import config
from Backend.database import db, now, iso
from Backend.services import audit_service

_lock = threading.Lock(); _running = False
UA = {"User-Agent": "FreightXAI/1.0 (+maritime news reader)", "Accept": "application/rss+xml, application/atom+xml, application/xml, text/xml"}
TAG = re.compile(r"<[^>]+>")
IMG = re.compile(r'<img[^>]+src=["\']([^"\']+)["\']', re.I)
CATS = [("Ports", ("port ", "ports", "terminal", "berth", "harbour", "harbor", "dredg", "container yard")), ("Vessels", ("vessel", "ship", "tanker", "bulker", "carrier", "fleet", "newbuild", "shipyard", "capesize", "panamax", "supramax")), ("Cargo", ("cargo", "coal", "iron ore", "grain", "bulk", "container", "freight", "lng", "commodity")), ("Markets", ("rate", "market", "index", "charter", "price", "demand", "earnings", "bdi", "baltic")), ("Safety", ("safety", "accident", "collision", "fire", "casualty", "piracy", "grounding", "spill", "red sea", "attack"))]

def categorize(title, summary):
    t = (title + " " + (summary or "")).lower()
    for name, kws in CATS:
        if any(k in t for k in kws): return name
    return "Industry"

TOPICS = [("Disruption risk", 3, ("port closure", "closed", "strike", "cyclone", "congestion", "sanction", "red sea", "suez", "panama canal", "attack", "blockade", "embargo", "grounding", "collision", "war", "piracy", "storm", "delay")),
          ("Indian east-coast ports", 3, ("india", "paradip", "visakhapatnam", "krishnapatnam", "gangavaram", "haldia", "ennore", "chennai", "bay of bengal", "kolkata")),
          ("Coal and dry bulk", 2, ("coal", "capesize", "panamax", "supramax", "handysize", "dry bulk", "iron ore", "bulker", "indonesia", "richards bay", "newcastle")),
          ("Freight market", 2, ("baltic", "bdi", "freight rate", "charter rate", "rates", "earnings", "bunker", "fuel price", "surge", "plunge", "record"))]

def importance(title, summary, image, published_at):
    t = (title + " " + (summary or "")).lower(); score = 0; why = []
    for name, w, kws in TOPICS:
        if any(k in t for k in kws): score += w; why.append(name)
    if published_at:
        age = (dt.datetime.utcnow() - dt.datetime.strptime(published_at, "%Y-%m-%d %H:%M:%S")).total_seconds() / 3600
        score += 2 if age <= 24 else 1 if age <= 72 else 0
    if image: score += 1
    return score, why

def find_image(el, raw_html):
    for c in el:
        tag = c.tag.split("}", 1)[-1]; u = c.get("url") or c.get("href")
        if tag in ("thumbnail",) and u: return u
        if tag in ("content", "enclosure") and u and ((c.get("type") or "").startswith("image") or c.get("medium") == "image" or re.search(r"\.(jpe?g|png|webp|gif)(\?|$)", u, re.I)): return u
    m = IMG.search(raw_html or "")
    return m.group(1) if m else None

def _clean(s, n=260):
    s = html.unescape(TAG.sub(" ", s or "")); s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "\u2026"

def _date(s):
    if not s: return None
    try: d = parsedate_to_datetime(s.strip())
    except Exception:
        try: d = dt.datetime.fromisoformat(s.strip().replace("Z", "+00:00"))
        except Exception: return None
    if d.tzinfo: d = d.astimezone(dt.timezone.utc).replace(tzinfo=None)
    return d.strftime("%Y-%m-%d %H:%M:%S")

def parse_feed(xml_bytes):
    root = ET.fromstring(xml_bytes); items = []
    strip = lambda t: t.split("}", 1)[-1]
    for el in root.iter():
        if strip(el.tag) not in ("item", "entry"): continue
        d = {strip(c.tag): c for c in el}; raw = " ".join((c.text or "") for c in el if strip(c.tag) in ("description", "encoded", "summary", "content"))
        title = _clean(d["title"].text if "title" in d else "", 300)
        link = None
        if "link" in d: link = d["link"].get("href") or (d["link"].text or "").strip()
        summ = _clean((d["description"].text if "description" in d else d["summary"].text if "summary" in d else "") or "")
        pub = _date((d["pubDate"].text if "pubDate" in d else d["published"].text if "published" in d else d["updated"].text if "updated" in d else None))
        img = find_image(el, raw)
        if img and not img.startswith("http"): img = None
        if title and link and link.startswith("http"): items.append({"title": title, "link": link, "summary": summ, "image": img, "category": categorize(title, summ), "published_at": pub})
    return items

def _fetch_one(name, url):
    t = now()
    try:
        r = requests.get(url, headers=UA, timeout=9); r.raise_for_status(); items = parse_feed(r.content)
        if not items: raise ValueError("feed contained no readable items")
        new = 0
        for it in items[:40]:
            h = hashlib.sha1(it["link"].encode()).hexdigest()
            if db.one("SELECT id FROM news_items WHERE link_hash=%s", (h,)): continue
            db.execute("INSERT INTO news_items (link_hash,source,title,link,summary,image_url,category,published_at,fetched_at) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)", (h, name, it["title"][:500], it["link"][:1000], it["summary"], (it["image"] or "")[:1000] or None, it["category"], it["published_at"], t)); new += 1
        _status(name, url, t, t, None, min(len(items), 40)); return True
    except Exception as e:
        _status(name, url, t, None, "%s: %s" % (type(e).__name__, str(e)[:200]), None); return False

def _status(name, url, attempt, ok, err, count):
    row = db.one("SELECT name FROM news_sources WHERE name=%s", (name,))
    if row is None: db.execute("INSERT INTO news_sources (name,url,last_attempt_at,last_ok_at,last_error,item_count) VALUES (%s,%s,%s,%s,%s,%s)", (name, url, attempt, ok, err, count or 0))
    elif ok: db.execute("UPDATE news_sources SET url=%s,last_attempt_at=%s,last_ok_at=%s,last_error=NULL,item_count=%s WHERE name=%s", (url, attempt, ok, count or 0, name))
    else: db.execute("UPDATE news_sources SET url=%s,last_attempt_at=%s,last_error=%s WHERE name=%s", (url, attempt, err, name))

def refresh():
    global _running
    with _lock:
        if _running: return
        _running = True
    try:
        ths = [threading.Thread(target=_fetch_one, args=(n, u)) for n, u in config.NEWS_FEEDS]
        [t.start() for t in ths]; [t.join(timeout=25) for t in ths]
        cutoff = (dt.datetime.utcnow() - dt.timedelta(days=45)).strftime("%Y-%m-%d %H:%M:%S")
        db.execute("DELETE FROM news_items WHERE published_at IS NOT NULL AND published_at < %s", (cutoff,))
        ok = db.one("SELECT COUNT(*) AS c FROM news_sources WHERE last_ok_at IS NOT NULL AND last_ok_at=last_attempt_at")["c"]
        audit_service.log("news_refresh", "info" if ok else "warning", "system", "News refresh: %d of %d sources reachable" % (ok, len(config.NEWS_FEEDS)))
    finally:
        _running = False

def last_update():
    r = db.one("SELECT MAX(last_ok_at) AS t FROM news_sources"); return r["t"] if r else None

def stale():
    t = last_update()
    if not t: return True
    return (dt.datetime.utcnow() - dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S")).total_seconds() > config.NEWS_TTL_MINUTES * 60

def get(source=None, q=None, limit=60, category=None):
    have = db.one("SELECT COUNT(*) AS c FROM news_items")["c"]
    if have == 0: refresh()
    elif stale() and not _running: threading.Thread(target=refresh, daemon=True).start()
    sql, par = "SELECT source,title,link,summary,image_url,category,published_at,fetched_at FROM news_items WHERE 1=1", []
    if source: sql += " AND source=%s"; par.append(source)
    if category: sql += " AND category=%s"; par.append(category)
    if q: sql += " AND (title LIKE %s OR summary LIKE %s)"; par += ["%" + q + "%"] * 2
    sql += " ORDER BY (published_at IS NULL), published_at DESC LIMIT %s"; par.append(int(limit))
    rows = db.query(sql, tuple(par)); items = []
    for r in rows:
        sc, why = importance(r["title"], r["summary"], r["image_url"], r["published_at"])
        items.append({"source": r["source"], "title": r["title"], "url": r["link"], "summary": r["summary"], "image": r["image_url"], "category": r["category"], "published_at": iso(r["published_at"]), "fetched_at": iso(r["fetched_at"]), "importance": sc, "reasons": why})
    top = sorted([i for i in items if i["importance"] >= 5 and i["reasons"]], key=lambda i: (-i["importance"], i["published_at"] or ""), reverse=False)[:6]
    top = sorted(top, key=lambda i: -i["importance"])
    return {"items": items, "top": top, "importance_rule": "Score = topic weights (disruption risk 3, Indian east-coast ports 3, coal and dry bulk 2, freight market 2) + recency (2 if under 24 h, 1 if under 72 h) + 1 if the story has an image. Top stories need a score of 5 or more and at least one matching topic.", "updated_at": iso(last_update()), "refreshing": _running, "sources": sources_status()}

def sources_status():
    st = {r["name"]: r for r in db.query("SELECT * FROM news_sources")}
    out = []
    for n, u in config.NEWS_FEEDS:
        r = st.get(n)
        out.append({"name": n, "url": u, "status": "unknown" if not r else ("ok" if r["last_ok_at"] and r["last_ok_at"] == r["last_attempt_at"] else "error"), "last_ok_at": iso(r["last_ok_at"]) if r else None,
                    "last_attempt_at": iso(r["last_attempt_at"]) if r else None, "error": r["last_error"] if r else None, "items": r["item_count"] if r else 0})
    return out

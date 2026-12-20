"""Finds PUBLIC posts where people ask for something your product solves, and drafts a helpful
reply for each. It never posts or messages anyone: you review and send them yourself.
(Auto-posting/DMing breaks Reddit/HN rules and gets accounts banned.)"""
import json, re
from pathlib import Path
import requests
from . import config
from .generator import llm_json
from .utils import get_logger, retry

log = get_logger("leads")
HEADERS = {"User-Agent": "product-pipeline/1.0 (personal research script)"}
SEEN = Path(config.ROOT / "state" / "leads_seen.json")
REQUEST_WORDS = ("looking for", "need a", "need an", "where can i", "recommend", "anyone have",
                 "any good", "suggest", "template", "does anyone", "how do i", "help me")


def _seen() -> set:
    try:
        return set(json.loads(SEEN.read_text()))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


@retry(times=3)
def _get(url, **params):
    r = requests.get(url, headers=HEADERS, params=params, timeout=config.HTTP_TIMEOUT)
    r.raise_for_status()
    return r.json()


def _search(queries: list[str]) -> list[dict]:
    found = []
    for q in queries:
        try:
            data = _get("https://www.reddit.com/search.json", q=q, sort="new", t="month", limit=25)
            for c in data["data"]["children"]:
                d = c["data"]
                found.append({"id": "r_" + d["id"], "source": "Reddit r/" + d["subreddit"],
                              "url": "https://reddit.com" + d["permalink"], "title": d["title"],
                              "text": (d.get("selftext") or "")[:400]})
        except Exception as e:
            log.warning("Reddit search '%s' skipped: %s", q, e)
        try:
            data = _get("https://hn.algolia.com/api/v1/search_by_date", query=q, tags="ask_hn", hitsPerPage=15)
            for h in data.get("hits", []):
                found.append({"id": "h_" + h["objectID"], "source": "Hacker News",
                              "url": f"https://news.ycombinator.com/item?id={h['objectID']}",
                              "title": h.get("title") or "", "text": (h.get("story_text") or "")[:400]})
        except Exception as e:
            log.warning("HN search '%s' skipped: %s", q, e)
    return found


def find_leads(niche: dict, spec: dict, product_url: str, out: Path) -> int:
    queries = llm_json(f"""Give 3 short search queries (2-5 words) people would type when asking for
help with this: {json.dumps(niche)}. Return JSON: {{"queries": [str, str, str]}}""").get("queries", [])[:3]
    seen = _seen()
    leads, ids = [], set()
    for l in _search(queries):
        blob = (l["title"] + " " + l["text"]).lower()
        if l["id"] in seen or l["id"] in ids or not any(w in blob for w in REQUEST_WORDS):
            continue
        ids.add(l["id"]); leads.append(l)
    leads = leads[:config.MAX_LEADS]
    if not leads:
        log.info("No fresh leads found today")
        return 0
    prompt = f"""You are a student who made this product: "{spec['title']}" - {spec['description'][:300]}
Product link: {product_url or '[link]'}
For each post below, write a short (2-4 sentences), genuinely helpful reply. First give one concrete
useful tip that answers their request. Only if the product truly fits, add ONE sentence saying you made
it and include the link. No hype, no claims, no pressure. Posts: {json.dumps(leads)}
Return JSON: {{"replies": [{{"id": str, "reply": str}}]}}"""
    replies = {r["id"]: r["reply"] for r in llm_json(prompt).get("replies", [])}
    lines = ["# Leads for " + spec["title"],
             "", "> Review each one. Post manually, follow each community's self-promotion rules,",
             "> and skip any that don't fit. Do NOT mass-DM people.", ""]
    for l in leads:
        lines += [f"## {l['title']}", f"{l['source']} - {l['url']}", "",
                  "**Draft reply:**", "", replies.get(l["id"], "(no draft generated)"), "", "---", ""]
    (out / "leads.md").write_text("\n".join(lines), encoding="utf-8")
    SEEN.write_text(json.dumps(sorted(seen | ids)[-500:]))
    log.info("Wrote %d leads to %s", len(leads), out / "leads.md")
    return len(leads)

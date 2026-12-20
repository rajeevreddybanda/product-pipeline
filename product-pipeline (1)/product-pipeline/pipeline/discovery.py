"""Collects demand signals from free public sources. Every source is optional:
if one is blocked or rate-limited, the pipeline continues with the others."""
import requests
from . import config
from .utils import get_logger, retry

log = get_logger("discovery")
HEADERS = {"User-Agent": "product-pipeline/1.0 (personal research script)"}


@retry(times=3)
def _get_json(url, **params):
    r = requests.get(url, headers=HEADERS, params=params, timeout=config.HTTP_TIMEOUT)
    r.raise_for_status()
    return r.json()


def from_hackernews() -> list[str]:
    data = _get_json("https://hn.algolia.com/api/v1/search",
                     tags="story", query="template OR planner OR checklist OR prompts",
                     numericFilters="points>20", hitsPerPage=20)
    return [h["title"] for h in data.get("hits", []) if h.get("title")]


def from_reddit() -> list[str]:
    out = []
    for sub in config.REDDIT_SUBS:
        try:
            data = _get_json(f"https://www.reddit.com/r/{sub}/top.json", t="week", limit=15)
            out += [c["data"]["title"] for c in data["data"]["children"]]
        except Exception as e:  # Reddit often blocks datacenter IPs (incl. GitHub Actions)
            log.warning("Reddit r/%s skipped: %s", sub, e)
    return out


def from_trends() -> list[str]:
    try:
        from pytrends.request import TrendReq
        py = TrendReq(hl="en-US", tz=330, timeout=(10, 25))
        queries = ["notion template", "printable planner", "chatgpt prompts", "study planner"]
        py.build_payload(queries, timeframe="today 3-m")
        related = py.related_queries()
        out = []
        for q in queries:
            df = (related.get(q) or {}).get("rising")
            if df is not None:
                out += df["query"].head(5).tolist()
        return out
    except Exception as e:  # pytrends is unofficial and often rate-limited
        log.warning("Google Trends skipped: %s", e)
        return []


def collect_signals() -> list[str]:
    signals = []
    for name, fn in (("hackernews", from_hackernews), ("reddit", from_reddit), ("trends", from_trends)):
        try:
            got = fn()
            log.info("%s: %d signals", name, len(got))
            signals += got
        except Exception as e:
            log.error("%s failed: %s", name, e)
    if not signals:
        log.warning("No live signals; falling back to seed niches")
        signals = list(config.SEED_NICHES)
    return signals[:120]

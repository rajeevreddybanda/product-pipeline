"""Builds a free storefront (docs/index.html) for GitHub Pages from the product history."""
import json, shutil
from html import escape
from pathlib import Path
from . import config


def _links() -> dict:
    try:
        return json.loads((config.ROOT / "state" / "links.json").read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return {}


def build_site(history: list) -> Path:
    docs = config.ROOT / "docs"
    (docs / "covers").mkdir(parents=True, exist_ok=True)
    links, cards = _links(), []
    for h in reversed(history):
        slug = h.get("slug")
        if not slug or not h.get("description"):
            continue
        src = config.OUTPUT_DIR / slug / "cover.png"
        if src.exists():
            shutil.copy(src, docs / "covers" / f"{slug}.png")
        url = links.get(slug) or config.BUY_LINK or config.CONTACT_LINK
        label = "Buy now" if (links.get(slug) or config.BUY_LINK) else "Contact me to buy"
        btn = f'<a class="btn" href="{escape(url)}">{label} - ${h["price"]:g}</a>' if url else ""
        cards.append(f'<article><img src="covers/{escape(slug)}.png" alt="">'
                     f'<h2>{escape(h["title"])}</h2><p>{escape(h["description"])}</p>{btn}</article>')
    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>{escape(config.SELLER_NAME)}</title>
<style>body{{font-family:system-ui,sans-serif;max-width:900px;margin:auto;padding:20px;color:#222}}
article{{border:1px solid #ddd;border-radius:12px;padding:16px;margin:20px 0}}
img{{max-width:100%;border-radius:8px}}.btn{{display:inline-block;background:#1f3a5f;color:#fff;
padding:10px 18px;border-radius:8px;text-decoration:none}}</style></head><body>
<h1>{escape(config.SELLER_NAME)}</h1><p>Practical PDF templates and checklists. Instant download or sent to you after payment.</p>
{''.join(cards) or '<p>Products coming soon.</p>'}</body></html>"""
    (docs / "index.html").write_text(page, encoding="utf-8")
    return docs / "index.html"

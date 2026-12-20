import json, sys, traceback
from datetime import datetime, timezone
from . import config
from .builder import build_pdf, make_cover
from .discovery import collect_signals
from .generator import generate_product, pick_niche
from .leads import find_leads
from .publisher import publish
from .site import build_site, _links
from .utils import get_logger, load_history, save_history, slugify

log = get_logger("main")


def run() -> int:
    history, signals = load_history(), collect_signals()
    ok = 0
    for n in range(config.PRODUCTS_PER_RUN):
        try:
            niche = pick_niche(signals, history)
            log.info("Niche: %s", niche.get("niche"))
            spec = generate_product(niche)
            slug = slugify(spec["title"])
            out = config.OUTPUT_DIR / slug
            out.mkdir(parents=True, exist_ok=True)
            pdf, cover = build_pdf(spec, out / f"{slug}.pdf"), make_cover(spec, out / "cover.png")
            (out / "spec.json").write_text(json.dumps(spec, indent=2), encoding="utf-8")
            status = publish(spec, pdf, cover, out)
            history.append({"date": datetime.now(timezone.utc).isoformat(), "niche": niche.get("niche"),
                            "title": spec["title"], "slug": slug, "description": spec["description"],
                            "price": spec["price_usd"], "status": status})
            save_history(history)
            ok += 1
            log.info("Done: %s [%s]", spec["title"], status)
            try:  # leads must never break product creation
                link = _links().get(slug) or config.BUY_LINK or config.SITE_URL
                find_leads(niche, spec, link, out)
            except Exception:
                log.warning("Lead search failed:\n%s", traceback.format_exc())
        except Exception:
            log.error("Product %d failed:\n%s", n + 1, traceback.format_exc())
    try:
        build_site(history)
    except Exception:
        log.warning("Site build failed:\n%s", traceback.format_exc())
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(run())

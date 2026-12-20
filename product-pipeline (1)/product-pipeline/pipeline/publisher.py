"""Publishing. 'queue' mode is the reliable default. 'gumroad' mode drives the website with
a saved login session. Gumroad has no public product-creation API and its UI changes, so
selectors below are best effort: expect to adjust them. Check Gumroad's Terms of Service."""
import base64, json, os
from pathlib import Path
from . import config
from .utils import get_logger

log = get_logger("publisher")


def write_listing(spec: dict, out: Path) -> Path:
    p = out / "listing.md"
    p.write_text(f"# {spec['title']}\n\nPrice: ${spec['price_usd']}\n\nTags: {', '.join(spec['tags'])}\n\n"
                 f"{spec['description']}\n", encoding="utf-8")
    return p


def publish(spec: dict, pdf: Path, cover: Path, out: Path) -> str:
    write_listing(spec, out)
    if config.PUBLISH_MODE != "gumroad":
        log.info("Queue mode: files ready in %s", out)
        return "queued"
    try:
        _gumroad(spec, pdf, cover, out)
        return "published" if config.PUBLISH_LIVE else "draft"
    except Exception as e:
        log.error("Gumroad automation failed (%s). Product is still in %s - upload manually.", e, out)
        return "queued_after_failure"


def _gumroad(spec, pdf: Path, cover: Path, out: Path):
    from playwright.sync_api import sync_playwright
    raw = os.environ.get("GUMROAD_STORAGE_STATE_B64")
    if not raw:
        raise RuntimeError("GUMROAD_STORAGE_STATE_B64 not set (run scripts/save_session.py)")
    state = json.loads(base64.b64decode(raw))
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_context(storage_state=state).new_page()
        page.set_default_timeout(30000)
        try:
            page.goto("https://gumroad.com/products/new")
            if "login" in page.url:
                raise RuntimeError("Session expired - regenerate GUMROAD_STORAGE_STATE_B64")
            page.get_by_label("Name").fill(spec["title"])
            page.get_by_label("Price").fill(str(spec["price_usd"]))
            page.get_by_role("button", name="Next: Customize").click()
            page.locator("[contenteditable=true]").first.fill(spec["description"])
            page.locator("input[type=file]").first.set_input_files(str(pdf))
            page.wait_for_timeout(8000)
            page.get_by_role("button", name="Save changes").click()
            if config.PUBLISH_LIVE:
                page.get_by_role("button", name="Publish and continue").click()
            page.wait_for_timeout(3000)
            log.info("Gumroad product submitted: %s", spec["title"])
        except Exception:
            page.screenshot(path=str(out / "publish_error.png"))
            raise
        finally:
            browser.close()

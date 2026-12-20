"""Central configuration. Everything is overridable with environment variables."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUTPUT_DIR = ROOT / "output"
LOG_DIR = ROOT / "logs"
STATE_FILE = ROOT / "state" / "history.json"

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
# Model names change over time; update these if the provider retires one.
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
GROQ_MODEL = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

# queue      -> build files + listing text only, you upload manually (safest, default)
# gumroad    -> try to create the product with a saved browser session (best effort)
PUBLISH_MODE = os.getenv("PUBLISH_MODE", "queue").lower()
# If false, Gumroad product is saved as a draft and you press Publish yourself.
PUBLISH_LIVE = os.getenv("PUBLISH_LIVE", "false").lower() == "true"

PRODUCTS_PER_RUN = int(os.getenv("PRODUCTS_PER_RUN", "1"))
PRICE_USD = float(os.getenv("PRICE_USD", "7"))
LLM_MIN_INTERVAL_SEC = float(os.getenv("LLM_MIN_INTERVAL_SEC", "5"))
HTTP_TIMEOUT = 30

REDDIT_SUBS = ["Notion", "productivity", "getstudying", "Entrepreneur",
               "learnprogramming", "ChatGPTPromptGenius", "Teachers"]
SEED_NICHES = ["exam revision planner for engineering students",
               "freelancer client onboarding checklist",
               "ChatGPT prompt pack for resume writing",
               "weekly budget tracker printable"]

# --- Direct selling ---
# Where buyers pay. Per-product links go in state/links.json; BUY_LINK is the fallback
# (e.g. a Razorpay/Instamojo payment link, a UPI payment page, or a Payhip/Gumroad product link).
BUY_LINK = os.getenv("BUY_LINK", "")
# How buyers reach you if there is no payment link yet (e.g. https://wa.me/91XXXXXXXXXX).
CONTACT_LINK = os.getenv("CONTACT_LINK", "")
SITE_URL = os.getenv("SITE_URL", "")
SELLER_NAME = os.getenv("SELLER_NAME", "Student Templates")
MAX_LEADS = int(os.getenv("MAX_LEADS", "8"))

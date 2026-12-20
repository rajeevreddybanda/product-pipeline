# Digital Product Pipeline (free-tier)

Daily GitHub Actions job: scrape demand signals -> LLM picks a niche -> generates a PDF product,
cover image, title, tags and description -> saves it (or, optionally, creates a Gumroad draft).

## Read this first
- **No sales are guaranteed.** The pipeline creates products; it does not bring buyers. You must promote them.
- **Default mode is `queue`**: files appear in the run's *Artifacts*; you review and upload to Gumroad/Payhip
  (about 2 minutes). I recommend this: unreviewed AI output can be low quality, and marketplaces may
  remove or ban accounts that mass-publish it.
- **`gumroad` mode is best effort.** Gumroad and Payhip have no public product-creation API, so it drives
  the website with a saved login. Selectors in `pipeline/publisher.py` will likely need tweaking, and
  automation may conflict with the platform's Terms of Service. Check them first. Failures fall back to queue mode.
- Reddit often blocks GitHub's servers; Google Trends (pytrends) is unofficial. Both are optional;
  Hacker News and seed niches are fallbacks.

## 1. Get free API keys
- **Gemini:** https://aistudio.google.com/apikey -> Create API key.
- **Groq (optional fallback):** https://console.groq.com/keys -> Create API key.
Model names change; override with `GEMINI_MODEL` / `GROQ_MODEL` if a call returns 404.

## 2. Deploy
1. Create a new GitHub repo (public repos get unlimited Actions minutes) and push this folder.
2. Repo -> Settings -> Secrets and variables -> Actions -> **Secrets**: add `GEMINI_API_KEY` (and `GROQ_API_KEY`).
3. Actions tab -> "Daily product pipeline" -> **Run workflow** to test. Download the `products-and-logs` artifact.
4. It then runs daily at 09:00 IST. Edit the cron in `.github/workflows/daily.yml` to change it.

## 3. Optional: Gumroad automation
1. Locally: `pip install -r requirements.txt && playwright install chromium && python scripts/save_session.py`
2. Log in, press Enter, copy the printed text into secret `GUMROAD_STORAGE_STATE_B64`.
3. Settings -> Secrets and variables -> Actions -> **Variables**: `PUBLISH_MODE=gumroad`.
   Keep `PUBLISH_LIVE=false` so products are saved as drafts for your review.
Treat the secret like a password. Sessions expire; check the logs if runs start falling back to queue.

## Run locally
```
pip install -r requirements.txt
export GEMINI_API_KEY=your_key
python -m pipeline.main
```
Output goes to `output/<product>/` (PDF, cover.png, listing.md, spec.json); logs to `logs/run.log`.

## Reliability built in
Rate limiter for LLM calls, retry with backoff, provider fallback, quality gate (regenerates weak
output), per-source failure isolation, non-zero exit on total failure (GitHub emails you), history
file to avoid repeating niches.

## Selling directly (no marketplace needed)
Each run now also (1) finds public posts on Reddit/Hacker News where people ask for help your product
solves and writes a draft reply for each into `output/<product>/leads.md`, and (2) rebuilds a free
storefront page in `docs/index.html`.

**Set up the storefront (once):**
1. Repo -> Settings -> Pages -> Source: "Deploy from a branch", Branch: `main`, Folder: `/docs`.
   Your shop appears at `https://<username>.github.io/<repo>/`.
2. Create a payment link in an Indian-friendly free tool (Razorpay Payment Links, Instamojo, or a
   Payhip/Gumroad product link). Put it in Settings -> Variables as `BUY_LINK`, or per product in
   `state/links.json` as `{"product-slug": "https://..."}`.
3. Optional variables: `CONTACT_LINK` (e.g. `https://wa.me/91XXXXXXXXXX`), `SELLER_NAME`.

**Delivery:** Payhip/Gumroad links deliver the PDF automatically. A plain payment link does not: you
send the PDF yourself (WhatsApp/email) after you see the payment.

**Leads:** open `leads.md` daily, post the replies you like by hand, and follow each community's
self-promotion rules. The tool deliberately never posts or DMs for you; that gets accounts banned.
Never claim reviews or sales numbers you don't have.

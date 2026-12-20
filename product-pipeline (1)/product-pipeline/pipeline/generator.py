"""LLM calls (Gemini free tier first, Groq as fallback) -> niche + product spec."""
import json, re, requests
from . import config
from .utils import RateLimiter, get_logger, retry

log = get_logger("generator")
_limiter = RateLimiter(config.LLM_MIN_INTERVAL_SEC)


@retry(times=4, base=3.0)
def _gemini(prompt: str) -> str:
    url = (f"https://generativelanguage.googleapis.com/v1beta/models/"
           f"{config.GEMINI_MODEL}:generateContent")
    r = requests.post(url, params={"key": config.GEMINI_API_KEY}, timeout=90, json={
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.8, "responseMimeType": "application/json"}})
    r.raise_for_status()
    return r.json()["candidates"][0]["content"]["parts"][0]["text"]


@retry(times=4, base=3.0)
def _groq(prompt: str) -> str:
    r = requests.post("https://api.groq.com/openai/v1/chat/completions", timeout=90,
                      headers={"Authorization": f"Bearer {config.GROQ_API_KEY}"},
                      json={"model": config.GROQ_MODEL, "temperature": 0.8,
                            "response_format": {"type": "json_object"},
                            "messages": [{"role": "user", "content": prompt}]})
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"]


def llm_json(prompt: str) -> dict:
    providers = []
    if config.GEMINI_API_KEY: providers.append(("gemini", _gemini))
    if config.GROQ_API_KEY: providers.append(("groq", _groq))
    if not providers:
        raise RuntimeError("Set GEMINI_API_KEY and/or GROQ_API_KEY")
    last = None
    for name, fn in providers:
        try:
            _limiter.wait()
            text = re.sub(r"^```(?:json)?|```$", "", fn(prompt).strip(), flags=re.M).strip()
            return json.loads(text)
        except Exception as e:
            log.warning("%s failed: %s", name, e)
            last = e
    raise RuntimeError(f"All LLM providers failed: {last}")


def pick_niche(signals: list[str], history: list) -> dict:
    done = [h["niche"] for h in history][-30:]
    prompt = f"""You help a student sell digital products. From these public demand signals,
choose ONE specific, narrow niche for a digital product (printable planner, checklist pack,
prompt pack, or study guide) that is useful and not generic.
Signals: {json.dumps(signals)}
Already made (avoid repeats): {json.dumps(done)}
Return JSON: {{"niche": str, "product_type": str, "target_buyer": str, "why": str}}"""
    return llm_json(prompt)


def generate_product(niche: dict) -> dict:
    prompt = f"""Create a genuinely useful digital product for this niche: {json.dumps(niche)}.
Be specific and practical. No filler, no placeholder text, no invented statistics or claims.
Return JSON with exactly these keys:
{{"title": str (under 70 chars), "subtitle": str, "description": str (150-250 words, honest, benefit-focused),
 "tags": [5-8 short strings], "price_usd": number,
 "intro": str (2 short paragraphs),
 "sections": [{{"heading": str, "body": str, "items": [str, ...]}}]  (6-8 sections, 5-10 items each)}}"""
    for attempt in (1, 2):
        spec = llm_json(prompt)
        secs = spec.get("sections", [])
        if len(secs) >= 5 and all(len(s.get("items", [])) >= 4 for s in secs) and spec.get("title"):
            spec["price_usd"] = float(spec.get("price_usd") or config.PRICE_USD)
            return spec
        log.warning("Quality gate failed on attempt %d; regenerating", attempt)
    raise RuntimeError("Generated product failed quality gate twice")

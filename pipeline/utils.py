import json, logging, random, re, sys, time
from functools import wraps
from pathlib import Path
from . import config


def get_logger(name: str) -> logging.Logger:
    config.LOG_DIR.mkdir(exist_ok=True)
    logger = logging.getLogger(name)
    if logger.handlers:
        return logger
    logger.setLevel(logging.INFO)
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    for h in (logging.StreamHandler(sys.stdout),
              logging.FileHandler(config.LOG_DIR / "run.log", encoding="utf-8")):
        h.setFormatter(fmt)
        logger.addHandler(h)
    return logger


log = get_logger("utils")


class RateLimiter:
    """Guarantees a minimum gap between calls (keeps us inside free-tier limits)."""
    def __init__(self, min_interval: float):
        self.min_interval, self._last = min_interval, 0.0

    def wait(self):
        delay = self.min_interval - (time.monotonic() - self._last)
        if delay > 0:
            time.sleep(delay)
        self._last = time.monotonic()


def retry(times=3, base=2.0, exceptions=(Exception,)):
    """Exponential backoff with jitter."""
    def deco(fn):
        @wraps(fn)
        def wrapper(*a, **k):
            for attempt in range(1, times + 1):
                try:
                    return fn(*a, **k)
                except exceptions as e:
                    if attempt == times:
                        raise
                    delay = base ** attempt + random.random()
                    log.warning("%s failed (%s). Retry %d/%d in %.1fs",
                                fn.__name__, e, attempt, times - 1, delay)
                    time.sleep(delay)
        return wrapper
    return deco


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:60] or "product"


def load_history() -> list:
    try:
        return json.loads(Path(config.STATE_FILE).read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def save_history(history: list):
    Path(config.STATE_FILE).parent.mkdir(exist_ok=True)
    Path(config.STATE_FILE).write_text(json.dumps(history, indent=2))

"""Run LOCALLY once: log in to Gumroad in the opened browser (handles 2FA/captcha yourself),
then press Enter. Prints a base64 string to store as the GitHub secret GUMROAD_STORAGE_STATE_B64."""
import base64, json
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(headless=False)
    ctx = b.new_context()
    ctx.new_page().goto("https://gumroad.com/login")
    input("Log in fully, then press Enter here... ")
    state = ctx.storage_state()
    b.close()
print(base64.b64encode(json.dumps(state).encode()).decode())

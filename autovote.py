import json
import os
import time
from playwright.sync_api import sync_playwright

BOT_ID = "1443421128025575538"  # Replace with your target bot ID
VOTE_URL = f"https://top.gg/bot/{BOT_ID}/vote"


def clean_cookies(raw_cookies):
    """Normalize Cookie-Editor JSON to match Playwright's strict format."""
    same_site_map = {
        "strict": "Strict",
        "lax": "Lax",
        "none": "None",
        "no_restriction": "None",
    }
    cleaned = []
    for c in raw_cookies:
        cookie = {
            "name": c["name"],
            "value": c["value"],
            "domain": c["domain"],
            "path": c.get("path", "/"),
            "httpOnly": c.get("httpOnly", False),
            "secure": c.get("secure", False),
        }
        if "expirationDate" in c:
            cookie["expires"] = float(c["expirationDate"])

        raw_ss = str(c.get("sameSite", "")).lower()
        cookie["sameSite"] = same_site_map.get(raw_ss, "Lax")
        cleaned.append(cookie)
    return cleaned


def cast_vote():
    raw_json = os.environ.get("TOPGG_COOKIES")
    if not raw_json:
        raise ValueError("Missing TOPGG_COOKIES secret!")

    cookies = clean_cookies(json.loads(raw_json))

    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            args=["--disable-blink-features=AutomationControlled"],
        )
        context = browser.new_context()
        # Load cookies before navigating so the first request is authenticated
        context.add_cookies(cookies)

        page = context.new_page()
        print(f"Navigating to {VOTE_URL}...")
        page.goto(VOTE_URL, wait_until="domcontentloaded")

        vote_button = page.locator("button:has-text('Vote')")
        vote_button.wait_for(state="visible", timeout=30000)

        while vote_button.is_disabled():
            time.sleep(1)

        vote_button.click()
        print("Vote submitted!")
        time.sleep(5)
        browser.close()


if __name__ == "__main__":
    cast_vote()

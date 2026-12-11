import json
import os
import time
from patchright.sync_api import sync_playwright

BOT_ID = "408785106942164992"
VOTE_URL = f"https://top.gg/bot/{BOT_ID}/vote"


def clean_cookies(raw_cookies):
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


def handle_cloudflare(page):
    """Attempt to click the Cloudflare Turnstile checkbox if present."""
    for attempt in range(3):
        if "Just a moment" not in page.title():
            return True

        print(f"Cloudflare detected (attempt {attempt + 1}/3). Trying to solve...")
        time.sleep(5)

        for frame in page.frames:
            if "challenges.cloudflare.com" in frame.url:
                try:
                    box = frame.frame_element().bounding_box()
                    if box:
                        # Click near the left side of the widget where the checkbox sits
                        page.mouse.click(box["x"] + 30, box["y"] + box["height"] / 2)
                        print("Clicked Cloudflare checkbox.")
                        time.sleep(8)
                        break
                except Exception as e:
                    print(f"Checkbox click failed: {e}")

    return "Just a moment" not in page.title()


def cast_vote():
    raw_json = os.environ.get("TOPGG_COOKIES")
    if not raw_json:
        raise ValueError("Missing TOPGG_COOKIES secret!")

    cookies = clean_cookies(json.loads(raw_json))

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(viewport={"width": 1280, "height": 720})
        context.add_cookies(cookies)

        page = context.new_page()
        print(f"Navigating to {VOTE_URL}...")
        page.goto(VOTE_URL, wait_until="domcontentloaded")
        time.sleep(6)

        if "Just a moment" in page.title():
            handle_cloudflare(page)

        print("Current URL:", page.url)
        print("Page Title:", page.title())

        try:
            vote_button = page.locator("button", has_text="Vote").first
            vote_button.wait_for(state="visible", timeout=30000)

            while vote_button.is_disabled():
                print("Waiting for ad/cooldown timer...")
                time.sleep(2)

            vote_button.click()
            print("Vote submitted!")
            time.sleep(5)
        except Exception as e:
            page.screenshot(path="debug.png", full_page=True)
            print("Saved debug.png")
            raise e
        finally:
            browser.close()


if __name__ == "__main__":
    cast_vote()

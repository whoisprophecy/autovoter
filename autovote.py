import json
import os
import re
import time
import urllib.request
from datetime import datetime, timezone
from patchright.sync_api import sync_playwright

# Add as many bot IDs as you want here
BOT_IDS = [
    "1443421128025575538",  # Shisui
    "408785106942164992",  # OwO
]

COOLDOWN_PATTERN = re.compile(
    r"you can vote again|already voted|vote again in|you have already voted",
    re.IGNORECASE,
)


def send_webhook(bot_id, status, details, color):
    """Post a status embed to the Discord webhook."""
    webhook_url = os.environ.get("DISCORD_WEBHOOK_URL")
    if not webhook_url:
        print("DISCORD_WEBHOOK_URL not set; skipping webhook log.")
        return

    payload = {
        "embeds": [
            {
                "title": f"Top.gg AutoVoter — {status}",
                "description": details,
                "color": color,
                "fields": [
                    {"name": "Bot ID", "value": f"`{bot_id}`", "inline": True},
                    {
                        "name": "Vote Page",
                        "value": f"[Link](https://top.gg/bot/{bot_id}/vote)",
                        "inline": True,
                    },
                ],
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ]
    }

    req = urllib.request.Request(
        webhook_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "User-Agent": "TopGG-AutoVoter/1.0",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            if resp.status not in (200, 204):
                print(f"Webhook returned status {resp.status}")
    except Exception as e:
        print(f"Failed to send webhook: {e}")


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
                        page.mouse.click(box["x"] + 30, box["y"] + box["height"] / 2)
                        print("Clicked Cloudflare checkbox.")
                        time.sleep(8)
                        break
                except Exception as e:
                    print(f"Checkbox click failed: {e}")

    return "Just a moment" not in page.title()


def is_already_voted(page):
    """Check visible page text for any Top.gg cooldown / already-voted notice."""
    try:
        body_text = page.inner_text("body")
        return bool(COOLDOWN_PATTERN.search(body_text))
    except Exception:
        return False


def vote_for_bot(page, bot_id):
    vote_url = f"https://top.gg/bot/{bot_id}/vote"
    print(f"\n--- Checking bot {bot_id} ---")
    page.goto(vote_url, wait_until="domcontentloaded")
    time.sleep(8)

    if "Just a moment" in page.title():
        handle_cloudflare(page)
        time.sleep(4)

    print("Current URL:", page.url)
    print("Page Title:", page.title())

    # 1. Already voted / cooldown
    if is_already_voted(page):
        print(f"Bot {bot_id} is already voted (on 12-hour cooldown).")
        send_webhook(
            bot_id,
            "On Cooldown",
            "Already voted within the last 12 hours. Skipped cleanly.",
            0xF1C40F,  # Yellow
        )
        return

    try:
        vote_button = page.locator("button", has_text="Vote").first
        vote_button.wait_for(state="visible", timeout=20000)

        waited = 0
        while vote_button.is_disabled() and waited < 30:
            if is_already_voted(page):
                print(f"Bot {bot_id} is already voted.")
                send_webhook(
                    bot_id,
                    "On Cooldown",
                    "Already voted within the last 12 hours. Skipped cleanly.",
                    0xF1C40F,
                )
                return
            print("Waiting for ad/cooldown timer...")
            time.sleep(2)
            waited += 2

        if vote_button.is_disabled():
            print(f"Vote button stayed disabled for {bot_id}.")
            send_webhook(
                bot_id,
                "On Cooldown",
                "Vote button remained disabled (likely on cooldown).",
                0xF1C40F,
            )
            return

        vote_button.click()
        print(f"Vote submitted for {bot_id}!")
        time.sleep(5)
        send_webhook(
            bot_id,
            "Vote Submitted",
            f"Successfully clicked Vote on `{page.title()}`.",
            0x2ECC71,  # Green
        )
    except Exception as e:
        if is_already_voted(page):
            print(f"Bot {bot_id} is already voted.")
            send_webhook(
                bot_id,
                "On Cooldown",
                "Already voted within the last 12 hours. Skipped cleanly.",
                0xF1C40F,
            )
            return
        screenshot_name = f"debug_{bot_id}.png"
        page.screenshot(path=screenshot_name, full_page=True)
        print(f"Failed for {bot_id}: {e} (saved {screenshot_name})")
        send_webhook(
            bot_id,
            "Vote Failed",
            f"Error: `{str(e)[:300]}`\nPage Title: `{page.title()}`",
            0xE74C3C,  # Red
        )


def cast_all_votes():
    raw_json = os.environ.get("TOPGG_COOKIES")
    if not raw_json:
        raise ValueError("Missing TOPGG_COOKIES secret!")

    cookies = clean_cookies(json.loads(raw_json))

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        context = browser.new_context(viewport={"width": 1280, "height": 720})
        context.add_cookies(cookies)
        page = context.new_page()

        try:
            for bot_id in BOT_IDS:
                vote_for_bot(page, bot_id)
                time.sleep(3)
        finally:
            browser.close()


if __name__ == "__main__":
    cast_all_votes()

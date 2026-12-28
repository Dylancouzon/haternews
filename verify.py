import os
from playwright.sync_api import sync_playwright
import requests, html, re, os, json
from pathlib import Path
from datetime import datetime, timezone

base = os.getenv("HN_TEST_URL","http://127.0.0.1:8850")
out = Path(__file__).parent
items = [
    "Yet another JavaScript framework",
    "An AI browser",
    "Uber for dogs",
    "Microservices",
    "A vector database",
    "A smart fridge",
]
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    t = b.new_page(
        viewport={"width": 1440, "height": 920},
        permissions=["clipboard-read", "clipboard-write"],
    )
    errors = []
    t.set_default_timeout(5000)
    t.on("pageerror", lambda e: errors.append(str(e)))
    t.goto(base)
    assert not t.input_value("#pitch") and not t.locator("#desk").is_visible()
    t.evaluate("document.fonts.ready")
    t.screenshot(path=out / "Preview.jpg")
    for i, q in enumerate(items):
        t.fill("#pitch", q)
        with t.expect_response("**/api/pitch") as r:
            t.click("#go")
        h = r.value.json()["hits"][0]
        t.wait_for_selector(f'.byline a[href*="={h["id"]}#:~:text="]')
        original = requests.get(
            f"https://hacker-news.firebaseio.com/v0/item/{h['id']}.json", timeout=10
        ).json()
        assert original and not original.get("deleted") and not original.get("dead")
        assert h["quote"] in " ".join(
            html.unescape(re.sub("<[^>]*>", " ", original["text"])).split()
        )
        assert (
            datetime.fromtimestamp(original["time"], timezone.utc).date().isoformat()
            == h["date"]
        )
        print(i, h["id"], h["date"], h["quote"][:90], flush=True)
        if os.getenv("RENDER"):
            with t.expect_download() as download:
                t.locator(".byline button").nth(1).click()
            download.value.save_as(out / ("card" + str(i) + ".png"))
    t.click("#details")
    assert "Keywords alone" in t.inner_text("dialog")
    t.click("#close")
    t.locator(".byline button").first.click()
    t.wait_for_function(
        "document.querySelector('.byline button').textContent.includes('Copied')"
    )

    with t.expect_response("**/api/pitch") as r:
        t.select_option("#until", "2014")
    assert r.value.json()["year"] == 2014
    assert all(int(h["date"][:4]) <= 2014 for h in r.value.json()["hits"])
    t.fill("#pitch", "wibblewobble9235 snorkeloid234")
    t.click("#go")
    t.wait_for_selector("#output:not(:empty)")
    t.fill("#pitch", "smart fridge")
    t.press("#pitch", "Enter")
    t.wait_for_selector(".reply")
    for w in [320, 390, 768, 850, 1280, 1440]:
        t.set_viewport_size(dict(width=w, height=835))
        assert t.evaluate("document.body.scrollWidth") <= w, w
    assert not errors, errors
    print("All checks passed")

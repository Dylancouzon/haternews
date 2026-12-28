import os
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome")
    for w in (320, 360, 390, 412, 768, 850, 1440):
        t = b.new_page(
            viewport=dict(width=w, height=845), is_mobile=w < 900, has_touch=w < 900
        )
        errors = []
        queries = []
        t.on("pageerror", lambda e: errors.append(str(e)))
        t.on(
            "request",
            lambda req: queries.append(req.url) if "/api/pitch" in req.url else None,
        )
        t.set_default_timeout(6000)
        t.goto(os.getenv("HN_TEST_URL","http://127.0.0.1:8850"))
        t.evaluate("document.fonts.ready")
        assert not queries and not t.input_value("#pitch")
        assert t.locator("#pitch").get_attribute("placeholder") == "Uber for dogs"
        assert t.evaluate("document.documentElement.scrollWidth") <= w
        if w == 390:
            t.screenshot(path="Phone.jpg")
        if w == 1440:
            t.screenshot(path="Preview.jpg")
        t.click("#go")
        t.wait_for_selector(".reply")
        assert len(queries) == 1 and t.is_visible("#comments")
        assert t.evaluate("document.documentElement.scrollWidth") <= w
        if w == 390:
            t.screenshot(path="Result.jpg")
        assert t.locator(".byline a").first.get_attribute("href") == t.locator(
            ".source"
        ).first.get_attribute("href")
        for btn in ["about", "details"]:
            t.click("#" + btn)
            assert t.evaluate("modal.scrollWidth <= modal.clientWidth + 1"), (w, btn)
            t.click("#close")
        t.focus("#pitch")
        t.keyboard.type("AI meeting notes")
        assert t.input_value("#pitch") == "AI meeting notes"
        with t.expect_response("**/api/pitch") as r:
            t.press("#pitch", "Enter")
        t.wait_for_selector(".reply")
        assert r.value.ok and not errors, errors
        print(w, flush=True)
        t.close()

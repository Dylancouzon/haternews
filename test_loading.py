"""Exercise the mobile loading state offline, including a request that never returns."""

import unittest
from pathlib import Path
from playwright.sync_api import sync_playwright

WEB = Path(__file__).parent / "web"


class TestLoading(unittest.TestCase):
    def test_assets_and_retry(self):
        with sync_playwright() as p:
            browser = p.chromium.launch(channel="chrome")
            page = browser.new_page(
                viewport={"width": 393, "height": 600}, is_mobile=True, has_touch=True
            )
            page.set_default_timeout(3000)
            pitches = []

            def serve(route):
                path = route.request.url.split("https://demo.test/")[1]
                if path == "api/pitch":
                    pitches.append(route.request.post_data_json["text"])
                    if len(pitches) == 2:
                        return  # leave this request pending until the client aborts
                    hit = dict(id=42, quote="Example objection", date="2020-02-02")
                    return route.fulfill(json={"hits": [hit], "trace": {}, "ms": 1})
                if path in ("mona.ttf", "heckler.svg"):
                    return  # pending while the user searches
                file = WEB / (path or "index.html")
                if file.is_file():
                    return route.fulfill(path=file)
                route.abort()

            page.route("**/*", serve)
            page.goto("https://demo.test/", wait_until="domcontentloaded")
            page.click("#go")
            page.wait_for_selector(".reply")
            self.assertFalse(page.is_visible("#loading"))
            page.fill("#pitch", "A second idea")
            page.click("#go")
            retry = page.get_by_role("button", name="Try again")
            retry.wait_for(timeout=12000)
            self.assertTrue(page.is_enabled("#go"))
            retry.click()
            page.wait_for_selector(".reply")
            self.assertEqual(pitches, ["Uber for dogs", "A second idea", "A second idea"])
            self.assertFalse(page.is_visible("#loading"))
            browser.close()

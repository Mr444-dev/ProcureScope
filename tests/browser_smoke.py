"""Run with Playwright Chromium installed. Use the checked-in extract for deterministic CI."""

import csv
import json
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

root = Path(__file__).resolve().parents[1]
local = len(sys.argv) == 1
url = (root / "demo/index.html").as_uri() if local else sys.argv[1]
source = root / "demo/latest.json"
with sync_playwright() as pw:
    browser = pw.chromium.launch()
    for width in (320, 390, 768, 1024, 1440):
        page = browser.new_page(viewport={"width": width, "height": 920}, has_touch=width < 500)
        errors = []
        page.on("pageerror", lambda e, errors=errors: errors.append(str(e)))
        if local:
            page.route(
                "https://raw.githubusercontent.com/**",
                lambda route: route.fulfill(
                    path=source,
                    content_type="application/json",
                    headers={"Access-Control-Allow-Origin": "*"},
                ),
            )
        page.set_default_timeout(12000)
        page.goto(url)
        page.wait_for_function("document.querySelector('#total').textContent.length > 0")
        if local:
            data = json.loads(source.read_text(encoding="utf8"))
        else:
            data = page.request.get(page.locator("#raw").evaluate("a=>a.href")).json()
        assert int(page.inner_text("#total")) == len(data["rows"])
        for panel in ("overview", "quality", "market"):
            page.click(f'[data-panel="{panel}"]')
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), (
                panel,
                width,
            )
        page.click('#map button[title^="PL91"]')
        expected = {r["id"] for r in data["rows"] if "PL91" in r["regions"]}
        assert int(page.inner_text("#total")) == len(expected)
        if expected:
            with page.expect_download() as download:
                page.click("#export")
            with download.value.path().open(encoding="utf-8-sig", newline="") as file:
                assert {r["id"] for r in csv.DictReader(file)} == expected
            page.locator("article button").first.click()
            assert page.is_visible("#detail")
            page.keyboard.press("Escape")
        page.click("#reset")
        page.fill("#search", "nonexistent_term_77882")
        assert page.is_disabled("#export")
        page.select_option("#dataset", "archive")
        assert page.inner_text("#total") == "142"
        assert page.inner_text("#dates") == "91"
        page.click("#conflicts")
        assert page.inner_text("#total") == "4"
        assert not errors, errors
        print(width, len(expected), "mapped notices · CSV, dialog, archive OK")
        page.close()
    # Force network failure. The deployed copy must remain usable, even if stale.
    offline = browser.new_page()
    offline.route("**/api/procurescope/v1/snapshot", lambda route: route.abort())
    offline.route("https://raw.githubusercontent.com/**", lambda route: route.abort())
    offline.goto(url)
    offline.wait_for_function("document.querySelector('#total').textContent.length > 0")
    label = offline.inner_text("#period")
    if local:
        assert "Latest extract unavailable" in label
        assert offline.inner_text("#total") == "142"
    else:
        assert "Bundled copy" in label
    print("Network failure handled:", label)
    browser.close()

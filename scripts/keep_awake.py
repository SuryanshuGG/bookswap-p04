"""Opens the live BookSwap app in a real browser so Streamlit Community Cloud
counts a visit and doesn't put it to sleep (apps sleep after 12 hours with no
traffic). If it is already asleep, clicks the wake-up button.
Run every 4 hours by .github/workflows/keep-awake.yml."""

import sys

from playwright.sync_api import sync_playwright

APP_URL = "https://bookswap-p04-atuq2z9hmqnqmnc3rvgxzt.streamlit.app/"
WAKE_TEXT = "Yes, get this app back up!"


def main() -> int:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.goto(APP_URL, wait_until="domcontentloaded", timeout=120_000)
        page.wait_for_timeout(10_000)
        wake = page.get_by_role("button", name=WAKE_TEXT)
        if wake.count():
            print("App was asleep. Waking it up.")
            wake.first.click()
            page.wait_for_timeout(90_000)
        app = page.frame_locator("iframe[title='streamlitApp']").get_by_text("I already have an account")
        try:
            app.wait_for(timeout=120_000)
            print("App is awake: the BookSwap start screen loaded.")
            code = 0
        except Exception:
            print("App did not show the start screen in time.")
            code = 1
        browser.close()
        return code


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""
Capture the Chinese interface screenshots used by the vehicle service deck.

The deck is presented to a Chinese audience, so every picture in it must
show the Chinese interface. The demo accounts are switched to `zh` in the
database before the run, and the pages are captured with the same browser
flow as the UI verification script.

Usage:
    .venv-skill/bin/python docs/ppt/shoot_zh.py
"""

import os
import sys
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "docs", "ui-preview")

FRONTEND = os.environ.get("FRONTEND_URL", "http://localhost:33002")
ADMIN = os.environ.get("ADMIN_URL", "http://localhost:33001")
ADMIN_EMAIL = "admin@bookcars.ma"
ADMIN_PASSWORD = "B00kC4r5"
CUSTOMER_EMAIL = "dev-seed-customer@bookcars.ma"
CUSTOMER_PASSWORD = "B00kC4r5"

DESKTOP = {"width": 1440, "height": 900}


def login(page, url, email, password, storage_key):
    page.goto(f"{url}/sign-in", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1500)
    # The sign-in syncs the account language with the one held in the local
    # storage, so the Chinese interface has to be requested before signing in.
    page.evaluate(
        "key => { localStorage.setItem(key, 'zh'); localStorage.removeItem(key.replace('language', 'user')); }",
        storage_key,
    )
    page.fill("input[name='email']", email)
    page.fill("input[name='password']", password)
    page.click("button[type='submit']")
    page.wait_for_timeout(5000)


def capture(page, path, name, wait=5000, click=None):
    page.goto(f"{path}", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(wait)
    if click:
        try:
            page.click(click, timeout=8000)
            page.wait_for_timeout(3500)
        except Exception as exc:
            print(f"  ! click {click}: {str(exc)[:80]}")
    page.screenshot(path=os.path.join(OUT, name + ".webp"), type="jpeg", quality=88)
    body = page.inner_text("body")
    print(f"  {name}: 中文={'派车' in body or '用车' in body or '行程' in body or '司机' in body}")
    return body


def main():
    errors = []
    bid = os.environ.get("BOOKING_ID", "")
    loc = os.environ.get("LOCATION_ID", "")

    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome")

        # --- admin --------------------------------------------------------
        ctx = browser.new_context(viewport=DESKTOP)
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append("admin:" + str(e)))
        login(page, ADMIN, ADMIN_EMAIL, ADMIN_PASSWORD, "bc-be-language")

        print("后台：")
        capture(page, f"{ADMIN}/dispatch", "zh-dispatch-board", wait=6000)
        capture(page, f"{ADMIN}/drivers", "zh-driver-profiles", wait=6000)
        capture(page, f"{ADMIN}/", "zh-dashboard", wait=6000)
        capture(page, f"{ADMIN}/scheduler", "zh-scheduler", wait=6000)
        capture(page, f"{ADMIN}/booking-contract?b={bid}", "zh-contract", wait=5000)
        # The invoice panel sits at the bottom of the booking page, so it is
        # captured as an element to keep it readable in the deck.
        page.goto(f"{ADMIN}/update-booking?b={bid}", wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(6000)
        try:
            page.locator("section[aria-labelledby='invoice-title']").screenshot(
                path=os.path.join(OUT, "zh-invoice-admin.webp"), type="jpeg", quality=92)
            print("  zh-invoice-admin: 发票面板已截取")
        except Exception as exc:
            print(f"  ! invoice panel: {str(exc)[:80]}")
        ctx.close()

        # --- frontend -----------------------------------------------------
        ctx = browser.new_context(viewport=DESKTOP)
        page = ctx.new_page()
        page.on("pageerror", lambda e: errors.append("front:" + str(e)))
        login(page, FRONTEND, CUSTOMER_EMAIL, CUSTOMER_PASSWORD, "bc-fe-language")

        print("前台：")
        capture(page, f"{FRONTEND}/request-trip", "zh-request-charter", wait=6000)
        capture(page, f"{FRONTEND}/my-trips", "zh-my-trips", wait=6000)
        # The checkout is only reachable from a search result
        page.goto(f"{FRONTEND}/search?pickupLocation={loc}"
                "&from=2026-12-20T10:00:00.000Z&to=2026-12-22T10:00:00.000Z",
                wait_until="domcontentloaded", timeout=30000)
        page.wait_for_timeout(5000)
        try:
            page.click(".btn-book", timeout=8000)
            page.wait_for_timeout(5000)
        except Exception as exc:
            print(f"  ! book: {str(exc)[:80]}")
        page.screenshot(path=os.path.join(OUT, "zh-checkout.webp"), type="jpeg", quality=88)
        print("  zh-checkout: 中文=" + str("结账" in page.inner_text("body") or "确认" in page.inner_text("body")))
        ctx.close()

        browser.close()

    print(f"\npageerrors: {errors[:3] if errors else '无'}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())

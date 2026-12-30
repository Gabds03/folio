"""Run against a fresh seed with Playwright and Chromium installed."""
import os
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=os.getenv("CHROME"))
    page = browser.new_page()
    page.on("pageerror", lambda e: print(e))
    page.goto(os.getenv("BASE_URL","http://127.0.0.1:8000"))
    def login(name):
        page.get_by_label("Staff name").fill(name)
        page.get_by_label("Password").fill(name+"-demo")
        page.get_by_text("Sign in", exact=True).click()
        expect(page.get_by_text("Inventory", exact=True)).to_be_visible()

    login("clerk")
    page.get_by_label("Search").fill("PA-01")
    expect(page.locator("form")).to_have_count(1)
    page.get_by_label("Grid notebook quantity").fill("2")
    page.get_by_text("Order",exact=True).click()
    expect(page.locator("output")).to_contain_text("saved")
    expect(page.get_by_text("16 left")).to_be_visible()
    page.get_by_text("Sign out").click()
    page.set_viewport_size({"width":375,"height":800})
    login("manager")
    expect(page.locator("aside")).to_contain_text("$17.00")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    print(page.locator("aside").inner_text())
    browser.close()

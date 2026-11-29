"""Run against a launched stack. Install Playwright and Chromium first."""
import os
from playwright.sync_api import sync_playwright, expect

with sync_playwright() as playwright:
    browser = playwright.chromium.launch(
        executable_path=os.getenv("CHROME_PATH") or None, headless=True)
    page = browser.new_page()
    page.goto(os.getenv("DEMO_URL", "http://127.0.0.1:8189"))
    page.get_by_role("button", name="Find internships").click()
    expect(page.locator("select[name=education]:invalid")).to_have_count(1)
    page.get_by_label("Education").select_option("bachelor")
    page.get_by_label("Skills (comma-separated)").fill("Python, SQL")
    page.get_by_label("Target roles").fill("backend")
    page.get_by_label("Projects").fill("Built a Flask service.")
    page.get_by_label("Location", exact=True).fill("Shillong")
    page.get_by_label("Require this location").check()
    pending = []
    page.route("**/api/recommendations", lambda route: pending.append(route))
    page.get_by_role("button", name="Find internships").click()
    expect(page.get_by_role("button", name="Finding internships")).to_be_disabled()
    page.wait_for_timeout(100)
    with page.expect_response("**/api/recommendations") as response:
        pending.pop().continue_()
    page.unroute("**/api/recommendations")
    assert response.value.json()["ranker"] == "bm25"
    expect(page.get_by_role("heading", name="Backend Developer Intern")).to_be_visible()
    first = page.locator("article").first
    expect(first).to_contain_text("Matched skills python, sql, flask")
    expect(first).to_contain_text("Applications unavailable")
    page.get_by_text("Edit your profile").click()
    page.get_by_label("Location", exact=True).fill("Kochi")
    page.get_by_role("button", name="Find internships").click()
    expect(page.get_by_role("heading", name="No eligible listings")).to_be_visible()
    page.get_by_text("Edit your profile").click()
    page.route("**/api/recommendations", lambda route: route.fulfill(status=503, body=""))
    page.get_by_role("button", name="Find internships").click()
    expect(page.get_by_role("alert")).to_contain_text("unavailable")
    browser.close()
    print("Browser passed: validation, search, evidence, edit, empty and server error.")

"""Exercise the renewal preview and direct editing from a plan comparison."""
from playwright.sync_api import expect


def check_planner(page, base):
    original_viewport = page.viewport_size
    page.set_viewport_size({"width": 320, "height": 810})
    page.goto(base + "?field=Law&left=Ontario&right=Canada&year=2025%2F2026#tuition-plan")
    page.click("#plan-example")
    initial_link = page.url
    result = page.locator("#plan-result")
    expect(result).to_contain_text("$14,000")
    assert result.locator(".plan-coverage i").evaluate("bar=>bar.style.width") == "12.5%"
    result.locator("button").click()
    expect(page.locator("#plan-term")).to_have_value("renew")
    expect(result.locator("strong")).to_contain_text("$12,000")
    expect(result.locator("button")).to_be_focused()
    expect(page.locator("#plan-compare")).to_be_visible()
    page.click("#plan-compare summary")
    row = page.locator("#plan-compare tbody tr").nth(1)
    expect(row.locator("button").first).to_have_text("$6,000")
    row.locator("button").last.click()
    expect(page.locator("#plan-place")).to_have_value("Canada")
    quote = page.get_by_label("Year 2 tuition ($)")
    expect(quote).to_be_focused()
    quote.fill("7000")
    page.get_by_label("Year 2 extra grant ($)").fill("7500")
    expect(row.locator("button").last).to_have_text("$0")
    expect(row.locator("button").first).to_have_text("$6,000")
    expect(page.locator("#plan-rows")).to_contain_text("$500 excluded")
    expect(result).to_contain_text("$500 in awards above annual tuition")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    page.select_option("#plan-years", "1")
    expect(page.locator("#plan-compare")).to_be_hidden()
    page.select_option("#plan-years", "2")
    expect(quote).to_have_value("7000")
    quote.fill("bad")
    expect(page.locator("#plan-compare")).to_be_hidden()
    expect(quote).to_have_attribute("aria-invalid", "true")
    expect(page.locator("#plan-download")).to_be_hidden()
    quote.fill("8000")
    expect(row.locator("button").last).to_have_text("$500")
    assert page.url == initial_link
    # A change of student status must not reuse the other student's amounts.
    page.select_option("#student-status", "International")
    expect(page.locator("#plan-source")).to_contain_text("International")
    expect(quote).to_have_value("")
    page.fill("#plan-award", "4321")
    page.select_option("#student-status", "Domestic")
    expect(quote).to_have_value("8000")
    expect(page.locator("#plan-award")).to_have_value("")
    page.select_option("#student-status", "International")
    expect(page.locator("#plan-award")).to_have_value("4321")
    assert "4321" not in page.url
    page.set_viewport_size(original_viewport)

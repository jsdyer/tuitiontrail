"""Exercise the real tuition comparison and crawlable records in Chromium."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import tempfile
import threading

from playwright.sync_api import sync_playwright
from revenue_browser import check_revenue
from study_browser import check_study
from intl_browser import check_intl
from planner_browser import check_planner
from library_browser import check_library

ROOT = Path(__file__).resolve().parents[1]


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def main():
    data = json.loads((ROOT / "dist/data/edition.json").read_text())
    screenshots = ROOT / "browser-checks"
    screenshots.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as temp:
        (Path(temp) / "tuitiontrail").symlink_to(ROOT / "dist", target_is_directory=True)
        server = ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=temp))
        threading.Thread(target=server.serve_forever, daemon=True).start()
        home = f"http://127.0.0.1:{server.server_port}/tuitiontrail/"
        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.launch(executable_path=os.getenv("CHROMIUM_PATH"))
                errors = []
                page = browser.new_page(viewport={"width": 1280, "height": 960})
                page.route("**/assets/tool-metrics.js", lambda route: route.fulfill(body=""))
                page.on("pageerror", lambda error: errors.append(str(error)))
                page.goto(home)
                page.locator("#fees").wait_for()
                default = page.locator("#tuition-output").inner_text()
                assert "All fields of study" in default and "Canada" in default and "British Columbia" in default
                assert "$" in default
                page.screenshot(path=str(screenshots / "desktop.png"), full_page=True)
                fees = page.locator("#fees")
                # The bars compare the amounts from zero. The year controls use
                # the same shareable year and labels as the original picker.
                values = page.locator("#tuition-output .card strong").all_text_contents()
                amounts = [int(v.split()[0].replace("$", "").replace(",", "")) for v in values]
                widths = page.locator(".cost-scale i").evaluate_all(
                    "(bars) => bars.map(bar => parseFloat(bar.style.width))")
                assert len(widths) == len(amounts) == 2
                assert all(abs(w - 100 * n / max(amounts)) < .01 for w,n in zip(widths,amounts))
                assert page.locator("#later").is_disabled()
                year = fees.get_by_label("Academic year", exact=True)
                latest = year.input_value()
                page.locator("#earlier").click()
                assert year.input_value() != latest
                assert year.input_value() in page.locator("#tuition-output .context").inner_text()
                assert "year=" + year.input_value().replace("/", "%2F") in page.url
                page.locator("#later").click()
                assert year.input_value() == latest
                assert page.locator("#tuition-output").inner_text() == default
                fees.get_by_label("Field of study").select_option("Education")
                fees.get_by_label("First place").select_option("Ontario")
                fees.get_by_label("Academic year", exact=True).select_option("2019/2020")
                assert "2019/2020" in page.locator("#tuition-output").inner_text()
                page.locator("#income").get_by_label("Graduation year").select_option("2010")
                assert "10 years (2020)" in page.locator("#income-output").inner_text()
                page.reload()
                fees.wait_for()
                assert fees.get_by_label("Field of study").input_value() == "Education"
                assert fees.get_by_label("First place").input_value() == "Ontario"
                assert fees.get_by_label("Academic year", exact=True).input_value() == "2019/2020"
                page.get_by_text("See tuition history for these places", exact=True).click()
                assert page.locator("#fee-history th").count() > 8
                page.get_by_role("link", name="Ontario tuition history").click()
                assert page.locator("h1").inner_text() == "Education program tuition in Ontario"
                assert page.locator("tbody tr").count() > 10
                chart = page.locator("#tuition-bands")
                assert "2019/2020" in chart.locator(".band-year").inner_text()
                chosen_index = int(chart.get_by_role("slider", name="Academic year").input_value())
                prior_year = chart.get_attribute("data-years").split(",")[chosen_index - 1]
                chart.get_by_role("slider", name="Academic year").focus()
                page.keyboard.press("ArrowLeft")
                assert prior_year in chart.locator(".band-year").inner_text()
                assert "academic-year=" + prior_year.replace("/", "%2F") in page.url
                for anchor in page.locator('a[href$="#tuition-comparison"]').all():
                    assert "year=" + prior_year.replace("/", "%2F") in anchor.get_attribute("href")
                chart.get_by_role("link", name="Canada", exact=True).click()
                assert prior_year in page.locator(".band-year").inner_text()
                page.goto(home + "records/law/ontario/?academic-year=2026%2F2027")
                chart.get_by_role("slider", name="Academic year").wait_for()
                expected_fee = data["tuition"]["Law"]["Ontario"]["2026/2027"]
                assert f"${expected_fee:,}" in chart.locator(".current-place .band-amount").inner_text()
                expected_year = chart.locator(".band-year").inner_text()
                page.set_viewport_size({"width": 375, "height": 812})
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                page.screenshot(path=str(screenshots / "law-tuition-bands.png"), full_page=True)
                assert chart.locator(".band-year").inner_text() == expected_year
                page.locator(".fee-budget summary").click()
                duration = page.get_by_label("Years of study")
                output = page.locator(".fee-budget output")
                duration.fill("3")
                assert f"${3 * expected_fee:,}" in output.inner_text()
                assert "preliminary" in output.inner_text()
                chart.locator("[data-previous]").click()
                prior_fee = data["tuition"]["Law"]["Ontario"]["2025/2026"]
                assert f"${3 * prior_fee:,}" in output.inner_text()
                duration.fill("1.5")
                assert "whole number" in output.inner_text()
                page.get_by_role("link", name="Compare tuition by field in Ontario").click()
                assert page.locator(".fee-bars").get_by_text("Law", exact=True).is_visible()
                assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                for width in [390, 320]:
                    page.set_viewport_size({"width": width, "height": 844})
                    page.goto(home)
                    fees.wait_for()
                    assert fees.bounding_box()["y"] < 844
                    assert page.locator("#tuition-comparison + .national-trend").count() == 1
                    # Check a wider fallback font after the first paint, as on Linux runners.
                    alternate = page.add_style_tag(content="body,h1,h2 {font-family: DejaVu Sans, sans-serif; letter-spacing:.03em}")
                    page.evaluate("document.fonts.ready")
                    assert fees.bounding_box()["y"] < 844
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    alternate.evaluate("node => node.remove()")
                    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
                    fees.get_by_label("First place").select_option("Ontario")
                    assert "Ontario" in page.locator("#tuition-output").inner_text()
                    if width == 390:
                        page.screenshot(path=str(screenshots / "mobile.png"), full_page=True)
                page.set_viewport_size({"width": 1280, "height": 960})
                page.locator(".national > .national-trend").wait_for()
                assert page.locator(".national-trend").count() == 1
                offline = browser.new_context(java_script_enabled=False)
                static = offline.new_page()
                static.goto(home)
                assert static.locator("#tuition-output").inner_text() == default
                assert "$" in static.locator("#income-output").inner_text()
                assert static.locator(".fee-bars").get_by_text("Ontario", exact=True).is_visible()
                static.locator(".college summary").click()
                assert static.get_by_role("link", name="Find a college program on EduCanada").is_visible()
                static.get_by_role("link", name="British Columbia tuition history").click()
                assert static.locator("tbody tr").count() > 10
                assert static.locator(".current-place .band-amount").inner_text().startswith("$")
                assert static.locator(".band-controls").is_hidden()
                static.get_by_role("link", name="All records").click()
                static.get_by_role("link", name="Sources and interpretation").click()
                assert static.locator("h1").inner_text() == "How to read tuition and graduate income"
                page.goto(home)
                prior = page.locator(".national-trend li a").nth(-2)
                period = prior.locator("span").inner_text()
                prior.click()
                assert period in page.locator(".band-year").inner_text()
                for width in (320,1200):
                    page.set_viewport_size({"width":width,"height":850})
                    check_revenue(page,home)
                for width in (320,1200):
                    page.set_viewport_size({"width":width,"height":850})
                    page.goto(home)
                    page.get_by_role("link",name="How much more do international students pay?").click()
                    page.locator("#intl-controls").wait_for()
                    period = "2026/2027"
                    totals = "Total, field of study"
                    pairs = data["comparison"]
                    domestic, foreign = pairs["Undergraduate"][totals]["Canada"][period]
                    page.select_option("#year",period)
                    assert f"${foreign-domestic:,}" in page.inner_text("#intl-answer")
                    page.fill("#find-pair","Ontario law")
                    page.get_by_role("link",name="Ontario · Law",exact=True).click()
                    page.locator("#intl-controls").wait_for()
                    law = pairs["Undergraduate"]["Law"]["Ontario"][period][1]
                    assert f"${law:,}" in page.inner_text("#intl-answer")
                    assert page.input_value("#place")=="Ontario"
                    page.locator("#intl-history summary").click()
                    assert page.locator("#intl-history tbody tr").count()>10
                    page.select_option("#level","Graduate")
                    page.select_option("#field","Total, field of study")
                    page.select_option("#place","Canada")
                    page.reload()
                    page.locator("#intl-controls").wait_for()
                    domestic, foreign = pairs["Graduate"][totals]["Canada"][period]
                    assert f"${foreign-domestic:,}" in page.inner_text("#intl-answer")
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.evaluate("scrollTo(0,0)")
                    page.screenshot(path=str(screenshots / f"international-{width}.png"))
                for width in (320, 1200):
                    page.set_viewport_size({"width": width, "height": 850})
                    page.goto(home+"records/law/ontario/?academic-year=2026%2F2027")
                    page.locator(".fee-budget summary").click()
                    page.locator(".tuition-bands [data-previous]").click()
                    page.locator('.fee-budget a[href$="#tuition-plan"]').click()
                    page.locator("#plan-example").wait_for()
                    assert page.input_value("#plan-place") == "Ontario"
                    assert "2025/2026" in page.inner_text("#plan-source")
                    assert page.get_attribute("#plan-fee", "placeholder") == str(prior_fee)
                    original = page.inner_text("#tuition-output")
                    link = page.url
                    page.click("#plan-example")
                    assert "$14,000" in page.inner_text("#plan-result strong")
                    assert "$12,000" in page.inner_text("#plan-result p")
                    assert page.locator("#plan-rows span:last-child b").all_inner_texts() == ["$6,000", "$8,000"]
                    assert page.inner_text("#tuition-output") == original
                    assert f"${prior_fee:,}" in page.inner_text("#plan-source")
                    assert page.get_attribute("#plan-grocery", "href") == "https://coolcode.ca/priceatlas/?areas=ON&yearArea=ON#year-changes"
                    page.select_option("#plan-term","renew")
                    assert "$12,000" in page.inner_text("#plan-result strong")
                    page.get_by_label("Year 2 tuition ($)").fill("9000.25")
                    page.get_by_label("Year 2 extra grant ($)").fill("500")
                    assert "$12,500.25" in page.inner_text("#plan-result strong")
                    page.click("#plan-switch")
                    assert page.input_value("#plan-place") == "Canada"
                    assert not page.input_value("#plan-award")
                    page.fill("#plan-fee","7000")
                    assert "$1,499.75 less" in page.inner_text("#plan-difference")
                    with page.expect_download() as download:
                        page.click("#plan-download")
                    saved = download.value.path().read_text()
                    assert len(saved.splitlines()) == 5
                    assert '"6500.25"' in saved and '"7000.00"' in saved
                    page.click("#plan-switch")
                    assert "$12,500.25" in page.inner_text("#plan-result strong")
                    assert page.url == link
                    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
                    page.fill("#plan-award","-20")
                    assert "non-negative" in page.inner_text("#plan-result")
                    page.click("#plan-reset")
                    assert page.get_attribute("#plan-fee","placeholder") == str(prior_fee)
                    page.select_option("#plan-years","3")
                    assert f"${3*prior_fee:,}" in page.inner_text("#plan-result strong")
                    page.reload()
                    page.locator("#plan-example").wait_for()
                    assert not page.input_value("#plan-award")
                    assert "with your entries" not in page.inner_text("#plan-difference")
                static.goto(home+"records/international/")
                assert static.locator("#intl-list tbody tr").count()>5
                check_study(page,home,data)
                check_intl(page,home)
                check_planner(page,home)
                check_library(page,home)
                assert not errors, errors
                browser.close()
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    main()

"""Exercise Tuition Trail's international view, including local search and exports."""
import csv
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from playwright.sync_api import expect


def check_intl(page, base):
    viewport = page.viewport_size
    page.set_viewport_size({"width": 340, "height": 850})
    page.goto(base + "records/international/")
    expect(page.locator("#intl-slider")).to_be_visible()
    latest = page.locator("#year").input_value()
    page.locator("#intl-earlier").click()
    prior = page.locator("#year").input_value()
    assert prior < latest
    query = parse_qs(urlsplit(page.url).query)
    assert query["year"] == [prior]
    page.locator("#intl-slider").press("ArrowRight")
    expect(page.locator("#year")).to_have_value(latest)
    expect(page.locator("#intl-later")).to_be_disabled()
    expect(page.locator("#intl-copy")).to_be_visible()
    page.select_option("#field", "Law")
    page.select_option("#place", "Ontario")
    target = parse_qs(urlsplit(page.locator("#intl-two").get_attribute("href")).query)
    assert target["left"] == ["Ontario"] and target["status"] == ["International"]
    page.locator("#intl-history summary").click()
    with page.expect_download() as saved:
        page.click("#intl-year-csv")
    with Path(saved.value.path()).open(encoding="utf-8-sig") as data:
        rows = list(csv.DictReader(data))
    assert len(rows) == page.locator("#intl-history tbody tr").count()
    assert all(r["Place"] == "Ontario" and r["Field"] == "Law" for r in rows)
    page.click("#intl-fields")
    expect(page.locator("#intl-fields")).to_have_attribute("aria-pressed", "true")
    page.select_option("#intl-order", "foreign")
    page.fill("#find-pair", "nursing")
    assert "nursing" not in page.url.lower()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    with page.expect_download() as saved:
        page.click("#intl-csv")
    with Path(saved.value.path()).open(encoding="utf-8-sig") as data:
        results = list(csv.DictReader(data))
    amounts = [float(r["International CAD"]) for r in results
               if r["International CAD"] and r["International status"] in ("", "r", "p")]
    assert amounts and amounts == sorted(amounts)
    assert len(results) == page.locator("#intl-list tbody tr").count()
    assert all("nursing" in r["Field"].lower() for r in results)
    page.fill("#find-pair", "unmatched-example-no-results")
    expect(page.locator("#intl-csv")).to_be_disabled()
    page.click("#intl-places")
    expect(page.locator("#find-pair")).to_have_value("")
    page.set_viewport_size(viewport)

"""Check the directory against the published years, including links into the heatmap."""
from urllib.parse import urljoin
from playwright.sync_api import expect


def check_library(page, base):
    viewport = page.viewport_size
    page.set_viewport_size({"width":320, "height":840})
    index = base+"records/"
    page.goto(index)
    expect(page.locator("#record-finder")).to_be_visible()
    links = page.locator("#record-list a")
    expect(links.first).to_be_visible()
    assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    if page.locator("#record-more").is_visible():
        total = links.count()
        page.click("#record-more")
        assert links.count() > total
        expect(links.nth(total)).to_be_focused()
    page.fill("#record-query","nursing scotia")
    expect(links).to_have_count(1)
    page.select_option("#record-year","2019/2020")
    expect(links.first).to_contain_text("2019/2020")
    assert page.url == index
    page.goto(urljoin(index,page.locator("#record-share").get_attribute("href")))
    page.reload()
    expect(page.locator("#record-query")).to_have_value("nursing scotia")
    expect(links).to_have_count(1)
    links.first.click()
    expect(page.locator(".band-year")).to_contain_text("2019/2020")
    expect(page.locator(".record-value")).to_contain_text("Latest published average")
    page.goto(index)
    page.select_option("#record-place","Alberta")
    page.select_option("#record-field","Law")
    expect(links).to_have_count(1)
    page.fill("#record-query","missing-contradictory")
    expect(page.locator("#record-count")).to_contain_text("0 tuition histories")
    page.click("#record-clear")
    expect(links.first).to_be_visible()
    page.set_viewport_size({"width":1190, "height":850})
    page.select_option("#record-sort","high")
    page.select_option("#record-year","")
    expect(page.locator("#record-sort")).to_have_value("field")
    page.locator('#graduates a[href$="/education/"]').click()
    page.locator('#income-places a[href="#cohort-ontario"]').click()
    expect(page.locator("#cohort-ontario")).to_be_in_viewport()
    page.goto(base+"records/years/2019-2020/")
    page.locator("tbody a").first.click()
    expect(page.locator(".band-year")).to_contain_text("2019/2020")
    page.set_viewport_size(viewport)

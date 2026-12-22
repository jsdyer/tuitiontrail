from playwright.sync_api import expect
from pathlib import Path
import csv


def check_study(page, home, data):
    page.set_viewport_size({'width': 320, 'height': 830})
    page.goto(home + '?year=2026%2F2027&left=Canada&right=Ontario#tuition-comparison')
    expect(page.locator('#fees')).to_be_visible()
    page.select_option('#student-status', 'International')
    page.select_option('#study-level', 'Graduate')
    page.select_option('#fees [name=field]', 'Law')
    assert 'status=International' in page.url and 'level=Graduate' in page.url
    assert page.locator('#source-table').get_attribute('href').endswith('3710000601')
    page.click('#swap')
    expect(page.locator('#fees [name=left]')).to_have_value('Ontario')
    page.reload()
    expect(page.locator('#study-level')).to_have_value('Graduate')
    page.click('#show-places')
    expect(page.locator('#place-rows button').first).to_be_visible()
    page.locator('#place-rows button').filter(has_text='British Columbia').click()
    expect(page.locator('#fees [name=right]')).to_have_value('British Columbia')
    page.click('a[href="#changes"]')
    expect(page.locator('#trail-slider')).to_be_visible()
    old=page.input_value('#fee-year')
    page.press('#trail-slider','ArrowLeft')
    year=page.input_value('#fee-year')
    assert year!=old and year in page.locator('#trail-label').inner_text()
    with page.expect_download() as file:
        page.click('#export-fees')
    with Path(file.value.path()).open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    assert {r['Place'] for r in rows}=={'Ontario','British Columbia'}
    assert all(r['Student group']=='International graduate' for r in rows)
    assert all(r['Statistics Canada table'].endswith('3710000601') for r in rows)
    assert page.evaluate('document.documentElement.scrollWidth<=innerWidth')
    page.select_option('#fees [name=field]','Executive MBA')
    page.select_option('#study-level','Undergraduate')
    expect(page.locator('#fallback-note')).to_contain_text('field of study')
    assert page.input_value('#fees [name=field]')=='Total, field of study'
    assert page.input_value('#student-status')=='International'
    expect(page.locator('#intl-current')).to_be_visible()
    page.set_viewport_size({'width': 1280, 'height': 930})

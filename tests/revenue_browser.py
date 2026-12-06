import json
from playwright.sync_api import expect

def check_revenue(page,home):
    page.goto(home)
    page.get_by_role('link',name='Explore university revenue').click()
    expect(page.locator('#choices')).to_be_visible()
    data=json.loads(page.locator('#funds').text_content())['data']
    canada=data['Canada']['2024/2025']
    ontario=data['Ontario']['2024/2025']
    page.locator('#year').select_option('2024/2025')
    expect(page.locator('#awards')).to_have_text(f"${canada['awards']:,}")
    expect(page.locator('#gifts')).to_have_text(f"${canada['gifts']:,}")
    expect(page.locator('[data-key="fees"] b')).to_have_text(f"${100*canada['fees']/canada['total']:.2f}")
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
    page.locator('#loss').click()
    expect(page.locator('[data-key="investment"] .loss')).to_be_visible()
    expect(page.locator('[data-key="investment"] small')).to_have_text(f"−${abs(data['Canada']['2008/2009']['investment']):,}")
    page.locator('#area').select_option('Yukon')
    expect(page.locator('#message')).to_contain_text('unavailable')
    page.locator('#ontario').click()
    page.locator('#year').select_option('2024/2025')
    expect(page.locator('[data-key="fees"] b')).to_have_text(f"${100*ontario['fees']/ontario['total']:.2f}")
    page.locator('#places button').filter(has_text='Nova Scotia').click()
    page.goto(page.locator('#share').evaluate('a=>a.href'))
    page.reload()
    expect(page.locator('#mix')).to_have_text('Nova Scotia · 2024/2025')
    page.locator('#tuition').click()
    expect(page.locator('h1')).to_contain_text('Nova Scotia')
    page.locator('a[href*="university-revenue/?area="]').first.click()
    expect(page.locator('#area')).to_have_value('Nova Scotia')

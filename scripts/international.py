"""Accessible national starting view for the international tuition comparison."""
from html import escape
from refresh import ALL

ROUTE = 'records/international/'
TITLE = 'How much more do international students pay?'
DESCRIPTION = 'Compare Canadian and international tuition for the same place, field and academic year. Switch between undergraduate and graduate degrees.'


def latest(edition):
    national = edition['comparison']['Undergraduate'][ALL]['Canada']
    year = max(y for y,pair in national.items() if all(type(v) is int for v in pair))
    return year, national[year]


def teaser(edition):
    year,(dom,foreign) = latest(edition)
    flag = 'preliminary ' if year in edition['preliminary'] else ''
    return (f'In {year}, {flag}Canadian averages for undergraduate tuition are '
            f'${foreign:,} for international students and ${dom:,} for domestic students.')


def page(edition,show,comparable,table):
    year,_ = latest(edition)
    areas = edition['comparison']['Undergraduate'][ALL]
    rows = []
    for area,years in sorted(areas.items(),key=lambda x:(x[0]!='Canada',x[0])):
        pair = years.get(year,[None,None])
        a,b = map(comparable,pair)
        gap = '—' if None in (a,b) else show(b-a)
        ratio = '—' if not a or b is None else f'{b/a:.2f}×'
        rows.append((area,[show(pair[0]),show(pair[1]),gap,ratio]))
    flag = ' · preliminary' if year in edition['preliminary'] else ''
    fallback = table('Undergraduate · all fields · '+year+flag+' · annual CAD',
                     ['Place','Domestic','International','Difference','Ratio'],rows)
    links = []
    for n,label in [(45,'Both levels, all fields'),(3,'Domestic undergraduate'),(5,'International undergraduate'),
                    (4,'Domestic graduate'),(6,'International graduate')]:
        links.append(f'<li><a href="https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710{n:04}01">{label} · 37-10-{n:04}-01</a></li>')
    return f'''<section class="panel international" id="compare-status" aria-label="Tuition by student status">
<form id="intl-controls" hidden>
<label>Degree level<select id="level"><option>Undergraduate</option><option>Graduate</option></select></label>
<label>Field of study<select id="field"></select></label>
<label>Place of study<select id="place"></select></label>
<label>Academic year<select id="year"></select></label>
</form>
<div id="intl-error" role="status"></div>
<div class="intl-desk">
<div id="intl-answer" aria-live="polite"><p>{escape(teaser(edition))}</p></div>
<figure id="intl-chart" hidden>
<figcaption>Annual tuition in CAD</figcaption>
<div class="intl-key"><span>Domestic</span><span>International</span><small>Drag to change year</small></div>
<div class="intl-plot">
<div class="intl-axis" aria-hidden="true"><span id="intl-top"></span><span>$0</span></div>
<div id="intl-graph">
<svg id="intl-lines" aria-hidden="true" viewBox="0 0 500 120" preserveAspectRatio="none"></svg>
<input id="intl-slider" aria-label="Compare academic years" type="range" min="0" step="1">
<i class="intl-point" id="intl-domestic" aria-hidden="true"></i>
<i class="intl-point" id="intl-foreign" aria-hidden="true"></i>
<div class="intl-ticks" aria-hidden="true"><span id="intl-start"></span><span id="intl-end"></span></div>
</div>
</div>
<div class="intl-step">
<button type="button" id="intl-earlier" aria-label="Earlier academic year">←</button>
<label for="intl-slider" id="intl-selected"></label>
<button type="button" id="intl-later" aria-label="Later academic year">→</button>
</div>
</figure>
</div>
<div id="intl-actions" hidden>
<a href="#compare-regions">Explore places and fields ↓</a>
<a id="intl-two" href="../../#tuition-comparison">Compare two places</a>
<button id="intl-copy" type="button">Copy comparison link</button>
<input id="intl-copy-url" aria-label="Comparison link" type="text" readonly hidden>
</div>
<p class="note">Enrolment-weighted averages for full-time degree students can reflect different schools and programs. Check your institution’s rates. These amounts exclude compulsory fees, books, housing, financial aid and tax rebates. <a href="#intl-facts">About these figures</a></p>
<details id="intl-history" hidden><summary>See all years for this selection</summary>
<button id="intl-year-csv" type="button">Download history CSV</button>
<div class="intl-scroll"></div></details>
</section>
<section class="panel international" id="compare-regions" aria-labelledby="intl-browse">
<h2 id="intl-browse">Explore places and fields</h2>
<div id="intl-tools" hidden>
<div class="intl-scope" role="group" aria-label="Show tuition by">
<button type="button" id="intl-places">Places for this field</button>
<button type="button" id="intl-fields">Fields for this place</button>
</div>
<div class="intl-filter">
<label>Search all places and fields<input id="find-pair" type="search" placeholder="Try Ontario law" autocomplete="off"></label>
<label>Order by<select id="intl-order">
<option value="name">Name</option><option value="foreign">Lowest international tuition</option>
<option value="domestic">Lowest domestic tuition</option>
<option value="gap">Smallest difference</option><option value="high">Largest difference</option>
</select></label>
<button type="button" id="intl-csv">Download CSV</button>
</div>
<p id="pair-count" role="status"></p></div>
<div id="intl-list" class="intl-scroll">{fallback}</div>
<p class="note"><a href="#compare-status">Back to comparison ↑</a></p>
</section>
<section class="panel" id="intl-facts"><h2>What goes into the comparison?</h2>
<p>Statistics Canada publishes the all-field averages by degree level. For individual fields, we match the two series by level, field, place and year. The difference is international tuition minus domestic tuition. The ratio divides international tuition by domestic tuition. A gap between averages does not tell you the surcharge for a particular seat.</p>
<p>A dash means the data cannot support a comparison. The chart uses a common scale from zero for both groups and leaves gaps for missing or flagged observations. Annual amounts are in current Canadian dollars. Preliminary values can change.</p>
<p>Graduate fees can cover eight or twelve months. Since 2010/2011 the overall averages exclude regular and executive MBAs. Enrolment changes can affect comparisons over time.</p>
<h3>Statistics Canada tables</h3><ul>{''.join(links)}</ul>
<p>Search text stays in your browser. Your selection appears in the page address when you reload or share it. Downloaded CSV files contain the displayed records and source links.</p></section>
<script type="module" src="../../international.mjs?v=2"></script>'''

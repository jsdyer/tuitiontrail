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
    return f'''<section class="panel international">
<form id="intl-controls" hidden>
<label>Level<select id="level"><option>Undergraduate</option><option>Graduate</option></select></label>
<label>Field of study<select id="field"></select></label>
<label>Province or territory<select id="place"></select></label>
<label>Academic year<select id="year"></select></label>
</form>
<div id="intl-answer" aria-live="polite"><p>{escape(teaser(edition))}</p></div>
<p class="note">Annual averages in current Canadian dollars for full-time degree students, weighted by enrolment. The groups can attend different schools and programs. The difference between averages cannot tell you the surcharge for a particular seat.</p>
<p>Compulsory fees, books, housing, financial aid and tax rebates are outside these amounts. Check the institution for your own fee category.</p>
<p id="intl-error" role="status"></p>
<div id="intl-tools" hidden>
<label for="find-pair">Search places and fields in this year</label>
<input id="find-pair" type="search" placeholder="Try Ontario law or Alberta nursing" autocomplete="off">
<p id="pair-count" role="status"></p></div>
<div id="intl-list" class="intl-scroll">{fallback}</div>
<details id="intl-history" hidden><summary>See all years for this selection</summary><div class="intl-scroll"></div></details>
</section>
<section class="panel"><h2>What goes into the comparison?</h2>
<p>All-field averages come directly from the level table. For individual fields we match the two published series on level, place and year. International minus domestic gives the dollar difference. Dividing international by domestic gives the ratio. A dash means the figures cannot support that comparison.</p>
<p>Graduate fees can cover eight or twelve months. Since 2010/2011 the overall averages exclude regular and executive MBAs. Enrolment changes can affect comparisons over time. Preliminary values can change.</p>
<h3>Statistics Canada tables</h3><ul>{''.join(links)}</ul>
<p>Selections stay in your browser and appear in the shareable page address. Search text stays local.</p></section>
<script type="module" src="../../international.mjs"></script>'''

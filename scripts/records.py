"""Render fee histories and graduate cohort records from the saved source edition."""
from html import escape
import json
from pathlib import Path
import re
import unicodedata
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

import revenue
import international
from citation import citation
from refresh import has_number
from trend_chart import draw_trend

FEE_URL = "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710000301"
INCOME_URL = "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710028701"
ALL_FIELDS = "Total, field of study"
LICENCE = "https://www.statcan.gc.ca/en/reference/licence"


def slug(name):
    normalized = unicodedata.normalize("NFKD", name.casefold()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")


def link(href, text):
    return '<a href="'+escape(href,quote=True)+'">'+escape(text)+'</a>'


def number(value):
    return value[0] if isinstance(value, list) else value if type(value) is int else None


def show(value):
    n = number(value)
    if n is None:
        return {"x":"Suppressed", "...":"Not applicable", "F":"Too unreliable to publish"}.get(value,"Unavailable")
    return ("-$" if n < 0 else "$") + f"{abs(n):,}" + (f" ({escape(value[1])})" if isinstance(value,list) else "")


def table(caption, labels, rows):
    head="".join('<th scope="col">'+escape(label)+'</th>' for label in labels)
    out=[]
    for key, values in rows:
        out.append('<tr><th scope="row">'+escape(key)+'</th>'+''.join('<td>'+v+'</td>' for v in values)+'</tr>')
    return '<table><caption>'+escape(caption)+'</caption><thead><tr>'+head+'</tr></thead><tbody>'+''.join(out)+'</tbody></table>'


def listing(items):
    return '<ul class="records">'+''.join('<li>'+link(path,text)+'</li>' for path,text in items)+'</ul>'


def published(by_year):
    return any(has_number(v) for v in by_year.values())


def profile(name, region):
    return "records/"+slug(name)+"/"+slug(region)+"/"


def comparable_amount(cell):
    """Only compare unsuppressed amounts with ordinary or revision/preliminary flags."""
    if isinstance(cell, list) and cell[1] not in ("", "p", "r"):
        return None
    return number(cell)


def fee_label(cell, year, preliminary):
    flag = cell[1] if isinstance(cell, list) else ""
    amount = show(cell[0]) if flag in ("p", "r") else show(cell)
    if year in preliminary or flag == "p":
        return amount, " (preliminary)"
    return amount, " (revised)" if flag == "r" else ""


def national_gap(local, national):
    here, canada = comparable_amount(local), comparable_amount(national)
    if here is None or canada is None:
        return ""
    delta = here - canada
    if delta == 0:
        return " (equal to the local average)"
    return f' (local tuition was ${abs(delta):,} {"higher" if delta > 0 else "lower"})'


def annual_change(years, year, preliminary):
    start = int(year[:4])
    prior = f"{start - 1}/{start}"
    now = comparable_amount(years.get(year))
    before = comparable_amount(years.get(prior))
    if now is None or before is None:
        return ""
    difference = now - before
    amount, status = fee_label(years[prior], prior, preliminary)
    previous = f"{amount} in {prior}{status}"
    if difference == 0:
        return f" The average was also {previous}."
    direction = "up" if difference > 0 else "down"
    return f" That was {direction} ${abs(difference):,} from {previous}."


def tuition_bands(field, places, selected, year, preliminary, prefix):
    """Use a fixed dollar scale for one field across its complete published history."""
    years = sorted({y for values in places.values() for y in values})
    if not years or year not in years:
        return ""
    amounts = [number(v) for values in places.values() for v in values.values() if has_number(v)]
    if not amounts:
        return ""
    # Round class boundaries up to the next $500. Keep them fixed while scrubbing.
    step = max(500, ((max(amounts) + 2499) // 2500) * 500)
    chosen = years.index(year)
    rows = []
    for name in sorted(places, key=lambda name: (name != "Canada", name)):
        values = places[name]
        linked = (link(prefix + profile(field, name) + "#tuition-bands", name)
                  if name != selected and published(values) else escape(name))
        short = "current-place" if name == selected else ""
        cells = []
        for index, y in enumerate(years):
            value = values.get(y)
            amount = number(value)
            level = "no-fee" if amount is None else "level-" + str(min(4, amount // step))
            display = show(value)
            classes = level + (" chosen" if y == year else "")
            usable = comparable_amount(value)
            rate = f' data-rate="{usable}"' if usable is not None else ""
            status = fee_label(value, y, preliminary)[1]
            cells.append(f'<span class="band-cell {classes}" data-index="{index}" data-amount="{display}"{rate} data-status="{escape(status)}" '
                         f'title="{escape(name)} · {escape(y)} · {display}"></span>')
        rows.append(f'<div class="band-row {short}"><span class="band-place">{linked}</span>'
                    f'<span class="band-strip" aria-hidden="true">{"".join(cells)}</span>'
                    f'<span class="band-amount">{show(values.get(year))}</span></div>')
    field_label = "All fields" if field == ALL_FIELDS else field
    if field == "Other, field of study":
        field_label = "Other fields of study"
    ticks = []
    for level in range(5):
        low = f"${level * step:,}"
        high = f"${(level + 1) * step - 1:,}"
        label = f"{low}–{high}" if level < 4 else low + "+"
        ticks.append(f'<li><i class="level-{level}" aria-hidden="true"></i>{label}</li>')
    labels = "".join(ticks) + '<li><i class="no-fee" aria-hidden="true"></i>No published fee</li>'
    year_label = year + (" · preliminary" if year in preliminary else "")
    return (f'<section id="tuition-bands" class="tuition-bands" aria-labelledby="bands-heading" '
            f'data-years="{escape(",".join(years))}" data-preliminary="{escape(",".join(preliminary))}">'
            f'<h2 id="bands-heading">Tuition bands across Canada</h2><p class="band-context">{escape(field_label)}'
            ' · Full-time domestic undergraduates · Annual tuition in current CAD</p>'
            '<p>Follow one place across the years, or read down a column to compare places in the same academic year.</p>'
            f'<div class="band-readout"><strong class="band-year" aria-live="polite">{escape(year_label)}</strong>'
            '<div class="band-controls" hidden><button type="button" data-previous aria-label="Previous academic year">−</button>'
            f'<input type="range" min="0" max="{len(years)-1}" value="{chosen}" aria-label="Academic year" '
            f'aria-valuetext="{escape(year_label)}"><button type="button" data-next aria-label="Next academic year">+</button></div></div>'
            '<div class="band-axis" aria-hidden="true"><span>Place</span><span class="band-ends">'
            f'<span>{escape(years[0][:4])}</span><span>{escape(years[-1][:4])}</span></span><span>Annual fee</span></div>'
            f'{"".join(rows)}<ul class="band-legend" aria-label="Tuition colour scale">{labels}</ul>'
            + link(FEE_URL, "Statistics Canada table 37-10-0003-01") + '</section>')


def fee_bars(heading, series, preliminary):
    """Link each bar to the evidence for one common year, including flagged amounts."""
    year = max((y for _, _, values in series for y, v in values.items() if has_number(v)), default=None)
    if year is None:
        return ""
    rows = [(label, path, values[year]) for label, path, values in series if has_number(values.get(year))]
    scale = max(1, max(number(value) for _, _, value in rows))
    bars = []
    for label, path, value in sorted(rows, key=lambda row: (-number(row[2]), row[0])):
        width = 100 * number(value) / scale
        amount, status = fee_label(value, year, preliminary)
        if year in preliminary:
            status = ""
        bars.append(f'<li>{link(path, label)}<strong>{amount}{status}</strong>'
                    f'<span aria-hidden="true"><i style="width:{width:.3f}%"></i></span></li>')
    period = year + (" (preliminary)" if year in preliminary else "")
    return ('<section class="panel fee-bars"><h2>' + escape(heading) + '</h2>'
            + '<p>' + escape(period) + ' · Average annual tuition in CAD for full-time domestic undergraduates. '
            'Only published amounts for this year appear. Select a name for the full history.</p>'
            + '<ul>' + ''.join(bars) + '</ul><p class="note">'
            + link(FEE_URL, "Statistics Canada table 37-10-0003-01") + '</p></section>')


def budget(place, plan_url):
    return ('<details class="fee-budget" hidden><summary>Estimate tuition for several years</summary>'
            '<p>Choose how many years to budget for. This example holds the selected annual average in '
            + escape(place) + ' constant. Move the year slider below to change the starting fee.</p>'
            '<label>Years of study <input type="number" min="1" step="1" value="1" inputmode="numeric"></label>'
            '<output aria-live="polite"></output>'
            '<p class="note">Your institution sets the actual fees and program length. Allow separately for fee changes, '
            'compulsory charges, books and living costs. Financial aid can reduce what you pay.</p>'
            + link(plan_url, "Calculate tuition after grants for this year and place") + " · "
            + link(FEE_URL, "Check the annual rate at Statistics Canada") + '</details>')


def national_overview(edition):
    series = edition["tuition"].get(ALL_FIELDS, {}).get("Canada", {})
    year = max((y for y, value in series.items() if has_number(value)), default=None)
    if year is None:
        return "Compare annual tuition in Canada by province, field and academic year."
    amount, status = fee_label(series[year], year, edition["preliminary"])
    return (f"Average annual tuition in Canada was {amount} CAD for full-time domestic undergraduates "
            f"in {year}{status}." + annual_change(series, year, edition["preliminary"]))


def national_trend(edition):
    """Keep every displayed fee linked to its own year in the national record."""
    series = edition["tuition"].get(ALL_FIELDS, {}).get("Canada", {})
    years = sorted(y for y, value in series.items() if has_number(value))[-5:]
    if not years:
        return ""
    scale = max(1, max(number(series[y]) for y in years))
    rows = []
    for year in years:
        amount, status = fee_label(series[year], year, edition["preliminary"])
        url = "./" + profile(ALL_FIELDS, "Canada") + "?" + urlencode({"academic-year": year})
        width = 100 * number(series[year]) / scale
        rows.append(f'<li><a href="{escape(url)}"><span>{escape(year)}</span>'
                    f'<strong>{amount}{status}</strong>'
                    f'<i aria-hidden="true" style="width:{width:.3f}%"></i></a></li>')
    return ('<figure class="national-trend"><figcaption>Canadian degree tuition</figcaption>'
            '<p>Annual average in current CAD. '
            'Choose a year for the full record.</p><ol>' + ''.join(rows) + '</ol>'
            + link(FEE_URL, "Statistics Canada table 37-10-0003-01") + '</figure>')


def first_view(edition, settings):
    field = settings["field"]
    geos = edition["tuition"][field]
    left,right = settings["left"],settings["right"]
    years = sorted(set(geos[left])|set(geos[right]),reverse=True)
    year = years[0]
    places = (left,right)
    cards = "".join('<div class="card"><span>'+escape(g)+'</span><strong>'+show(geos[g].get(year))+'</strong></div>' for g in places)
    context = ("All fields of study" if field == ALL_FIELDS else field)+" · "+year+(" · preliminary" if year in edition["preliminary"] else "")+" · annual CAD"
    first,second = [number(geos[g].get(year)) for g in places]
    difference = "A comparison requires published figures for both places."
    if first is not None and second is not None:
        high = left if first>second else right
        difference = (high+" is "+show(abs(first-second))+" higher for the year.") if first!=second else "Both selections have the same published average."
    links = " · ".join(link("./"+profile(field,g),g+" tuition history") for g in places if published(geos[g]))
    fee_result='<p class="context">'+escape(context)+'</p><div class="cards">'+cards+'</div><p>'+escape(difference)+'</p><p class="result-links">'+links+'</p>'
    fee_history=table(field+" annual tuition in current CAD · (p) preliminary",["Academic year",left,right],[(y+(" (p)" if y in edition["preliminary"] else ""),[show(geos[g].get(y)) for g in places]) for y in years])
    group,place=settings["incomeField"],settings["incomePlace"]
    cohorts=edition["earnings"][group][place]
    cohort=max(cohorts)
    income=table(group+" · "+place+" · "+cohort+" cohort · "+edition["income_units"],["After graduation","Median income"],[(f"{n} years ({int(cohort)+n})",[show(cohorts[cohort].get(str(n)))]) for n in (2,5,10)])
    income+=link("./records/graduate-income/"+slug(group)+"/","Read the full "+group.lower()+" graduate record")
    shortcuts = [(field_name, place, label) for field_name, place, label in (
        ("Education", "Ontario", "Ontario education program tuition"),
        ("Law", "Canada", "Law school tuition across Canada"),
        (ALL_FIELDS, "Ontario", "Ontario undergraduate tuition across all fields"),
        (ALL_FIELDS, "Canada", "Canada tuition history"),
    ) if published(edition["tuition"].get(field_name, {}).get(place, {}))]
    home_links = " · ".join(link("./" + profile(field_name, place), label)
                            for field_name, place, label in shortcuts)
    regions = [(name, "./" + profile(ALL_FIELDS, name), values)
               for name, values in edition["tuition"].get(ALL_FIELDS, {}).items() if name != "Canada"]
    return {"REVENUE": revenue.teaser(edition), "NATIONAL_TREND": national_trend(edition),
            "PROVINCE_FEES": fee_bars("Average tuition across all fields by province and territory", regions, edition["preliminary"]),
            "HOME_LINKS": home_links, "FEE_RESULT":fee_result,"FEE_HISTORY":fee_history,"INCOME_RESULT":income,"CHECKED":"Sources checked "+escape(edition["checked_at"][:10])}


def directory_search(tuition, regions, years, batch):
    if type(batch) is not int or batch < 1:
        raise ValueError("directoryBatch must be a positive integer")
    fields = sorted(tuition, key=lambda f:(f != ALL_FIELDS, f))
    locations = sorted(regions, key=lambda p:(p != 'Canada', p))

    def options(values):
        return ''.join(f'<option value="{escape(v)}">{escape("All fields of study" if v == ALL_FIELDS else v)}</option>' for v in values)

    return f"""<section class="panel" id="record-finder" data-batch="{batch}" hidden aria-labelledby="finder-title">
      <div class="finder-top"><h2 id="finder-title">Find a tuition history</h2>
        <button type="button" id="record-clear">Reset filters</button></div>
      <div class="record-inputs">
        <label>Search<input type="search" placeholder="Try Ontario law" autocomplete="off" id="record-query"></label>
        <label>Field of study<select id="record-field"><option value="">Every field</option>{options(fields)}</select></label>
        <label>Place<select id="record-place"><option value="">All places</option>{options(locations)}</select></label>
        <label>Academic year<select id="record-year">{options(years)}<option value="">Latest for each record</option></select></label>
      </div>
      <div class="finder-info">
        <p class="note" id="record-context"></p>
        <a id="record-share" href="./">Link to results</a>
      </div>
      <div class="finder-top"><p id="record-count" role="status"></p>
        <label>Sort by<select id="record-sort"><option value="field">Field</option><option value="place">Place</option>
          <option value="low">Lowest tuition</option><option value="high">Highest tuition</option></select></label>
      </div>
      <div id="record-list"></div>
      <button type="button" id="record-more" hidden>Show more</button>
      <p class="note">Search stays in your browser. Links to results include your search and filters.</p>
    </section>"""


def record_heading(path, desc, feature):
    """Only the tuition history pages have a current amount next to their heading."""
    if path == "records/":
        label = "Records directory"
    elif path == revenue.ROUTE:
        label = "University revenue"
    elif path == international.ROUTE:
        label = "International tuition"
    elif path.startswith("records/graduate-income/"):
        label = "Graduate earnings"
    elif path == "records/sources/":
        label = "Sources and methods"
    else:
        label = "Domestic undergraduates"
    heading = f'<p class="record-kind">{escape(label)}</p>'
    if feature is None:
        return heading, '<p>'+escape(desc)+'</p>', ''
    amount, year, status, change = feature
    change = change.replace("That was", "The latest average was")
    summary = f'<p>Average annual tuition for full-time domestic undergraduates before financial aid.{escape(change)}</p>'
    value = (f'<div class="record-value"><span>Latest published average</span>'
             f'<strong>{amount} <small>CAD</small></strong><span>{escape(year+status)}</span></div>')
    return heading, summary, value


def write_records(stage, tool, edition, preview_profiles=()):
    paths = []
    base = "https://coolcode.ca"+tool["url"]
    checked=edition["checked_at"][:10]
    canonical_enabled=tool["source"]=="https://github.com/jsdyer/"+tool["id"] and tool["id"]!="coolcode-tool-template"

    def save(path, title, desc, body, image_alt=None, cited=False, search_title=None, feature=None):
        if path in paths:
            raise ValueError("Duplicate result path: "+path)
        paths.append(path)
        prefix="../"*path.count("/")
        head='<link rel="canonical" href="'+base+path+'">' if canonical_enabled else ''
        stats='<script defer src="/assets/tool-metrics.js" referrerpolicy="no-referrer"></script>' if canonical_enabled else ''
        if image_alt and canonical_enabled:
            head += (f'<meta property="og:url" content="{base}{path}">'
                     '<meta property="og:site_name" content="CoolCode.ca"><meta property="og:type" content="website">'
                     f'<meta property="og:image" content="{base}{path}tuition-history.png">'
                     '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
                     f'<meta property="og:image:alt" content="{escape(image_alt, quote=True)}">'
                     '<meta name="robots" content="max-image-preview:large">'
                     '<meta name="twitter:card" content="summary_large_image">')
        if 'id="tuition-bands"' in body:
            head += f'<script defer src="{prefix}tuition-bands.js"></script>'
        if cited:
            head += f'<script defer src="{prefix}citation.js"></script>'
        stamp = edition["revenue_checked_at"][:10] if path == revenue.ROUTE else checked
        css = f'<link rel="stylesheet" href="{prefix}campus.css?v=2"><link rel="stylesheet" href="{prefix}library.css">'
        page_class = "record-page"
        if path == international.ROUTE:
            page_class += " intl-view"
            css += f'<link rel="stylesheet" href="{prefix}international.css?v=2">'
        elif path == revenue.ROUTE:
            page_class += " revenue-view"
        elif path == "records/":
            page_class += " directory-view"
            head += f'<script type="module" src="{prefix}find-record.mjs"></script>'
        heading, intro, value = record_heading(path, desc, feature)
        doc=('<!doctype html><html lang="en-CA"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
             '<title>'+escape(search_title or title)+' · Tuition Trail</title><meta name="description" content="'+escape(desc,quote=True)+'">'+head+
             '<meta property="og:title" content="'+escape(title,quote=True)+'"><meta property="og:description" content="'+escape(desc,quote=True)+'">'
             '<meta name="referrer" content="no-referrer">'
             '<link rel="icon" type="image/svg+xml" href="'+prefix+'tuition.svg"><link rel="stylesheet" href="'+prefix+'style.css">'
             +css+stats+'</head><body class="'+page_class+'" data-no-coolcode-discovery data-tool-id="'+escape(tool["id"],quote=True)+'">'
             '<a class="skip" href="#main">Skip to record</a><header><nav class="wrap" aria-label="Tuition Trail">'
             '<span class="home-mark">'+link("https://coolcode.ca/","CoolCode.ca")+' <span aria-hidden="true">›</span></span> '
             '<a class="brand" href="'+prefix+'">Tuition Trail</a> '+link(prefix+"records/","All records")+'</nav></header>'
             '<main class="wrap" id="main"><div class="hero"><div>'+heading+'<h1>'+escape(title)+'</h1>'+intro+'</div>'+value+'</div>'+body+
             '<footer><p>Statistics Canada · Source files checked '+stamp+' · '+link(LICENCE,"Open Licence")+' · '+link("https://coolcode.ca/wagewindow/","Wage Window")+'</p></footer></main></body></html>')
        target=stage/path/"index.html";target.parent.mkdir(parents=True,exist_ok=True);target.write_text(doc)

    def revenue_link(place):
        if place not in edition["revenue"]:
            return ""
        return '<p>' + link("../../../" + revenue.ROUTE + "?" + urlencode({"area":place}),
                            "Where do universities in " + place + " get their money?") + '</p>'

    tuition=edition["tuition"]
    prelim=edition["preliminary"]
    tuition_notes=('<p class="note">Published averages are weighted by enrolment. Each year uses current Canadian dollars. '
                   'The mix of enrolled programs and students can change over time. Financial aid and tax rebates are excluded. '
                   +link(FEE_URL,"Statistics Canada table 37-10-0003-01")+'</p>')
    regions = {}
    field_links=[]
    for field,places in tuition.items():
        available={g:ys for g,ys in places.items() if published(ys)}
        fp="records/"+slug(field)+"/";field_links.append(("./"+slug(field)+"/",field))
        field_rows=[]
        for place,years in available.items():
            last=max(y for y,n in years.items() if has_number(n))
            current, pr = fee_label(years[last], last, prelim)
            p=profile(field,place)
            regions.setdefault(place,[]).append((field,p,current,last))
            if field == ALL_FIELDS:
                title = f"Average undergraduate tuition in {place}"
            elif field == "Law":
                title = f"Annual law school tuition in {place}"
            elif field == "Other, field of study":
                title = f"Tuition fees for other fields of study in {place}"
            elif field == "Medicine":
                title = f"Medical school tuition in {place}"
            elif field == "Education":
                title = f"Education program tuition in {place}"
            else:
                title = f"{field} undergraduate tuition in {place}"
            students = ("domestic undergraduates across all fields" if field == ALL_FIELDS
                        else "domestic undergraduates studying " + field.lower())
            if field == "Other, field of study":
                students = "domestic undergraduates in the other fields of study category"
            desc = (f"Annual tuition averaged {current} CAD in {place} in {last}{pr} for full-time {students}." + annual_change(years, last, prelim))
            comparison = []
            if place != "Canada":
                country = places.get("Canada", {}).get(last)
                if has_number(country):
                    comparison.append(link("../../../" + profile(field, "Canada"), "Canada average")
                                      + (" across all fields was " if field == ALL_FIELDS else " for the same field was ")
                                      + show(country) + national_gap(years[last], country))
            if field != ALL_FIELDS:
                overall = tuition.get(ALL_FIELDS, {}).get(place, {}).get(last)
                if has_number(overall):
                    comparison.append(link("../../../" + profile(ALL_FIELDS, place), place + " average")
                                      + " across all fields was " + show(overall))
            context = ('<p class="benchmarks">' + ' · '.join(comparison) + ' (annual CAD, '
                       + escape(last) + ').</p>') if comparison else ""
            compare = urlencode({"field":field,"left":place,"right":"Canada" if place!="Canada" else "Nova Scotia","year":last})
            quoted = (desc + " Statistics Canada, weighted average annual tuition in current Canadian dollars, "
                      + "table 37-10-0003-01. " + FEE_URL + " · Tuition Trail, CoolCode.ca: " + base + p)
            note = citation(quoted, "tuition")
            figure, image_alt = "", None
            if [field, place] in preview_profiles:
                points = {int(y[:4]): comparable_amount(value) for y, value in years.items()
                          if comparable_amount(value) is not None}
                if len(points) >= 2 and int(last[:4]) == max(points):
                    draw_trend(stage / p / "tuition-history.png", field, place, points, pr)
                    first_year = min(points)
                    image_alt = (f"Annual tuition for {students} in {place}, from {first_year}/{first_year+1} "
                                 f"to {last}. Latest average {current} CAD{pr}.")
                    figure = ('<figure class="record-figure"><img src="tuition-history.png" width="1200" height="630" '
                              f'alt="{escape(image_alt, quote=True)}"><figcaption>Enrolment-weighted annual tuition in current '
                              f'Canadian dollars. {link(FEE_URL, "Statistics Canada table 37-10-0003-01")}.</figcaption></figure>')
            population = ""
            if field == "Veterinary medicine" and place == "Prince Edward Island":
                title = "Veterinary school tuition in Prince Edward Island"
                population = (
                    '<aside class="seat-note"><h2>What would you pay at UPEI?</h2>'
                    '<p>Atlantic Veterinary College has subsidized and unsubsidized DVM seats. '
                    'Canadian applicants can also enter through the unsubsidized route. '
                    'Check your seat type before using the provincial average in a budget.</p>'
                    '<p>' + link("https://calendar.upei.ca/current/chapter/tuition-and-fees-2/",
                                "UPEI tuition and fees by seat type") + ' · '
                    + link("https://www.upei.ca/programs/doctor-veterinary-medicine/understanding-the-admissions-process",
                           "DVM admission routes") + '</p>'
                    '<p>Look under Veterinary Medicine Programs in the university calendar for annual tuition and additional fees. '
                    'The comparison and budget below use Statistics Canada averages.</p></aside>')
            elif field == "Law":
                population = ('<p>Budget for one academic year of undergraduate law tuition. A full law degree budget '
                              'also depends on program length, future fees, books, compulsory fees and living costs.</p>')
            elif field == "Other, field of study":
                population = ('<p>Statistics Canada reports this category as “Other, field of study”. '
                              + link("../../../" + profile(ALL_FIELDS, place), "See the average for all fields in " + place)
                              + '.</p>') if published(tuition.get(ALL_FIELDS, {}).get(place, {})) else ""
            bands = tuition_bands(field, places, place, last, prelim, "../../../")
            fields_link = '<p>' + link("../../places/"+slug(place)+"/", "Compare tuition by field in "+place) + '</p>'
            comparison_url = "../../../?" + compare + "#tuition-comparison"
            foreign_url = "../../../"+international.ROUTE+"?"+urlencode({"field":field.strip(),"place":place,"year":last})
            actions = ('<div class="record-actions">' + link(comparison_url, "Compare two places")
                       + link(foreign_url, "Compare international tuition")
                       + link("#tuition-bands", "Compare provinces by year")
                       + link("#annual-history", "See fees by year") + '</div>')
            body=(population+context+actions+fields_link+budget(place, "../../../?"+compare+"#tuition-plan")+bands+note+'<section class="panel" id="annual-history"><h2>Annual tuition history</h2><p>'+link(comparison_url,"Open this comparison")+' · '+link("../","Compare places for "+field.lower())+'</p>'
                  +figure+table("Weighted tuition fees in current CAD",["Academic year","Average tuition"],[(y+(" (preliminary)" if y in prelim else ""),[show(years[y])]) for y in sorted(years,reverse=True)])
                  +tuition_notes+revenue_link(place)+'<p>'+link("../../places/"+slug(place)+"/","Other fields in "+place)+'</p></section>')
            if field == "Nursing" and place in ("Nova Scotia", "British Columbia"):
                field_note = "https://coolcode.ca/field-notes/nursing-tuition-and-rent-in-nova-scotia-and-bc/"
                body += '<p>' + link(field_note, "Compare nursing tuition and rent for an eight-month student budget") + '</p>'
            save(p,title,desc,body,image_alt,cited=True,search_title=f"{title} ({last})",
                 feature=(current,last,pr,annual_change(years,last,prelim)))
            field_rows.append((place,[current,escape(last+pr),link("./"+slug(place)+"/","History")]))
        title=field+" undergraduate tuition by place"
        desc=f"Compare published Canadian undergraduate tuition for {field.lower()} in {len(available)} geographic areas. Each row identifies the most recent year with an amount."
        latest = max((y for ys in available.values() for y, value in ys.items() if has_number(value)), default=None)
        bands = tuition_bands(field, places, None, latest, prelim, "../../")
        if field == ALL_FIELDS:
            title = "Average undergraduate tuition by province and territory"
            desc = national_overview(edition)
        if field == "Law":
            title = "Annual law school tuition in Canada by province"
            national = places.get("Canada", {}).get(latest)
            if has_number(national):
                amount, status = fee_label(national, latest, prelim)
                desc = (f"Full-time domestic undergraduates in law averaged {amount} CAD in tuition in "
                        f"{latest}{status}. Compare annual law school fees across provinces.")
        save(fp,title,desc,bands+'<section class="panel">'+table("Latest published average in current CAD",["Place","Tuition","Academic year","Series"],field_rows)+tuition_notes+'</section>')

    for place,records in regions.items():
        rows=[(field,[amount,escape(year+(" (p)" if year in prelim else "")),link("../../../"+path,"History")]) for field,path,amount,year in records]
        fields = [(field, "../../../"+path, tuition[field][place])
                  for field, path, _, _ in records if field != ALL_FIELDS]
        bars = fee_bars("Compare fields in the same academic year", fields, prelim)
        overview = tuition.get(ALL_FIELDS, {}).get(place, {})
        latest = max((y for y, v in overview.items() if has_number(v)), default=None)
        desc = "Compare annual undergraduate tuition by field and follow each fee over time."
        if latest:
            amount, status = fee_label(overview[latest], latest, prelim)
            desc = (f"Across all fields in {place}, full-time domestic undergraduates averaged {amount} CAD "
                    f"in {latest}{status}. " + desc)
        save("records/places/"+slug(place)+"/","Undergraduate tuition by field in "+place, desc,
             revenue_link(place)+bars+'<section class="panel">'+table("Latest available average · current CAD · (p) preliminary",["Field","Tuition","Year","Series"],rows)+tuition_notes+'</section>')

    years = sorted({y for places in tuition.values() for series in places.values() for y in series}, reverse=True)
    year_links = []
    for year in years:
        year_slug = slug(year)
        at_year = "?" + urlencode({"academic-year":year}) + "#tuition-bands"
        year_links.append(("./years/" + year_slug + "/", year))
        by_field = []
        by_place = []
        for field, places in tuition.items():
            national = places.get("Canada", {})
            if has_number(national.get(year)):
                by_field.append((field, [show(national[year]), link("../../../" + profile(field, "Canada") + at_year, "History")]))
        aggregate = ALL_FIELDS
        for place, series in tuition.get(aggregate, {}).items():
            if has_number(series.get(year)):
                by_place.append((place, [show(series[year]), link("../../../" + profile(aggregate, place) + at_year, "History")]))
        desc = f"Compare Canada's undergraduate tuition averages for {year} by field of study, then see the all-field average in each place with a published amount."
        if year in prelim:
            desc += " These estimates are preliminary."
        body = ('<section class="panel"><h2>Fields across Canada</h2>'
                + table("Domestic undergraduate tuition in current CAD", ["Field", "Average", "Series"], by_field)
                + '</section><section class="panel"><h2>All fields by place</h2>'
                + table("Domestic undergraduate tuition in current CAD", ["Place", "Average", "Series"], by_place)
                + tuition_notes + '</section>')
        save("records/years/" + year_slug + "/", "Canadian undergraduate tuition in " + year, desc, body)

    source_body = ('<section class="panel"><h2>Tuition before financial aid</h2>'
                   '<p>Statistics Canada publishes annual tuition for Canadian undergraduate students. '
                   'The averages reflect each program’s share of enrolment. A place with a larger share of students in higher-fee programs can have a higher all-field average. '
                   'The published amount excludes financial assistance and tax rebates. Housing, books and other living costs need a separate budget.</p>'
                   '<p>Annual fees use current Canadian dollars. The number of dollars in two academic years can differ with both tuition and purchasing power. '
                   'Preliminary values may change. “Unavailable” identifies an unpublished cell in the source. '
                   'Provinces can charge different rates based on student residency. Compare published averages with the institution’s fee schedule for your circumstances.</p>'
                   '<p>' + link(FEE_URL, "Canadian undergraduate tuition fees by field of study, table 37-10-0003-01") + '</p></section>'
                   '<section class="panel"><h2>Employment income after graduation</h2>'
                   '<p>The median is the middle of the earnings distribution among the covered graduates, including zero earnings and net self-employment income. '
                   'Places identify where graduates studied. The measures are for Canadian undergraduate degree graduates aged 15–64 and use '
                   + escape(edition["income_units"]) + '. The follow-up covers the same cohort at two, five and ten years. '
                   'It excludes graduates who returned to full-time studies or lacked income information during the ten-year period. '
                   'A suppressed cell is withheld from publication.</p><p>Graduate fields are broader than some tuition fields. '
                   'For example, the health group covers multiple programs, including nursing. Statistics Canada classifies medicine, dentistry, veterinary medicine, optometry, pharmacy and law as professional degrees outside this graduate cohort. Tuition and earnings refer to different populations and times. '
                   'A direct estimate of payback for a current student would require individual fee, financing, living cost and earnings information.</p><p>'
                   + link(INCOME_URL, "Graduate employment income by field of study, table 37-10-0287-01") + '</p></section>'
                   '<section class="panel"><h2>International tuition</h2><p>Compare enrolment-weighted domestic and international averages for undergraduate and graduate students. The '
                   + link("../international/", "comparison and its five Statistics Canada tables") + ' explain coverage and exclusions.</p></section>'
                   '<section class="panel"><h2>Source checks and reuse</h2><p>The scheduled monthly check downloads seven public tables. '
                   'The saved edition changes only after it passes validation. The latest check was ' + checked + '. The academic or graduation year identifies the period measured.</p>'
                   '<p>' + link("../../data/edition.json", "Download the saved data (JSON)") + ' · ' + link(LICENCE, "Statistics Canada Open Licence") + '</p></section>')
    save("records/sources/", "How to read tuition and graduate income",
         "Find the source tables, definitions, selection criteria and update schedule for Tuition Trail.", source_body)

    income_links=[]
    for group, places in edition["earnings"].items():
        path="records/graduate-income/"+slug(group)+"/"
        income_links.append(("./graduate-income/"+slug(group)+"/",group))
        title=group+" graduate employment income"
        desc=f"Explore the median employment income of earlier Canadian undergraduate degree cohorts in {group.lower()} at two, five and ten years after graduation."
        body='<section class="panel"><h2>Income after graduation</h2><p>'+link("../../../?"+urlencode({"incomeField":group})+"#graduate-income","Choose a place and cohort")+'</p>'
        body+='<p>Figures use '+escape(edition["income_units"])+'. Places identify where graduates studied. The group excludes graduates missing income information or returning to full-time studies during the ten-year follow-up. Figures include self-employment and reported zero earnings. '+link(INCOME_URL,"Statistics Canada table 37-10-0287-01")+'</p>'
        available = [(place, years) for place, years in places.items() if any(published(p) for p in years.values())]
        available.sort(key=lambda pair: (pair[0] != "Canada", pair[0]))
        body += '<div id="income-places" class="record-shortcuts">' + ''.join(
            link("#cohort-"+slug(place),place) for place,_ in available) + '</div>'
        for place,years in available:
            body += '<section class="cohort" id="cohort-'+slug(place)+'"><div><h3>'+escape(place)+'</h3>'+link("#income-places","Jump to another place")+'</div>'
            body+=table(place+" · Canadian undergraduate degree graduates aged 15–64",["Graduation year","+2 years","+5 years","+10 years"],[(year,[show(years[year].get(str(n))) for n in (2,5,10)]) for year in sorted(years,reverse=True)])
            body += '</section>'
        save(path,title,desc,body+'</section>')
    directory='<section class="panel" id="fields"><h2>Tuition by field of study</h2>'+listing(field_links)+'</section><section class="panel" id="locations"><h2>Tuition by place</h2>'+listing([("./places/"+slug(g)+"/",g) for g in sorted(regions)])+'</section><section class="panel" id="graduates"><h2>Graduate earnings by broad field</h2>'+listing(income_links)+'</section>'
    directory += '<section class="panel" id="academic-years"><h2>Tuition by academic year</h2>' + listing(year_links) + '</section>'
    tuition_links = {place: "../records/places/"+slug(place)+"/" for place in regions}
    save(international.ROUTE,international.TITLE,international.DESCRIPTION,
         international.page(edition,show,comparable_amount,table))
    save(revenue.ROUTE, revenue.TITLE, revenue.DESCRIPTION, revenue.page(edition, tuition_links))
    index = [("#fields","Fields"),("#locations","Places"),("#academic-years","Years"),("#graduates","Earnings"),
             ("./international/","International tuition"),("../"+revenue.ROUTE,"University revenue"),
             ("./sources/","Sources and interpretation")]
    shortcuts = '<div class="record-shortcuts">' + ''.join(link(path,label) for path,label in index) + '</div>'
    config = stage / "settings.json"
    batch = json.loads(config.read_text()).get("directoryBatch", 8) if config.is_file() else 8
    directory = shortcuts + directory_search(tuition,regions,[year for _,year in year_links],batch) + directory
    save("records/","Tuition histories and graduate earnings",
         f"Explore {len(tuition)} domestic tuition fields across {len(regions)} places and ten years of earnings for {len(income_links)} graduate fields.",
         directory, search_title="Canadian tuition histories and graduate income cohorts")
    site=ET.Element("urlset",xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for path in sorted(paths):
        ET.SubElement(ET.SubElement(site,"url"),"loc").text=base+path
    if canonical_enabled:
        (stage/"sitemap.xml").write_bytes(ET.tostring(site,encoding="utf-8",xml_declaration=True))
    vals=sum(has_number(n) for g in tuition.values() for ys in g.values() for n in ys.values())
    status={"revenue_checked_at":edition["revenue_checked_at"],"revenue_areas":len(edition["revenue"]),"checked_at":edition["checked_at"],"tuition_values":vals,"tuition_fields":len(tuition),"tuition_places":len(regions),"graduate_fields":len(income_links),"sitemap_urls":len(paths)}
    status["international_pairs"] = sum(all(comparable_amount(n) is not None for n in pair)
        for fields in edition["comparison"].values() for places in fields.values()
        for years in places.values() for pair in years.values())
    (stage/"data/status.json").write_text(json.dumps(status,indent=2)+"\n")
    return status

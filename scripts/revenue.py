"""University totals in current dollars. Serve the national example without scripting."""
from html import escape
import json
from refresh import SOURCES

ROUTE = "university-revenue/"
TITLE = "Where do Canadian universities get their money?"
DESCRIPTION = ("Break down every $100 of university revenue by province and year. "
               "Compare tuition with public funding, investments and the grants and donations businesses provide.")
SOURCE = "https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710002601"
LABELS = {**SOURCES, "local": "Non-federal government", "grants": "Grants", "donations": "Donations",
          "investment": "Investments", "other": "Sales and other revenue"}


def money(amount):
    return ("−" if amount < 0 else "") + f"${abs(amount):,}"


def share(amount, total):
    return ("−" if amount < 0 else "") + f"${100*abs(amount)/total:.2f}"


def teaser(edition):
    canada = edition["revenue"]["Canada"]
    year = max(canada)
    row = canada[year]
    return (f'<section class="panel"><h2>{TITLE}</h2><p>Of every $100 Canadian universities reported in '
            f'{year}, {share(row["fees"],row["total"])} came from tuition and other fees. '
            'See how that changes by province, and how much businesses contributed.</p>'
            '<a href="./university-revenue/">Explore university revenue</a></section>')


def page(edition, tuition_links):
    data = edition["revenue"]
    year = max(data["Canada"])
    row = data["Canada"][year]
    total = row["total"]
    chart = []
    for key, label in LABELS.items():
        share_value = row[key] / total * 100
        chart.append(f'''<li data-key="{key}"><span>{label}</span><b>{share(row[key],total)}</b>
          <span class="scale" aria-hidden="true"><i style="left:{20+min(0,share_value)}%;width:{abs(share_value)}%"></i></span>
          <small>{money(row[key])}</small></li>''')
    payload = json.dumps(dict(data=data, links=tuition_links), separators=(",", ":")).replace("<", r"\u003c")
    return f'''
    <section class="panel ledger" aria-labelledby="mix">
      <div class="ledger-controls"><div id="choices" hidden>
        <div class="selectors"><label>Reporting area<select id="area"></select></label>
        <label>Financial year<select id="year"></select></label></div>
        <div class="examples"><button id="ontario">Ontario fees</button>
          <button id="loss">2008/09 investment loss</button>
          <button id="latest">Latest Canada totals</button></div>
      </div>
      <p id="message" role="status">Tuition and other fees supplied {share(row["fees"],total)} of every $100.</p>
      <a id="share" href="#choices" hidden>Link to this comparison</a></div>
      <div class="ledger-chart">
      <h2 id="mix">Canada · {year}</h2>
      <p>Universities reported <strong id="total">{money(total)}</strong> across all funds, in current Canadian dollars.</p>
      <h3>Where each $100 came from</h3>
      <p>Bold figures show the share per $100. The smaller figures show the full amounts. Losses extend left of zero and reduce revenue.</p>
      <ul class="streams">{"".join(chart)}</ul>
      <p>Of the tuition and fees total, <strong id="credit">{money(row["credit"])}</strong> came from credit course tuition. The rest includes non-credit tuition and other fees.</p>
      <p><a id="tuition" href="{escape(tuition_links["Canada"])}">Compare domestic tuition in Canada</a></p>
      </div><div class="ledger-business"><h3>How much came from businesses?</h3>
      <p>Universities report two separate figures for business enterprises. The breakdown includes them under grants and donations.</p>
      <div class="business"><div>Business grants<strong id="awards">{money(row["awards"])}</strong></div>
      <div>Business donations<strong id="gifts">{money(row["gifts"])}</strong></div></div>
      <p>These categories cannot tell us which companies paid, what a grant funded or how much a specific university received.</p>
      </div>
    </section>
    <section class="panel ledger" id="ranking" hidden>
      <h2>Where do fees account for the biggest share?</h2>
      <p id="rankYear"></p><div id="places"></div>
      <p>A larger share can also reflect lower revenue from other sources. Select a place to see the full breakdown.</p>
    </section>
    <section class="panel"><h2>What the accounts include</h2>
      <p>The figures combine reporting universities and all funds, including restricted research money. Revenue can include investment losses or gains. It differs from profit and from the amount available to spend on teaching.</p>
      <p>The fee total covers a wider student population than Tuition Trail’s domestic undergraduate averages. A financial year can also differ from an academic year. Non-federal government funding includes provincial, municipal and foreign sources. The survey groups public grants and contracts with government funding.</p>
      <p>Coverage, estimates and fiscal year lengths can change. For example, Quebec universities shortened their reporting year in 2010/2011. Areas with no observations for a year are omitted. Dollar shares may differ slightly from $100 after rounding.</p>
      <p>Adapted from <a href="{SOURCE}">Statistics Canada table 37-10-0026-01 and its notes</a>, total universities, total funds. Converted from thousands of dollars. CoolCode calculated the shares. Statistics Canada does not endorse this tool.</p>
      <p>The choices update this page’s shareable address. Opening or sharing that address includes your selections.</p>
    </section>
    <script type="application/json" id="funds">{payload}</script><script type="module" src="../revenue.mjs"></script>'''

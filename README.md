# Tuition Trail

[Compare Canadian tuition](https://coolcode.ca/tuitiontrail/) or [browse all source-backed records](https://coolcode.ca/tuitiontrail/records/).

<!-- coolcode:guide -->
Open **How much tuition is left after grants?** below the domestic comparison. Try $8,000 a year with a $2,000 grant. A first-year award leaves $6,000 in year one and $8,000 in year two. Change it to **Every year** to see the two-year total drop to $12,000. Edit the second place to compare separate school quotes and awards, or open Price Atlas for grocery prices in your province. Download both plans by year as CSV. Your amounts stay in this tab unless you save a copy.

Compare domestic and international tuition for the same academic year, place and field. Switch from undergraduate to graduate, search for a combination such as Ontario law, or open the annual history. Each shareable comparison shows both averages, the dollar difference and the ratio where available.
Open a field or place record and move through the tuition bands one academic year at a time. Each row shows the fee in current Canadian dollars. Start with Ontario education or compare the cost of one year of law school across Canada. Place links carry the selected year into the next fee history. The graduate-income comparison uses earlier Canadian undergraduate degree cohorts and broader fields, each labelled with the graduation year and constant-dollar basis.

Where does university money come from? Explore $100 of revenue for Canada or one province or territory. Switch to 2008/2009 to see how investment losses pull the total down. Compare business grants with donations in the same year.
<!-- /coolcode:guide -->

The homepage opens with the latest published Canada-wide average for domestic undergraduate tuition. Each available field and place record links to benchmarks for its own academic year, so Ontario education students can compare the same field across Canada and tuition across all Ontario fields. The interactive comparison opens with all fields in Canada and British Columbia. The national chart links the five latest published annual fees to the matching year in the source-backed record. [Survey coverage](https://www.statcan.gc.ca/en/statistical-programs/document/3123_D1_V16) includes degrees at publicly funded universities and degree-granting colleges. Visitors looking for diplomas, certificates or associate degrees can follow the EduCanada program link and check the institution’s fees. Statistics Canada table [37-10-0003-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710000301) weights fees by enrolment. Fees are in current Canadian dollars before financial assistance or tax rebates. Residency can affect tuition in Quebec, Nova Scotia and Newfoundland and Labrador. Published missing values keep their source status in the downloadable edition. The site renders empty or undisclosed observations as text. The source flags 2026/2027 as preliminary.

[Table 37-10-0287-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710028701) tracks employment income of previous graduates in constant dollars. Tuition Trail selects Canadian students, undergraduate degrees, all genders, ages 15–64, and the subpopulation reporting employment income. Their median includes wages and net self-employment income. Full-time students in any of the ten subsequent years and graduates with missing income information during follow-up are excluded. Geography is the place of study. This comparison cannot infer an individual’s wage or a current student’s future earnings. Each earnings record preserves the cohort, broad source field and currency basis. Jobs, institutions and tuition field labels do not identify earnings cohorts.

## Expand or customize

[Plan tuition after grants](https://coolcode.ca/tuitiontrail/#tuition-plan) uses the same field, place and academic year as the domestic undergraduate comparison. From a tuition history, move the year slider, expand **Estimate tuition for several years** and follow the link to the grant worksheet. It carries the public selection. Each place has separate entries for each field and academic year, held only in page memory. Both plans use the same length. Reset restores the selected plan to the published average and the shared duration to two years. Reload clears all quotes and awards. The optional CSV contains one row per study year per valid plan. It includes the average, tuition basis, awards, excluded excess and tuition left. If the other plan lacks a usable tuition amount, the download names the single place it covers.

The estimate repeats one selected annual average or school quote unless you replace it for a specific year. It does not predict fee increases. Enter only non-repayable tuition awards. Choose year one or every year for the main award and enter any other amounts in the individual years where they apply. Check the conditions before assuming renewal. Each year subtracts the smaller of tuition and that year’s awards. Excess stays outside the calculation. Fees, books, living costs, loans and tax effects are excluded. Missing, suppressed or caution-flagged rates require your own quote. The [federal student aid guide](https://www.canada.ca/en/services/benefits/education/student-aid/grants-loans.html) describes grants and loans.

To change the example, edit `plan` in `web/settings.json`. Set `years` between 1 and `maxYears` (default 12) and enter whole CAD amounts in `tuition` and `award`. Review `planRate` and `tuitionPlan` in `web/model.mjs` if source flags or award rules change. The area mapping in `web/tuition-plan.mjs` passes only a published area code to Price Atlas for its own latest grocery comparison. A city series cannot stand in for a territory. Run the checks below, publish the verified source through main and sync the hub guide and manifest as described in AGENTS.md.

[University revenue](https://coolcode.ca/tuitiontrail/university-revenue/) uses [Statistics Canada table 37-10-0026-01](https://www150.statcan.gc.ca/t1/tbl1/en/tv.action?pid=3710002601). Select a reporting area and financial year. Share the selected address or choose another place from the fee ranking. An unavailable selection falls back to the latest year for that area. The chart divides each category by total revenue, across all funds and all reporting universities. A loss reduces that total. Credit tuition, business grants and business donations are subsets. These institutional accounts include students outside the domestic tuition series and restricted funds. They cannot show the use of a particular student's payment.

The existing monthly collection checks this third table and keeps its own check time. New areas and years populate the selectors automatically. To extend the breakdown, edit SOURCES and REVENUE_FIELDS in scripts/refresh.py and labels or detail fields in scripts/revenue.py and web/revenue.mjs. Keep top-level categories disjoint. Review changes in units, source flags, missing years or category totals before accepting a revised file. Change example buttons in the latter two files. Run the checks below and publish the changed files and edition on main. The browser updates the shareable URL locally.


The tuition bands on field and place records show all source geographies. The shared dollar bands use the highest published fee for that field across all years, rounded up in $500 increments per band. Hatching marks missing or undisclosed fees. The selected year and exact amounts are built into the HTML and the year slider updates the shareable address in the browser. Annual Canadian undergraduate fees cover full-time domestic students. Law tuition excludes compulsory fees and living costs.

The homepage bars compare all-field averages for the latest year with a published regional fee. Each place page compares individual fields in its latest year with a published field fee. Only values published for the displayed year enter the bars. Older records remain in the history tables. Links open the underlying records and the chart identifies the Statistics Canada source.

On field and place histories, expand **Estimate tuition for several years** and enter a duration. The estimate multiplies the selected academic year's published annual fee by that duration, holding the fee constant. It excludes other costs and makes no prediction about future fees. The calculator skips suppressed, missing and caution-flagged amounts. Duration stays in the browser and is omitted from shared links.

The opening comparison shows the dollar gap from the Canadian average for the same field and year when both amounts are comparable. Use **Compare two places** to change either location or **See fees by year** for the full table.

Each tuition history compares consecutive published amounts in current CAD. A missing prior year, a suppressed figure or a caution flag leaves the change blank. Copy citation includes the academic years, geography, population, table link and permanent record address. Read citation also works without JavaScript.

To publish a chart, add a matching field and place pair to `previewProfiles` in `web/settings.json`. A build regenerates the PNG from the same annual figures as the table. The chart leaves gaps between nonconsecutive observations. The page uses this image for its visible figure and sharing preview.

Edit the field and place selectors in `web/settings.json` to change the opening example. The tuition collector imports every published field, geography and academic year. Earnings imports the broad field groups in the table metadata; its graduate-population filters and horizons are defined in `scripts/refresh.py`. Revisit interface definitions and historical comparability before changing cohort filters. Province and field profiles are built from observed series with at least one published value. Source settings and averages are public. Comparison choices update the shareable page URL. Private worksheet entries stay out of the URL. They use the saved edition in the browser and do not contact Statistics Canada or store a reading history. Opening a source or sharing a link discloses that URL to its destination.

Source: Statistics Canada. Adapted under the [Statistics Canada Open Licence](https://www.statcan.gc.ca/en/reference/licence). CoolCode calculated the comparisons. Statistics Canada does not endorse this application.

## Data and publication

The [international comparison](https://coolcode.ca/tuitiontrail/records/international/) reads national and regional all-field averages from Statistics Canada 37-10-0045-01. For individual fields it pairs 37-10-0003-01 with 37-10-0005-01 for undergraduate programs and 37-10-0004-01 with 37-10-0006-01 for graduate programs. Only surrounding whitespace is removed from field labels. The first value in each pair is domestic. Missing observations and caution flags never become zero. The dollar gap is international minus domestic. The ratio divides international by domestic where the latter is positive. Different enrolment mixes mean this is a comparison of averages. The static national table works without JavaScript. Update the source IDs and matching rules in scripts/refresh.py together with the source links in scripts/international.py if Statistics Canada replaces a table.

The monthly check on the 8th at 13:29 UTC downloads the seven official full-table ZIPs, reads the tuition years and broad income classifications, and builds a compact local edition. Tuition is released annually. Cohort releases are occasional and have a separate reference period. An unsuccessful download, loss of earlier series or invalid dataset retains the previous deployed edition. The check date is independent of the academic and graduation years. The native workflow, schedule guard and the hub watchdog support scheduled checks.

```sh
python3 -m pip install -r scripts/requirements-build.txt
# Optional source refresh. The build can use the checked-in edition.
python3 scripts/refresh.py
# Or rebuild from unmodified, previously downloaded 37100003.zip through 37100006.zip, 37100045.zip, 37100287.zip and 37100026.zip
python3 scripts/refresh.py --source-dir /path/to/official/zips
python3 -m unittest discover -s tests
node --test tests/*.test.mjs
python3 scripts/build.py
python3 tests/browser_smoke.py
```

`web/data/edition.json` is the checked-in input for the offline build. A main push checks and publishes `dist/` to GitHub Pages, including `data/status.json` and the result-only sitemap. Successful scheduled checks commit validated source data and dispatch the same Pages workflow. The directory contains the sources, yearly values, and a link to the national Wage Window tool.

The two-place calculator and field history links carry the selected academic year in both directions. The PEI veterinary profile links to the university calendar and admissions routes so readers can check seat-specific charges separately from Statistics Canada averages.

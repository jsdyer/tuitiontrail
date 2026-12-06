from copy import deepcopy
from html.parser import HTMLParser
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from urllib.parse import urljoin, urlparse
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from records import national_gap, annual_change, national_trend, fee_bars, first_view, tuition_bands, write_records
from refresh import cell, insert, validate


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.anchors = []
        self.canonicals = []

    def handle_starttag(self, tag, attributes):
        attrs = dict(attributes)
        if tag == "a":
            self.anchors.append(attrs["href"])
        elif tag == "link" and attrs.get("rel") == "canonical":
            self.canonicals.append(attrs["href"])


class RecordsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((ROOT / "web/data/edition.json").read_text())
        cls.settings = json.loads((ROOT / "web/settings.json").read_text())
        cls.tool = json.loads((ROOT / "tool.json").read_text())

    def test_international_pairs_preserve_domestic_field_values(self):
        levels = self.data["comparison"]
        self.assertEqual(set(levels), {"Undergraduate", "Graduate"})
        for level in levels.values():
            national = level["Total, field of study"]["Canada"]
            self.assertTrue(any(all(type(v) is int for v in pair) for pair in national.values()))
        for field, places in self.data["tuition"].items():
            if field.strip() == "Total, field of study":
                continue
            for place, years in places.items():
                matched = levels["Undergraduate"][field.strip()][place]
                for year, value in years.items():
                    self.assertEqual(matched[year][0], value)

    def test_national_gap_respects_flags_and_direction(self):
        self.assertIn("$100 higher", national_gap([200, "p"], 100))
        self.assertIn("$100 lower", national_gap(0, [100, "r"]))
        self.assertIn("equal", national_gap(100, 100))
        self.assertEqual("", national_gap([200, "E"], 100))
        self.assertEqual("", national_gap(200, "x"))

    def test_amounts_and_unpublished_source_flags(self):
        base = {"SCALAR_FACTOR": "units", "STATUS": "", "SYMBOL": "", "VALUE": "0"}
        self.assertEqual(cell(base), 0)
        self.assertEqual(cell(dict(base, VALUE="", STATUS="x")), "x")
        self.assertEqual(cell(dict(base, VALUE="3100", STATUS="E")), [3100, "E"])
        with self.assertRaises(ValueError):
            cell(dict(base, SCALAR_FACTOR="thousands"))
        with self.assertRaises(ValueError):
            insert({"2012": 100}, "2012", 200)

    def test_check_rejects_incomplete_grad_data_and_empty_fees(self):
        data = deepcopy(self.data)
        data["earnings"]["Health and related fields"]["Canada"]["2010"].pop("5")
        with self.assertRaisesRegex(ValueError, "Incomplete"):
            validate(data)
        data = deepcopy(self.data)
        data["tuition"]["Nursing"]["Nova Scotia"] = {"2026/2027": ".."}
        with self.assertRaisesRegex(ValueError, "nursing"):
            validate(data)

    def test_change_requires_comparable_consecutive_years(self):
        previous, latest = "2025/2026", "2026/2027"
        values = {previous: 100, latest: 110}
        self.assertIn("up $10 from $100", annual_change(values, latest, []))
        self.assertIn("down $100", annual_change({**values, latest: 0}, latest, []))
        self.assertIn("also $100", annual_change({**values, latest: [100, "p"]}, latest, []))
        self.assertIn("(preliminary)", annual_change(values, latest, [previous]))
        self.assertIn("(preliminary)", annual_change({**values, previous: [100, "p"]}, latest, []))
        self.assertIn("(revised)", annual_change({**values, previous: [100, "r"]}, latest, []))
        for cell in ("x", "..", [100, "E"], [100, "F"]):
            self.assertEqual(annual_change({previous: cell, latest: 110}, latest, []), "")
            self.assertEqual(annual_change({latest: cell, previous: 110}, latest, []), "")
        self.assertEqual(annual_change({"2024/2025": 100, latest: 110}, latest, []), "")

    def test_tuition_bands_distinguish_missing_fee_from_zero_and_keep_rows_in_source(self):
        years = {"2000/2001": 0, "2001/2002": 1500}
        places = {"Canada": years, "New place": {"2001/2002": [500, "E"]},
                  "No published amount": {"2001/2002": "x"}}
        chart = tuition_bands("Law", places, "Canada", "2001/2002", ["2001/2002"], "../../../")
        self.assertIn('class="band-cell level-0" data-index="0" data-amount="$0"', chart)
        self.assertIn('data-amount="Suppressed"', chart)
        self.assertIn('data-amount="$500 (E)"', chart)
        self.assertIn("2001/2002 · preliminary", chart)
        self.assertIn('href="../../../records/law/new-place/#tuition-bands"', chart)
        self.assertNotIn("records/law/no-published-amount/", chart)
        self.assertEqual(tuition_bands("Law", {}, None, None, [], "../"), "")

    def test_bars_use_one_year_and_keep_zero_flags_and_new_places(self):
        series = [("Older", "/older/", {"2020/2021": 900, "2021/2022": "x"}),
                  ("New place", "/new/", {"2021/2022": 0}),
                  ("Flagged", "/flag/", {"2021/2022": [500, "E"]})]
        bars = fee_bars("Compare", series, ["2021/2022"])
        self.assertIn("2021/2022 (preliminary)", bars)
        self.assertIn('$500 (E)', bars)
        self.assertIn('href="/new/"', bars)
        self.assertIn('$0', bars)
        self.assertNotIn('Older', bars)
        self.assertNotIn('$900', bars)
        self.assertEqual(fee_bars("Compare", [], []), "")

    def test_national_trend_links_only_published_years_and_keeps_flags(self):
        values = {f"{y}/{y+1}": 4000 for y in range(2019, 2025)}
        values.update({"2025/2026": [5000, "r"], "2026/2027": "x"})
        data = {"tuition": {"Total, field of study": {"Canada": values}}, "preliminary": []}
        chart = national_trend(data)
        self.assertEqual(chart.count("academic-year="), 5)
        self.assertIn("academic-year=2025%2F2026", chart)
        self.assertIn("$5,000 (revised)", chart)
        self.assertIn("width:80.000%", chart)
        self.assertNotIn("2026/2027", chart)
        self.assertNotIn("2019/2020", chart)
        self.assertEqual(national_trend({"tuition": {}}), "")

    def test_first_view_uses_source_and_new_settings(self):
        settings = dict(self.settings, field="Education", left="Ontario", right="Alberta")
        result = first_view(self.data, settings)
        series = self.data["tuition"]["Education"]["Ontario"]
        latest = series[max(series)]
        self.assertIn(f"${latest:,}", result["FEE_RESULT"])
        self.assertIn("Ontario", result["FEE_HISTORY"])
        self.assertIn(self.data["income_units"], result["INCOME_RESULT"])

    def test_every_record_is_canonical_linked_and_backed_by_real_files(self):
        with TemporaryDirectory() as temp:
            stage = Path(temp)
            (stage / "data").mkdir()
            (stage / "index.html").touch()
            (stage / "data/edition.json").touch()
            status = write_records(stage, self.tool, self.data, [["Education", "Alberta"]])
            prefix = "https://coolcode.ca/tuitiontrail/"
            chosen = "records/education/alberta/"
            self.assertTrue((stage / chosen / "tuition-history.png").is_file())
            page = (stage / chosen / "index.html").read_text()
            self.assertIn(f'property="og:image" content="{prefix}{chosen}tuition-history.png"', page)
            self.assertIn('<img src="tuition-history.png"', page)
            self.assertIn('Copy tuition citation', page)
            self.assertIn('#tuition-comparison">Compare two places', page)
            self.assertIn('href="#annual-history"', page)
            self.assertIn('id="annual-history"', page)
            self.assertIn('37-10-0003-01', page)
            self.assertNotIn('property="og:image"', (stage / "records/education/ontario/index.html").read_text())
            def local(path):
                p = stage / path
                return p / "index.html" if path.endswith("/") or path == "" else p
            urls = {node.text for node in ET.parse(stage / "sitemap.xml").iterfind(".//{*}loc")}
            self.assertEqual(len(urls), status["sitemap_urls"])
            self.assertIn(prefix + "records/nursing/nova-scotia/", urls)
            self.assertIn(prefix + "records/sources/", urls)
            linked = {prefix + "records/"}
            for url in urls:
                path = url.removeprefix(prefix)
                parser = Links()
                parser.feed(local(path).read_text())
                self.assertEqual(parser.canonicals, [url])
                for href in parser.anchors:
                    target = urlparse(urljoin(url, href))._replace(query="", fragment="").geturl()
                    if target.startswith(prefix):
                        linked.add(target)
                        self.assertTrue(local(target.removeprefix(prefix)).is_file(), (url, href))
            self.assertFalse(urls - linked)

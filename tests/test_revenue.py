import csv
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from refresh import REVENUE_FIELDS, revenue, validate_revenue
from revenue import page

class RevenueTests(unittest.TestCase):
    def setUp(self):
        self.edition = json.loads((ROOT/'web/data/edition.json').read_text())

    def test_default_is_readable_without_js(self):
        html = page(self.edition,{'Canada':'../records/places/canada/'}).split('<script')[0]
        canada = self.edition['revenue']['Canada']
        current = canada[max(canada)]
        self.assertIn(f"${current['gifts']:,}",html)
        self.assertIn(f"${current['awards']:,}",html)
        self.assertIn('3710002601',html)

    def test_totals_check(self):
        data = self.edition['revenue']
        data['Canada']['2024/2025']['fees'] += 1000000
        with self.assertRaises(ValueError):
            validate_revenue(data)

    def test_import_preserves_losses_converts_units_and_ignores_subfunds(self):
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'test.zip'
            def read(flag):
                stream=StringIO()
                out=csv.writer(stream)
                out.writerow(['Types of revenues','Types of universities','Types of funds','UOM','SCALAR_FACTOR',
                              'STATUS','SYMBOL','VALUE','GEO','REF_DATE'])
                for place in ['Canada']+[f'Area {i}' for i in range(12)]:
                    for key,label in REVENUE_FIELDS.items():
                        amount={'fees':100,'investment':-2,'total':98}.get(key,0)
                        for fund in ['Total funds','General operating']:
                            out.writerow([label,'Total universities',fund,'Dollars','thousands',flag,'',amount,place,'2028/2029'])
                with ZipFile(path,'w') as z:
                    z.writestr('37100026_MetaData.csv','a,b\nTest,37100026\n')
                    z.writestr('37100026.csv',stream.getvalue())
                return revenue(path)
            row=read('')['Area 11']['2028/2029']
            self.assertEqual((row['investment'],row['total']),(-2000,98000))
            with self.assertRaises(ValueError):
                read('E')

import io
import json
import tempfile
import unittest
from pathlib import Path
from sys import path
from urllib.parse import parse_qs, urlparse

path.insert(0, str(Path(__file__).resolve().parents[1]))
from alert import fetch_jobs, main, matches  # noqa: E402


class AlertTests(unittest.TestCase):
    def test_title_matches(self):
        for title in ('Data Analyst', 'Data Scientist', 'Data Engineer', 'Өгөгдлийн шинжээч', 'Дата инженер',
                      'ДАТА АНАЛИСТ /МОБИНЕТ/', 'Дата сайнтист',
                      'Data Architect', 'Дата архитект', 'Клауд архитектор/Cloud architect',
                      'Байгууллагын архитектор /Enterprise architect', 'Ахлах бизнес, аппликэйшн архитект',
                      'Senior Financial Analyst', 'Санхүүгийн шинжээч', 'Санхүү, шинжилгээний аналист',
                      'Credit Risk Analyst', 'ЗЭЭЛИЙН ЭРСДЭЛИЙН ШИНЖЭЭЧ', 'Зээлийн багцын эрсдлийн шинжээч',
                      'Investment Analyst', 'Хөрөнгө оруулалтын шинжээч', 'Портфолио аналист',
                      'ҮНЭТ ЦААСНЫ ЗАХ ЗЭЭЛИЙН ШИНЖЭЭЧ', 'Business Analyst', 'БОРЛУУЛАЛТЫН АНАЛИСТ'):
            self.assertTrue(matches(title), title)
        for title in ('Mechanical Engineer', 'Data Entry Clerk',
                      'Архитектор Revit', 'Ахлах архитектур', 'Architect',
                      'Санхүүгийн менежер', 'Эрсдэлийн мэргэжилтэн', 'HSE and High-Risk Trainer',
                      'Хөрөнгө оруулалтын менежер', 'Портфолио менежер'):
            self.assertFalse(matches(title), title)

    def test_finance_planning_and_bi_roles(self):
        for title in ('FP&A Analyst', 'Financial Planning Analyst', 'Business Performance Analyst',
                      'BI Analyst', 'Business Intelligence Analyst', 'Treasury Analyst', 'Cash Management Analyst',
                      'Inventory Analyst', 'Supply Chain Analyst', 'Demand Planning Analyst', 'Procurement Analyst',
                      'Analytics Engineer', 'Санхүүгийн төлөвлөлтийн шинжээч'):
            self.assertTrue(matches(title), title)
        for title in ('FP&A Manager', 'Treasury Manager', 'Inventory Planner',
                      'Analytics Manager', 'Procurement Officer'):
            self.assertFalse(matches(title), title)

    def test_ai_and_analyst_keywords(self):
        for title in ('AI Analyst', 'AI Engineer', 'AI/ML Developer', 'Analyst', 'Sales Analyst'):
            self.assertTrue(matches(title), title)
        # "ai" must be a whole word, so these contain it only as part of another word.
        for title in ('Hair Stylist', 'Chairman', 'Maintenance Technician', 'Mail Clerk'):
            self.assertFalse(matches(title), title)

    def test_search_covers_ai_titles(self):
        searched = []

        def fake_open(url, timeout):
            term = parse_qs(urlparse(url).query)['search'][0]
            searched.append(term)
            return io.BytesIO(json.dumps({'data': [{'code': term, 'title': term}], 'totalPages': 1}).encode())

        fetch_jobs(fake_open)
        self.assertIn('ai', searched)

    def test_baseline_and_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            state = Path(folder) / 'seen.json'
            jobs = {'one': {'code': 'one', 'title': 'Data Analyst'}}
            delivered = []
            main(lambda: jobs, delivered.append, state)
            self.assertEqual(delivered, [])
            jobs['two'] = {'code': 'two', 'title': 'Data Scientist'}
            def fail(_):
                raise RuntimeError('mail failed')
            with self.assertRaisesRegex(RuntimeError, 'mail failed'):
                main(lambda: jobs, fail, state)
            self.assertEqual(json.loads(state.read_text()), ['one'])
            main(lambda: jobs, delivered.append, state)
            main(lambda: jobs, delivered.append, state)
            self.assertEqual([[job['code'] for job in batch] for batch in delivered], [['two']])


if __name__ == '__main__':
    unittest.main()

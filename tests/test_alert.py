import json
import tempfile
import unittest
from pathlib import Path
from sys import path

path.insert(0, str(Path(__file__).resolve().parents[1]))
from alert import main, matches  # noqa: E402


class AlertTests(unittest.TestCase):
    def test_title_matches(self):
        for title in ('Data Analyst', 'Data Scientist', 'Data Engineer', 'Өгөгдлийн шинжээч', 'Дата инженер'):
            self.assertTrue(matches(title), title)
        for title in ('Mechanical Engineer', 'Financial Analyst', 'Data Entry Clerk'):
            self.assertFalse(matches(title), title)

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

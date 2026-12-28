"""Regression coverage for merged report artifacts; no Django execution."""
import copy
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / '.github/scripts'))
import ci_common as common
import ci_receipts as receipts


class ReceiptLayoutTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.path = Path(self.directory.name)
        ids = [f'Fixture{i}.test_case' for i in range(4)]
        self.manifest = {'tests': ids, 'shards': [[t] for t in ids],
                         'intentional_repetitions': {'sqlite-file': ids[:2]}}
        self.fingerprint = {'inventory': common.digest(self.manifest)}
        for i, group in enumerate(self.manifest['shards']):
            self.write(f'shard-{i}.json', self.report(i, group))
        self.write('sqlite-file.json', self.report('sqlite-file', ids[:2]))
        self.environment = patch.dict(os.environ, {'GITHUB_RUN_ID': '12', 'GITHUB_RUN_ATTEMPT': '1'})
        self.environment.start()
        self.addCleanup(self.environment.stop)

    def report(self, shard, ids):
        return {'shard': shard, 'planned': ids, 'executed': ids, 'skipped': [],
                'success': True, 'inventory': common.digest(self.manifest)}

    def write(self, name, value):
        (self.path / name).write_text(json.dumps(value))

    def seal(self):
        with patch.object(receipts, 'inputs', return_value={'sqlite_skips': []}):
            return receipts.seal(self.manifest, self.fingerprint, self.path)

    def test_all_producer_paths_match_flat_merged_consumer_layout(self):
        workflow = (ROOT / '.github/workflows/container.yml').read_text()
        self.assertIn('CI_SHARD_REPORT: ${{ runner.temp }}/shard-${{ matrix.shard }}.json', workflow)
        self.assertIn('path: ${{ runner.temp }}/shard-${{ matrix.shard }}.json', workflow)
        self.assertIn('CI_SHARD_REPORT: ${{ runner.temp }}/sqlite-file.json', workflow)
        self.assertIn('path: ${{ runner.temp }}/sqlite-file.json', workflow)
        self.assertIn('path: ${{ runner.temp }}/plan/plan.json', workflow)
        self.assertIn("pattern: '*-report-${{ github.run_id }}-${{ github.run_attempt }}'\n          merge-multiple: true\n          path: ${{ runner.temp }}/evidence", workflow)
        self.assertEqual(self.seal()['inventory'], self.manifest)

    def test_old_filename_and_nested_extraction_fail_closed(self):
        source = self.path / 'sqlite-file.json'
        for target in (self.path / 'northbound-sqlite-file-report.json',
                       self.path / 'artifact' / 'sqlite-file.json'):
            target.parent.mkdir(exist_ok=True)
            source.rename(target)
            with self.assertRaises(FileNotFoundError):
                self.seal()
            target.rename(source)

    def test_each_missing_or_malformed_report_fails_closed(self):
        for path in sorted(self.path.glob('*.json')):
            original = path.read_text()
            with self.subTest(name=path.name):
                path.unlink()
                with self.assertRaises((RuntimeError, FileNotFoundError)):
                    self.seal()
                path.write_text('{broken')
                with self.assertRaises(json.JSONDecodeError):
                    self.seal()
                path.write_text(original)

    def test_failed_mismatched_or_incomplete_reports_fail_closed(self):
        for path in sorted(self.path.glob('*.json')):
            original = json.loads(path.read_text())
            for change in ({'success': False}, {'inventory': 'wrong'}, {'executed': []}):
                with self.subTest(name=path.name, change=change):
                    self.write(path.name, {**copy.deepcopy(original), **change})
                    with self.assertRaises(RuntimeError):
                        self.seal()
            self.write(path.name, original)


if __name__ == '__main__':
    unittest.main()

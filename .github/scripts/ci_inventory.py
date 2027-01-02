"""Collect without executing tests; deterministic class-balanced four-way assignment."""
import argparse
from collections import Counter, defaultdict
import json
import os
from pathlib import Path
import unittest
from time import monotonic

from ci_common import ROOT, digest, fingerprint, inputs, require, write, assert_compatible, runner_provenance


def collect():
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ci_settings')
    import django
    django.setup()
    from django.test.runner import DiscoverRunner, iter_test_cases
    suite = DiscoverRunner(verbosity=0).build_suite(['core', 'reading_challenge'])
    tests = list(iter_test_cases(suite))
    require(not any(isinstance(t, unittest.loader._FailedTest) for t in tests), 'Test discovery failed')
    ids = [t.id() for t in tests]
    require(len(ids) == len(set(ids)), 'Discovery produced duplicate test IDs')
    baseline = json.loads((ROOT / '.github/regression-inventory.json').read_text())['tests']
    require(set(baseline) <= set(ids), 'An established regression test was removed or renamed without inventory review')
    return tests


def assign(ids, shards=4):
    require(shards == 4, 'Only the reviewed four-shard policy is supported')
    require(len(ids) == len(set(ids)) and bool(ids), 'Empty or duplicate inventory')
    groups = defaultdict(list)
    for test_id in ids:
        groups[test_id.rsplit('.', 1)[0]].append(test_id)
    bins = [[] for _ in range(shards)]
    for name in sorted(groups, key=lambda n: (-len(groups[n]), n)):
        target = min(range(shards), key=lambda i: (len(bins[i]), i))
        bins[target].extend(sorted(groups[name]))
    bins = [sorted(group) for group in bins]
    require(Counter(t for group in bins for t in group) == Counter(ids), 'Shard coverage differs from discovery')
    require(all(bins), 'An empty shard would weaken validation')
    return bins


def inventory():
    ids = sorted(t.id() for t in collect())
    return {'tests': ids, 'shards': assign(ids), 'intentional_repetitions': {
        'sqlite-file': [t for t in ids if t.startswith(('core.test_checkpoint_contention.', 'core.test_checkpoint_acknowledgements.'))],
        'command_labels': ['core.test_checkpoint_contention', 'core.test_checkpoint_acknowledgements'],
        'reason': 'Additional file-backed SQLite validation with timeout=20 and IMMEDIATE transactions.'}}


class RecordingResult(unittest.TextTestResult):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.executed = []
        self.skipped_ids = []
        self.seconds = {}
        self.started = {}

    def startTest(self, test):
        self.executed.append(test.id())
        self.started[test.id()] = monotonic()
        super().startTest(test)

    def stopTest(self, test):
        self.seconds[test.id()] = monotonic() - self.started[test.id()]
        super().stopTest(test)

    def addSkip(self, test, reason):
        self.skipped_ids.append(test.id())
        super().addSkip(test, reason)


def runner_class(file_mode=False):
    from django.test.runner import DiscoverRunner
    class ShardRunner(DiscoverRunner):
        def get_resultclass(self):
            return RecordingResult

        def build_suite(self, test_labels=None, **kwargs):
            labels = ['core.test_checkpoint_contention', 'core.test_checkpoint_acknowledgements'] if file_mode else ['core', 'reading_challenge']
            require(list(test_labels or []) == labels, 'Reviewed test labels are mandatory')
            tests = collect()
            manifest = {'tests': sorted(t.id() for t in tests)}
            manifest['shards'] = assign(manifest['tests'])
            # Hash the same complete inventory structure used by preflight.
            current = inventory()
            require(digest(current) == os.environ['CI_INVENTORY_DIGEST'], 'Inventory changed after preflight')
            assert_compatible(fingerprint(current))
            if file_mode:
                selected = set(current['intentional_repetitions']['sqlite-file'])
            else:
                index = int(os.environ['CI_SHARD'])
                require(0 <= index < 4, 'Invalid shard')
                selected = set(manifest['shards'][index])
            self.planned = sorted(selected)
            return self.test_suite(t for t in tests if t.id() in selected)

        def suite_result(self, suite, result, **kwargs):
            allowed = set(inputs()['sqlite_skips'])
            require(set(result.skipped_ids) <= allowed, 'New or unapproved skipped tests')
            report = {'shard': 'sqlite-file' if file_mode else int(os.environ['CI_SHARD']), 'planned': self.planned,
                      'executed': result.executed, 'skipped': result.skipped_ids,
                      'seconds': result.seconds, 'success': result.wasSuccessful(), 'runner_provenance':runner_provenance(), 'inventory': os.environ['CI_INVENTORY_DIGEST']}
            write(os.environ['CI_SHARD_REPORT'], report)
            require(Counter(report['planned']) == Counter(report['executed']), 'Shard did not execute its complete assignment')
            return super().suite_result(suite, result, **kwargs)
    return ShardRunner


# Django imports this name only in the test-running command, not helper unit tests.
def __getattr__(name):
    if name in ('ShardRunner', 'FileRunner'):
        return runner_class(file_mode=name == 'FileRunner')
    raise AttributeError(name)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('destination')
    args = parser.parse_args()
    result = inventory()
    write(args.destination, result)
    print(json.dumps({'tests': len(result['tests']), 'shards': list(map(len, result['shards'])), 'digest': digest(result)}))

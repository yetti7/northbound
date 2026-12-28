"""API-anchored validation evidence. Artifact claims alone never authorize reuse."""
from collections import Counter
import io
import json
import os
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import urlparse
from urllib.request import HTTPRedirectHandler, Request, build_opener, urlopen
import zipfile

from ci_common import REPOSITORY, SHA, WORKFLOW, api, canonical, digest, git, pages, policy_digest, policy_files, require, write, inputs

REQUIRED = {'Preflight', 'Django shard 0', 'Django shard 1', 'Django shard 2', 'Django shard 3',
            'PostgreSQL', 'SQLite file contention', 'Validation receipt'}


def successful_run(run, run_id, attempt, allow_current=False):
    require(run['id'] == int(run_id) and run['run_attempt'] == int(attempt), 'Superseded validation attempt')
    require(run['repository']['full_name'] == REPOSITORY and run['path'] == WORKFLOW, 'Untrusted workflow identity')
    current = (allow_current and run['id'] == int(os.environ.get('GITHUB_RUN_ID', '0'))
               and os.environ.get('GITHUB_EVENT_NAME') == 'push'
               and os.environ.get('GITHUB_REF') == 'refs/heads/main'
               and run['head_sha'] == os.environ.get('GITHUB_SHA'))
    require((run['status'] == 'completed' and run['conclusion'] == 'success') or
            (current and run['status'] == 'in_progress' and run['conclusion'] is None),
            'Validation run is not successful')
    require(run['event'] in ('pull_request', 'push', 'workflow_dispatch'), 'Wrong validation event')


def successful_jobs(jobs):
    names = [job['name'] for job in jobs]
    require(REQUIRED <= set(names), 'A required validation job is missing')
    for name in REQUIRED:
        selected = [job for job in jobs if job['name'] == name]
        require(len(selected) == 1 and selected[0]['conclusion'] == 'success', 'Required job failed, skipped or duplicated: ' + name)


def reconcile(manifest, reports, expected_skips=()):
    require(len(reports) == 4 and {r['shard'] for r in reports} == set(range(4)), 'Missing/duplicate shard reports')
    planned, executed = [], []
    for report in reports:
        require(report['success'] is True and report['inventory'] == digest(manifest), 'Unsuccessful or mismatched shard')
        require(sorted(report['planned']) == manifest['shards'][report['shard']], 'Wrong shard assignment')
        require(Counter(report['planned']) == Counter(report['executed']), 'Incomplete shard execution')
        planned.extend(report['planned']); executed.extend(report['executed'])
    require(Counter(planned) == Counter(manifest['tests']) == Counter(executed), 'Regression coverage changed')
    require(all(v == 1 for v in Counter(executed).values()), 'A regression test ran more than once across shards')
    require({t for r in reports for t in r['skipped']} == set(expected_skips), 'Expected backend skips differ')


def download_receipt(run_id, attempt):
    artifacts = pages(f'/actions/runs/{int(run_id)}/artifacts', 'artifacts')
    name = f'validation-{int(run_id)}-{int(attempt)}'
    matches = [a for a in artifacts if a['name'] == name and not a['expired']]
    require(len(matches) == 1, 'Missing, expired or ambiguous receipt artifact')
    class NoRedirect(HTTPRedirectHandler):
        def redirect_request(self, req, fp, code, msg, headers, newurl):
            return None
    request = Request(f'https://api.github.com/repos/{REPOSITORY}/actions/artifacts/{matches[0]["id"]}/zip',
                      headers={'Authorization': 'Bearer ' + os.environ['GH_TOKEN']})
    try:
        build_opener(NoRedirect).open(request, timeout=30)
        raise RuntimeError('Expected signed artifact download redirect')
    except HTTPError as error:
        require(error.code == 302, 'Artifact download failed')
        location = error.headers['Location']
    url = urlparse(location)
    require(url.scheme == 'https' and url.hostname and
            (url.hostname.endswith('.blob.core.windows.net') or url.hostname.endswith('.actions.githubusercontent.com')),
            'Untrusted artifact download location')
    # Never forward GitHub credentials to the signed storage URL or extract files.
    with urlopen(location, timeout=30) as response:
        raw = response.read(2_000_001)
    require(len(raw) <= 2_000_000, 'Oversized receipt archive')
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        require(archive.namelist() == ['validation.json'], 'Unexpected artifact payload')
        entry = archive.getinfo('validation.json')
        require(entry.file_size <= 1_000_000, 'Oversized receipt')
        return json.loads(archive.read(entry))


def trusted_policy_at(base_sha, expected):
    require(bool(SHA.fullmatch(base_sha)), 'Invalid base revision')
    # A removed policy/test file is a policy change too, not just edited files.
    import base64, hashlib
    tree_sha = api('/git/commits/' + base_sha)['tree']['sha']
    tree = api('/git/trees/' + tree_sha + '?recursive=1')
    require(not tree.get('truncated'), 'Incomplete base policy tree')
    paths = sorted(p['path'] for p in tree['tree'] if p['path'].startswith('.github/') and p['type'] == 'blob')
    require(paths == policy_files(), 'CI policy file set changed')
    require(not any(p['mode'] == '120000' for p in tree['tree'] if p['path'].startswith('.github/')), 'Symlink in base CI policy')
    data = {}
    for path in policy_files():
        blob = api('/contents/' + path + '?ref=' + base_sha)
        require(blob['type'] == 'file' and blob['encoding'] == 'base64', 'Unexpected policy blob')
        data[path] = hashlib.sha256(base64.b64decode(blob['content'], validate=False)).hexdigest()
    require(digest(data) == expected, 'PR changed the trusted CI policy; main must validate freshly')


def verify_origin(receipt, expected_key, *, allow_current=False):
    require(receipt['schema'] == 1 and receipt['key'] == expected_key, 'Validation input identity differs')
    require(digest(receipt['fingerprint']) == expected_key, 'Receipt fingerprint is inconsistent')
    require(digest(receipt['inventory']) == receipt['fingerprint']['inventory'], 'Receipt inventory differs')
    origin = receipt['origin']
    run = api(f'/actions/runs/{int(origin["run_id"])}')
    successful_run(run, origin['run_id'], origin['attempt'], allow_current=allow_current)
    require(run['head_sha'] == origin['sha'], 'Validation source revision differs')
    require(run['head_repository']['full_name'] == REPOSITORY, 'Fork evidence cannot authorize publication')
    latest = api('/actions/workflows/container.yml/runs?event=' + run['event'] + '&head_sha=' + run['head_sha'] + '&per_page=100')['workflow_runs']
    latest = [r for r in latest if run['event'] == 'pull_request' or r['head_branch'] == 'main']
    require(latest and max(latest, key=lambda r: r['id'])['id'] == run['id'], 'A newer validation supersedes this run')
    successful_jobs(pages(f'/actions/runs/{run["id"]}/attempts/{run["run_attempt"]}/jobs', 'jobs'))
    tree = api('/git/commits/' + origin['sha'])['tree']['sha']
    require(tree == receipt['fingerprint']['tree'], 'Validation tree differs')
    if run['event'] == 'pull_request':
        prs = run.get('pull_requests', [])
        require(len(prs) == 1, 'Ambiguous PR validation source')
        require(prs[0]['base']['sha'] == origin['base_sha'], 'PR base differs')
        trusted_policy_at(origin['base_sha'], receipt['fingerprint']['policy'])
    else:
        require(run['head_branch'] == 'main', 'Only main push evidence is trusted')
    return receipt


def find_reuse(expected_key, commit):
    # Missing/untrusted evidence is a cache miss, never approval. No retries/polls.
    try:
        prs = api('/commits/' + commit + '/pulls')
        for pr in sorted(prs, key=lambda p: p['number'], reverse=True):
            if not pr['merged_at'] or pr['base']['ref'] != 'main' or (pr['head'].get('repo') or {}).get('full_name') != REPOSITORY:
                continue
            runs = api('/actions/workflows/container.yml/runs?event=pull_request&head_sha=' + pr['head']['sha'] + '&per_page=100')['workflow_runs']
            if not runs:
                continue
            run = max(runs, key=lambda r: r['id'])
            receipt = download_receipt(run['id'], run['run_attempt'])
            return verify_origin(receipt, expected_key)
    except (OSError, KeyError, ValueError, TypeError, RuntimeError, zipfile.BadZipFile):
        return None
    return None


def seal(manifest, fingerprint, reports_directory, reuse=None):
    key = digest(fingerprint)
    if reuse is not None:
        verify_origin(reuse, key)
        origin = reuse['origin']
    else:
        reports = [json.loads(p.read_text()) for p in Path(reports_directory).glob('shard-*.json')]
        reconcile(manifest, reports, expected_skips=inputs()['sqlite_skips'])
        file_report = json.loads((Path(reports_directory) / 'sqlite-file.json').read_text())
        require(file_report['success'] is True and file_report['inventory'] == digest(manifest), 'File-backed validation did not succeed')
        require(Counter(file_report['executed']) == Counter(manifest['intentional_repetitions']['sqlite-file']), 'File-backed coverage differs')
        require(not file_report['skipped'], 'File-backed validation skipped a test')
        origin = {'run_id': int(os.environ['GITHUB_RUN_ID']), 'attempt': int(os.environ['GITHUB_RUN_ATTEMPT']),
                  'sha': git('rev-parse', 'HEAD'), 'base_sha': os.environ.get('CI_BASE_SHA', '')}
    return {'schema': 1, 'key': key, 'fingerprint': fingerprint, 'inventory': manifest,
            'origin': origin, 'sealed_in': {'run_id': int(os.environ['GITHUB_RUN_ID']),
                                          'attempt': int(os.environ['GITHUB_RUN_ATTEMPT'])}}

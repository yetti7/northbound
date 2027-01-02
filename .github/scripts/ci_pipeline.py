"""Local commands used by the reviewed workflow; all registry writes are explicit."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from ci_common import (DIGEST, PREDICATE, REPOSITORY, ROOT, SHA, VERSION, WORKFLOW,
                       api, canonical, digest, fingerprint, git, inputs, outputs, pages, assert_compatible, runner_provenance,
                       release_version, require, write)
import ci_receipts as receipts
from ci_inventory import inventory
import release_channels as channels

IMAGE = 'ghcr.io/' + REPOSITORY


def event():
    require(os.environ['GITHUB_REPOSITORY'] == REPOSITORY, 'Wrong repository')
    return json.loads(Path(os.environ['GITHUB_EVENT_PATH']).read_text())


def check_image(registry, reference, sha, version, *, missing_ok=False):
    index, image_digest = registry.fetch('manifests', reference, missing_ok=missing_ok)
    if index is None:
        return ''
    arches = []
    for item in index.get('manifests', []):
        platform = item.get('platform', {})
        if platform.get('os') != 'linux':
            continue
        manifest, _ = registry.fetch('manifests', item['digest'])
        config, _ = registry.fetch('blobs', manifest['config']['digest'])
        runtime = config['config']; labels = runtime.get('Labels', {})
        require(labels.get('org.opencontainers.image.revision') == sha, 'Image revision mismatch')
        require(labels.get('org.opencontainers.image.version') == version, 'Image version mismatch')
        require('NORTHBOUND_VERSION=' + version in runtime.get('Env', []), 'Runtime version mismatch')
        arches.append(platform['architecture'])
    require(sorted(arches) == ['amd64', 'arm64'], 'Missing/duplicate release architecture')
    return image_digest


def verified_statement(image_digest, sha):
    require(bool(DIGEST.fullmatch(image_digest)) and bool(SHA.fullmatch(sha)), 'Invalid image identity')
    result = subprocess.run(['gh', 'attestation', 'verify', 'oci://' + IMAGE + '@' + image_digest,
                             '--repo', REPOSITORY, '--signer-workflow', REPOSITORY + '/' + WORKFLOW,
                             '--source-digest', sha, '--source-ref', 'refs/heads/main',
                             '--predicate-type', PREDICATE, '--format', 'json'],
                            check=True, capture_output=True, text=True, timeout=90)
    require(len(result.stdout) < 2_000_000, 'Oversized provenance')
    matches = []
    for value in json.loads(result.stdout):
        statement = value['verificationResult']['statement']
        if statement['predicateType'] != PREDICATE:
            continue
        require(any(s.get('digest', {}).get('sha256') == image_digest[7:] for s in statement['subject']), 'Wrong provenance subject')
        record = statement['predicate']
        if record.get('sha') == sha and record.get('digest') == image_digest:
            matches.append(record)
    require(bool(matches), 'Trusted candidate attestation is missing')
    return max(matches, key=lambda r: (r['build']['run_id'], r['build']['attempt']))


def verified_candidate(registry, reference, sha, version):
    observed = check_image(registry, reference, sha, version)
    record = verified_statement(observed, sha)
    require(record['schema'] == 1 and record['version'] == version and record['tree'] == api('/git/commits/' + sha)['tree']['sha'], 'Candidate source differs')
    build = record['build']
    run = api(f'/actions/runs/{int(build["run_id"])}')
    receipts.successful_run(run, build['run_id'], build['attempt'])
    require(run['event'] == 'push' and run['head_branch'] == 'main' and run['head_sha'] == sha, 'Candidate was not built on trusted main')
    builds = api('/actions/workflows/container.yml/runs?event=push&head_sha=' + sha + '&per_page=100')['workflow_runs']
    builds = [r for r in builds if r['head_branch'] == 'main']
    require(builds and max(builds, key=lambda r: r['id'])['id'] == run['id'], 'Build run was superseded')
    jobs = pages(f'/actions/runs/{run["id"]}/attempts/{run["run_attempt"]}/jobs', 'jobs')
    require(any(j['name'] == 'Build candidate' and j['conclusion'] == 'success' for j in jobs), 'Candidate build did not succeed')
    # The signed candidate binds the complete validation identity. Live API
    # status still rejects failed or superseded origins without trusting a label.
    validation = record['validation']; origin = validation['origin']
    require(digest(validation['fingerprint']) == validation['key'], 'Candidate validation key differs')
    require(validation['fingerprint']['tree'] == record['tree'], 'Validated source tree differs')
    root = api(f'/actions/runs/{int(origin["run_id"])}')
    receipts.successful_run(root, origin['run_id'], origin['attempt'])
    require(root['head_sha'] == origin['sha'], 'Validation origin differs')
    require(api('/git/commits/' + origin['sha'])['tree']['sha'] == record['tree'], 'Validation origin tree differs')
    receipts.successful_jobs(pages(f'/actions/runs/{root["id"]}/attempts/{root["run_attempt"]}/jobs', 'jobs'))
    newest = api('/actions/workflows/container.yml/runs?event=' + root['event'] + '&head_sha=' + root['head_sha'] + '&per_page=100')['workflow_runs']
    newest = [r for r in newest if root['event'] == 'pull_request' or r['head_branch'] == 'main']
    require(newest and max(newest, key=lambda r: r['id'])['id'] == root['id'], 'Validation origin was superseded')
    return record


def tag_commit(version):
    require(bool(VERSION.fullmatch(version)), 'Unsupported release version')
    ref = api('/git/ref/tags/' + version)['object']
    require(ref['type'] == 'tag', 'Release tag must be annotated')
    tag = api('/git/tags/' + ref['sha'])
    require(tag['tag'] == version and tag['object']['type'] == 'commit', 'Unexpected annotated tag')
    sha = tag['object']['sha']; require(bool(SHA.fullmatch(sha)), 'Invalid tag target')
    return sha


def bind(registry, version, *, expected_sha=None):
    sha = tag_commit(version)
    require(expected_sha is None or sha == expected_sha, 'Tag target moved since this event')
    record = verified_candidate(registry, 'ci-' + sha, sha, version)
    existing = check_image(registry, version, sha, version, missing_ok=True)
    require(not existing or existing == record['digest'], 'Immutable version already has a different digest')
    if not existing:
        subprocess.run(['docker', 'buildx', 'imagetools', 'create', '--tag', IMAGE + ':' + version,
                        IMAGE + '@' + record['digest']], check=True)
    require(check_image(registry, version, sha, version) == record['digest'], 'Version binding failed')
    return record


def version_order(version):
    require(bool(VERSION.fullmatch(version)), 'Unrecognized stable version')
    import re
    major, minor, patch, suffix = re.fullmatch(r'v(\d+)\.(\d+)\.(\d+)([a-z]*)', version).groups()
    serial = 0
    for letter in suffix:
        serial = serial * 26 + ord(letter) - ord('a') + 1
    return int(major), int(minor), int(patch), serial


def floating_state(registry):
    state = {}
    for name in ('latest', 'stable'):
        index, image_digest = registry.fetch('manifests', name, missing_ok=True)
        version = None
        if index:
            versions = set()
            for item in index['manifests']:
                if item.get('platform', {}).get('os') != 'linux':
                    continue
                manifest, _ = registry.fetch('manifests', item['digest'])
                config, _ = registry.fetch('blobs', manifest['config']['digest'])
                versions.add(config['config'].get('Labels', {}).get('org.opencontainers.image.version'))
            require(len(versions) == 1, 'Ambiguous floating version')
            version = versions.pop(); version_order(version)
        state[name] = {'digest': image_digest, 'version': version}
    return state


def promote(registry, version, operation='published'):
    require(operation in ('published', 'recover', 'rollback'), 'Unknown channel operation')
    payload = event()
    release = api('/releases/tags/' + version)
    require(channels.stable(release), 'Release is not a published stable release')
    if operation == 'published':
        require(os.environ['GITHUB_EVENT_NAME'] == 'release' and payload['action'] == 'published', 'Publication event required')
        require(payload['release']['id'] == release['id'], 'Release identity changed')
    else:
        require(os.environ['GITHUB_EVENT_NAME'] == 'workflow_dispatch' and os.environ['GITHUB_REF'] == 'refs/heads/main', 'Manual operation must run on main')
        require(os.environ['GITHUB_ACTOR'] in inputs()['rollback_actors'], 'Operator is not authorized')
        require(os.environ.get('CI_CONFIRMATION') == operation.upper() + ' ' + version and os.environ.get('CI_REASON', '').strip(), 'Explicit confirmation and reason required')
    sha = tag_commit(version)
    if operation == 'published':
        require(sha == os.environ['GITHUB_SHA'], 'Release tag moved since publication')
    record = verified_candidate(registry, version, sha, version)
    state = floating_state(registry)
    if operation != 'published':
        for name in ('latest', 'stable'):
            expected = os.environ['CI_EXPECTED_' + name.upper()]
            require(bool(DIGEST.fullmatch(expected)) or expected == 'absent', 'Explicit expected digest or absent is required')
            require((state[name]['digest'] or 'absent') == expected, 'Floating tags changed; review current state')
    if operation == 'published':
        for current in state.values():
            require(not current['version'] or version_order(version) >= version_order(current['version']), 'Automatic downgrade is forbidden')
    previous_authority = api('/releases/latest')
    if operation != 'rollback':
        require(previous_authority['id'] == release['id'], 'This release is not the current GitHub latest release')
    if operation == 'published':
        require(channels.newest_stable(REPOSITORY)['id'] == release['id'], 'Superseded release publication')
    # Persist intent before either service is mutated; upload runs even on failure.
    write(os.environ['CI_OPERATION_RECORD'], {'operation': operation, 'version': version, 'target': record['digest'],
          'before': state, 'github_latest_before': previous_authority['id'], 'target_release': release['id'],
          'actor': os.environ['GITHUB_ACTOR'], 'reason': os.environ.get('CI_REASON', '')})
    if operation == 'rollback':
        # Establish GitHub's authority first. An interrupted rollback cannot be
        # undone by a delayed publication event for the newer release.
        api('/releases/' + str(release['id']), method='PATCH', data={'make_latest': 'true'})
    require(api('/releases/latest')['id'] == release['id'], 'Release authority changed before registry writes')
    if any(value['digest'] != record['digest'] for value in state.values()):
        subprocess.run(['docker', 'buildx', 'imagetools', 'create', '--tag', IMAGE + ':latest', '--tag', IMAGE + ':stable',
                        IMAGE + '@' + record['digest']], check=True)
    for name in ('latest', 'stable'):
        require(check_image(registry, name, sha, version) == record['digest'], 'Partial promotion; use explicit recovery')
    require(api('/releases/latest')['id'] == release['id'], 'Release authority changed during promotion')
    print('Verified version/latest/stable digest parity:', record['digest'])


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('command', choices=['plan', 'seal', 'prepare-build', 'candidate', 'bind', 'promote'])
    parser.add_argument('directory')
    args = parser.parse_args(); directory = Path(args.directory); directory.mkdir(parents=True, exist_ok=True)
    payload = event()
    if args.command == 'plan':
        manifest = inventory(); fp = fingerprint(manifest); key = digest(fp)
        reuse = None
        if os.environ['GITHUB_EVENT_NAME'] == 'push' and os.environ['GITHUB_REF'] == 'refs/heads/main':
            reuse = receipts.find_reuse(key, git('rev-parse', 'HEAD'))
        plan = {'inventory': manifest, 'fingerprint': fp, 'key': key, 'reuse': reuse, 'runner_provenance':runner_provenance()}
        write(directory / 'plan.json', plan)
        outputs(reuse=reuse is not None, key=key, inventory=digest(manifest), version=release_version(), fingerprint=canonical(fp).decode())
        print('Inventory:', len(manifest['tests']), 'shard sizes:', list(map(len, manifest['shards'])), 'reuse:', reuse is not None)
    elif args.command == 'seal':
        plan = json.loads((directory / 'plan.json').read_text())
        assert_compatible(fingerprint(inventory()),plan['fingerprint'],plan['key'])
        receipt = receipts.seal(plan['inventory'], plan['fingerprint'], directory, plan['reuse'])
        receipt['runner_provenance']={'preflight':plan['runner_provenance'],'seal':runner_provenance()}
        write(directory / 'validation.json', receipt)
    elif args.command in ('prepare-build', 'candidate'):
        require(os.environ['GITHUB_EVENT_NAME'] == 'push' and os.environ['GITHUB_REF'] == 'refs/heads/main', 'Only main builds candidates')
        sha = git('rev-parse', 'HEAD'); require(sha == os.environ['GITHUB_SHA'], 'Build checkout differs')
        receipt = json.loads((directory / 'validation.json').read_text())
        assert_compatible(fingerprint(inventory()),receipt['fingerprint'],receipt['key'])
        receipts.verify_origin(receipt, receipt['key'], allow_current=True)
        version = release_version(); require(bool(version), 'Development VERSION cannot create a release candidate')
        if args.command == 'prepare-build':
            registry = channels.Registry(REPOSITORY)
            index, _ = registry.fetch('manifests', 'ci-' + sha, missing_ok=True)
            if index:
                # Never overwrite/rebuild an existing candidate, even on rerun.
                verified_candidate(registry, 'ci-' + sha, sha, version)
            outputs(exists=index is not None, version=version, tag=IMAGE + ':ci-' + sha, sha=sha)
        else:
            observed = check_image(channels.Registry(REPOSITORY), 'ci-' + sha, sha, version)
            require(observed == os.environ['CI_IMAGE_DIGEST'], 'Build digest differs from registry')
            validation = {k: receipt[k] for k in ('key', 'fingerprint', 'origin')}
            write(directory / 'candidate.json', {'schema': 1, 'sha': sha, 'tree': receipt['fingerprint']['tree'],
                  'version': version, 'digest': observed, 'validation': validation,
                  'build': {'run_id': int(os.environ['GITHUB_RUN_ID']), 'attempt': int(os.environ['GITHUB_RUN_ATTEMPT'])}})
    elif args.command == 'bind':
        version = os.environ['GITHUB_REF'].removeprefix('refs/tags/')
        bind(channels.Registry(REPOSITORY), version, expected_sha=os.environ['GITHUB_SHA'])
    else:
        operation = os.environ.get('CI_OPERATION', 'published')
        version = payload['release']['tag_name'] if operation == 'published' else os.environ['CI_VERSION']
        promote(channels.Registry(REPOSITORY), version, operation)


if __name__ == '__main__':
    main()

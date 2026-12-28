"""Cheap invariants checked before all expensive regression shards."""
import ast
from pathlib import Path
import subprocess
import sys

from ci_common import ROOT, inputs, require


def workflow_inputs(workflow):
    config = inputs()
    require(workflow['on']['release']['types'] == ['published'], 'Duplicate release publication trigger')
    require(workflow['permissions'] == {'contents': 'read'}, 'Validation default is privileged')
    for job in workflow['jobs'].values():
        for step in job.get('steps', []):
            action = step.get('uses', '')
            if action.startswith('actions/setup-python@'):
                require(step['with']['python-version'] == config['python'], 'Python input differs')
            if action.startswith('actions/setup-node@'):
                require(step['with']['node-version'] == config['node'], 'Node input differs')
            if action.startswith('docker/setup-buildx-action@'):
                require(step['with']['version'] == config['buildx'], 'Buildx input differs')
                require(step['with']['driver-opts'] == 'image=' + config['buildkit_image'], 'BuildKit input differs')
        postgres = job.get('services', {}).get('postgres')
        if postgres:
            require(postgres['image'] == config['postgres_image'], 'PostgreSQL input differs')


def check():
    import yaml
    workflow_inputs(yaml.safe_load((ROOT / '.github/workflows/container.yml').read_text()))
    import django
    django.setup()
    from core.context_processors import NAVIGATION_EXCEPTIONS, NAVIGATION_PARENTS
    from core.urls import urlpatterns
    names = {route.name for route in urlpatterns if route.name}
    require(not (set(NAVIGATION_PARENTS) & set(NAVIGATION_EXCEPTIONS)), 'Duplicate navigation classification')
    require(names == set(NAVIGATION_PARENTS) | set(NAVIGATION_EXCEPTIONS), 'Unclassified navigation route')
    from ci_common import release_version
    release_version()  # Development is allowed; release builds reject an empty version.
    for directory in ('core', 'reading_challenge', '.github/scripts'):
        for path in (ROOT / directory).rglob('*.py'):
            ast.parse(path.read_text(), filename=str(path))
    locked = {}
    for line in (ROOT / 'requirements.lock').read_text().splitlines():
        if line and not line.startswith(('#', ' ')):
            name, version = line.rstrip(' \\').split('==');locked[name.lower()] = version
    for line in (ROOT / 'requirements.txt').read_text().splitlines():
        if line and not line.startswith('#'):
            name, version = line.split('==')
            require(locked.get(name.lower().replace('[binary]', '')) == version, 'Direct dependency changed without updating lock')
    dockerfile = (ROOT / 'Dockerfile').read_text()
    bases = [line.split()[1] for line in dockerfile.splitlines() if line.startswith('FROM ')]
    require(bool(bases) and set(bases) == {inputs()['python_image']}, 'Docker base differs from validated input')
    require('pip install --no-cache-dir --require-hashes -r requirements.lock' in dockerfile, 'Container dependencies are not locked')
    subprocess.run([sys.executable, 'manage.py', 'check'], check=True, cwd=ROOT)
    subprocess.run([sys.executable, 'manage.py', 'makemigrations', '--check', '--dry-run'], check=True, cwd=ROOT)
    subprocess.run(['sh', '-n', 'deploy/start.sh'], check=True, cwd=ROOT)


if __name__ == '__main__':
    check()

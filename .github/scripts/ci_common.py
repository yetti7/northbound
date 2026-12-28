"""Small, fail-closed release evidence primitives; no application imports."""
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[2]
REPOSITORY = 'yetti7/northbound'
WORKFLOW = '.github/workflows/container.yml'
PREDICATE = 'https://github.com/yetti7/northbound/release-candidate/v1'
SHA = re.compile(r'[0-9a-f]{40}\Z')
DIGEST = re.compile(r'sha256:[0-9a-f]{64}\Z')
VERSION = re.compile(r'v(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)([a-z]+)?\Z')


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()


def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True).strip()


def inputs():
    return json.loads((ROOT / '.github/ci-inputs.json').read_text())


def policy_files():
    require(not any(p.is_symlink() for p in (ROOT / '.github').rglob('*')), 'CI policy cannot contain symlinks')
    return sorted(str(p.relative_to(ROOT)) for p in (ROOT / '.github').rglob('*')
                  if p.is_file() and '__pycache__' not in p.parts)


def policy_digest(ref=None):
    paths = policy_files()
    if ref:
        remote_paths = git('ls-tree', '-r', '--name-only', ref, '--', '.github').splitlines()
        require(paths == sorted(remote_paths), 'CI policy file set changed')
    data = {}
    for path in paths:
        content = subprocess.check_output(['git', 'show', f'{ref}:{path}'], cwd=ROOT) if ref else (ROOT / path).read_bytes()
        data[path] = hashlib.sha256(content).hexdigest()
    return digest(data)


def api(path, *, method='GET', data=None):
    require(path.startswith('/') and not path.startswith('//'), 'Invalid API path')
    token = os.environ['GH_TOKEN']
    request = Request('https://api.github.com/repos/' + REPOSITORY + path,
                      method=method, data=canonical(data) if data is not None else None,
                      headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
                               'Content-Type': 'application/json', 'X-GitHub-Api-Version': '2022-11-28'})
    with urlopen(request, timeout=30) as response:
        return json.load(response)


def pages(path, key=None):
    result = []
    for page in range(1, 101):
        data = api(path + ('&' if '?' in path else '?') + f'per_page=100&page={page}')
        rows = data[key] if key else data
        result.extend(rows)
        if len(rows) < 100:
            return result
    raise RuntimeError('API pagination bound exceeded')


def write(path, value):
    Path(path).write_bytes(canonical(value) + b'\n')


def outputs(**values):
    with open(os.environ['GITHUB_OUTPUT'], 'a') as stream:
        for key, value in values.items():
            text = str(value).lower() if isinstance(value, bool) else str(value)
            require('\n' not in text and '\r' not in text, 'Unsafe output')
            stream.write(f'{key}={text}\n')


def release_version():
    raw = (ROOT / 'VERSION').read_text().strip()
    if raw.endswith('-dev'):
        return ''
    version = 'v' + raw
    require(bool(VERSION.fullmatch(version)), 'VERSION is not a supported stable/hotfix version')
    return version


def fingerprint(inventory):
    import importlib.metadata
    import platform
    import sqlite3
    import sys
    pinned = {}
    for line in (ROOT / 'requirements.lock').read_text().splitlines():
        if line and not line.startswith(('#', ' ')):
            name, version = line.rstrip(' \\').split('==')
            observed = importlib.metadata.version(name)
            require(observed == version, 'Installed dependency differs from lock: ' + name)
            pinned[name.lower()] = observed
    require(platform.python_version() == inputs()['python'], 'Python version differs from approved CI input')
    require(sys.platform == 'linux', 'Reusable validation requires Linux')
    require(os.environ.get('ImageVersion'), 'Runner image identity is missing')
    require(not git('status', '--porcelain', '--untracked-files=normal'), 'Validation checkout contains uncommitted inputs')
    tree = git('rev-parse', 'HEAD^{tree}')
    return {'tree': tree, 'policy': policy_digest(), 'inventory': digest(inventory),
            'requirements': hashlib.sha256((ROOT / 'requirements.lock').read_bytes()).hexdigest(),
            'python': platform.python_version(), 'sqlite': sqlite3.sqlite_version,
            'platform': platform.machine(), 'libc': list(platform.libc_ver()),
            'runner_image': os.environ['ImageVersion'], 'dependencies': pinned,
            'environment': {name: os.environ.get(name, '') for name in
                ('TZ', 'LANG', 'PYTHONHASHSEED', 'DJANGO_SETTINGS_MODULE', 'NORTHBOUND_SQLITE_TIMEOUT')},
            'declared': inputs()}

"""Exercise the already-built candidate with disposable data and no credentials."""
import subprocess
import sys
import time
import uuid
from ci_common import DIGEST, require


def check(image_digest):
    require(bool(DIGEST.fullmatch(image_digest)), 'Invalid smoke-test digest')
    name = 'northbound-ci-' + uuid.uuid4().hex
    command = ['docker', 'run', '-d', '--name', name, '--network', 'none', '--read-only',
               '--tmpfs', '/tmp', '--tmpfs', '/data:uid=10001,gid=10001,mode=0700']
    environment = {'DJANGO_SECRET_KEY': 'isolated-ci-smoke-only', 'DJANGO_DEBUG': '0',
                   'DJANGO_ALLOWED_HOSTS': '127.0.0.1,localhost',
                   'NORTHBOUND_SQLITE_PATH': '/data/northbound.sqlite3'}
    for gate in ('BACKUP_SCHEDULER_ENABLED', 'CHALLENGE_SCHEDULER_ENABLED',
                 'HARDCOVER_WRITEBACK_ENABLED', 'DISCORD_NOTIFICATIONS_ENABLED',
                 'DISCORD_ALLOW_DEVELOPMENT', 'DISCORD_EVENTS_ENABLED', 'DISCORD_SCHEDULER_ENABLED'):
        environment['NORTHBOUND_' + gate] = '0'
    for key, value in environment.items():
        command.extend(['-e', key + '=' + value])
    command.append('ghcr.io/yetti7/northbound@' + image_digest)
    try:
        subprocess.run(command, check=True, stdout=subprocess.DEVNULL, timeout=90)
        probe = "import urllib.request; [urllib.request.urlopen('http://127.0.0.1:8000'+p,timeout=2).read() for p in ('/health/','/setup/','/static/css/theme.css')]"
        for _ in range(20):
            result = subprocess.run(['docker', 'exec', name, 'python', '-c', probe],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10)
            if result.returncode == 0:
                return
            time.sleep(1)
        raise RuntimeError('Candidate startup/static/health smoke check failed')
    finally:
        subprocess.run(['docker', 'rm', '-f', name], stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=30)


if __name__ == '__main__':
    check(sys.argv[1])

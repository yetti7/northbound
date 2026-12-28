"""Install the checksum-pinned actionlint binary into disposable runner storage."""
import hashlib
import io
from pathlib import Path
import platform
import sys
import tarfile
from urllib.request import urlopen
from ci_common import inputs, require


def install(destination, github_cli=False):
    config = inputs()['github_cli' if github_cli else 'actionlint']
    arch = {'aarch64': 'arm64', 'x86_64': 'amd64'}.get(platform.machine(), platform.machine())
    target = platform.system().lower() + '_' + arch
    expected = config[target]
    if github_cli:
        url = f'https://github.com/cli/cli/releases/download/v{config["version"]}/gh_{config["version"]}_{target}.tar.gz'
        member_name = f'gh_{config["version"]}_{target}/bin/gh'
    else:
        url = f'https://github.com/rhysd/actionlint/releases/download/v{config["version"]}/actionlint_{config["version"]}_{target}.tar.gz'
        member_name = 'actionlint'
    with urlopen(url, timeout=30) as response:
        raw = response.read(80_000_001)
    require(len(raw) <= 80_000_000 and hashlib.sha256(raw).hexdigest() == expected, 'Tool checksum mismatch')
    with tarfile.open(fileobj=io.BytesIO(raw), mode='r:gz') as archive:
        member = archive.getmember(member_name)
        require(member.isfile() and member.size < 80_000_000, 'Unexpected tool payload')
        Path(destination).write_bytes(archive.extractfile(member).read())
    Path(destination).chmod(0o700)


if __name__ == '__main__':
    install(sys.argv[1], github_cli='--gh' in sys.argv[2:])

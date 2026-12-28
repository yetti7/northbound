"""Reject drift between preflight and each independent validation runner."""
import os
from ci_common import digest, fingerprint, require
from ci_inventory import inventory

if __name__ == '__main__':
    require(digest(fingerprint(inventory())) == os.environ['CI_VALIDATION_KEY'], 'Validation environment differs from preflight')

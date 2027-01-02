"""Reject drift between preflight and each independent validation runner."""
import os
from ci_common import fingerprint, assert_compatible
from ci_inventory import inventory

if __name__ == '__main__':
    assert_compatible(fingerprint(inventory()))

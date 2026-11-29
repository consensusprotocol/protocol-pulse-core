"""Loaded by any child Python started with PYTHONPATH=tests/pathc/netguard_site: installs pathc.netguard first."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))))
from pathc import netguard  # noqa: E402

netguard.install()

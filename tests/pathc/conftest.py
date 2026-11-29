"""Every path C test runs with the network blocked (pathc.netguard), in this process and in any child Python started
with child_env(). The guard is installed at import, before any test module is collected."""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO)
sys.path.insert(1, os.path.join(REPO, "pipeline"))
from pathc import netguard  # noqa: E402

netguard.install()
child_env = netguard.child_env

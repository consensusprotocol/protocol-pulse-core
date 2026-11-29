"""Run pathc.build for a proof with the network cut except the local Ollama (pathc.netguard.install_local_only).
  python3 -B pathc/tools/run_proof.py <pathc.build arguments>"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from pathc import netguard  # noqa: E402

netguard.install_local_only()
from pathc import build  # noqa: E402

sys.exit(build.main(sys.argv[1:]))

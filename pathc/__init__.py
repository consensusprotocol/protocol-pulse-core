"""Path C (story-first). Importing the package puts the pipeline's flat module folders on sys.path (as the builder's
drivers do), so every pathc module can import eligibility, package, providers, ... by name."""
import os
import sys

_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for _p in ("pipeline", os.path.join("tests", "select_by_id"), os.path.join("tests", "package")):
    if os.path.join(_REPO, _p) not in sys.path:
        sys.path.append(os.path.join(_REPO, _p))

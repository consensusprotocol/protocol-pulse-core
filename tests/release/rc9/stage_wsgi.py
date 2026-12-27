"""WSGI entry for a short-lived staging waitress: schedulers stubbed first."""
import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pp_sandbox  # noqa
app = pp_sandbox.load_app().app

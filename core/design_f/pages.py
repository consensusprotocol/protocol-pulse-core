"""Pages that need nothing from their old handler."""
from flask import abort, render_template


def show(template):
    """The page alone: the old handler reads a price from the network that the page no longer shows."""
    return render_template(template)


def never_built():
    """An address whose page was never made answered with an empty shell; now it is our "not found" page."""
    abort(404)

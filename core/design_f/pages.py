"""Pages that need nothing from their old handler."""
from flask import abort, current_app, render_template
from flask_login import current_user


def show(template):
    """The page alone: the old handler reads a price from the network that the page no longer shows."""
    return render_template(template)


def operators(endpoint):
    """A tool in the admin look that the old site shows to everybody: now to a signed-in administrator only."""
    if not getattr(current_user, 'is_admin', False):
        abort(404)
    return current_app.view_functions[endpoint].__wrapped__()


def never_built():
    """An address whose page was never made answered with an empty shell; now it is our "not found" page."""
    abort(404)

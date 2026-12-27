"""Pages that need nothing from their old handler, or only its result."""
import inspect

from flask import abort, current_app, make_response, render_template
from flask_login import current_user


def _old(endpoint):
    """The answer of the handler below the decorators."""
    return inspect.unwrap(current_app.view_functions[endpoint])()


def show(template):
    """The page alone: the old handler reads a price from the network that the page no longer shows."""
    return render_template(template)


def operators(endpoint):
    """A tool in the admin look that the old site shows to everybody: now to a signed-in administrator only."""
    if not getattr(current_user, 'is_admin', False):
        abort(404)
    return _old(endpoint)


def unsubscribe():
    """The old handler takes the address off the list; this draws what came of it."""
    status = make_response(_old('pages.newsletter_unsubscribe')).status_code
    return render_template('unsubscribe.html', done=status == 200), status


def set_password():
    """The old handler checks and saves the password and sends the person on. It returns its page, as text, only when there is something left to do."""
    answer = _old('auth.set_password')
    return render_template('set_password.html') if isinstance(answer, str) else answer


def never_built():
    """An address whose page was never made answered with an empty shell; now it is our "not found" page."""
    abort(404)

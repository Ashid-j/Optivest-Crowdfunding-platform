from functools import wraps

from django.shortcuts import redirect


def _login_check(view, session_key, login_page):
    """Run the view only if session_key is set; otherwise go to login_page."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.session.get(session_key):
            return redirect(login_page)
        return view(request, *args, **kwargs)

    return wrapper


def admin_required(view):
    """Open the page only for a logged-in Optivest admin."""
    return _login_check(view, "adminloggedin", "adminlogin")


def founder_required(view):
    """Open the page only for a logged-in founder."""
    return _login_check(view, "founderloggedin", "userlogin")


def backer_required(view):
    """Open the page only for a logged-in backer."""
    return _login_check(view, "backerloggedin", "userlogin")

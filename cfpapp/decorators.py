from functools import wraps

from django.shortcuts import redirect


def admin_required(view):
    """Open the page only for a logged-in Optivest admin.

    Anyone else is sent to the admin login page.
    """

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.session.get("adminloggedin"):
            return redirect("adminlogin")
        return view(request, *args, **kwargs)

    return wrapper

from functools import wraps

from django.contrib import messages
from django.contrib.auth import logout
from django.shortcuts import redirect

from .models import Backer, Founder


def admin_required(view):
    """Open the page only for a logged-in admin (a Django staff account)."""

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated or not request.user.is_staff:
            return redirect("adminlogin")
        return view(request, *args, **kwargs)

    return wrapper


def _profile_required(view, model, name):
    """Open the page only if the logged-in user has an active profile of this model.

    The view can then use the profile as request.founder or request.backer.
    """

    @wraps(view)
    def wrapper(request, *args, **kwargs):
        if not request.user.is_authenticated:
            return redirect("userlogin")
        profile = model.objects.filter(user=request.user).first()
        if profile is None:
            return redirect("userlogin")
        if profile.status == "Blocked":
            logout(request)
            messages.error(request, "Your account is blocked. Please contact the admin.")
            return redirect("userlogin")
        setattr(request, name, profile)
        return view(request, *args, **kwargs)

    return wrapper


def founder_required(view):
    """Open the page only for a logged-in founder who is not blocked."""
    return _profile_required(view, Founder, "founder")


def backer_required(view):
    """Open the page only for a logged-in backer who is not blocked."""
    return _profile_required(view, Backer, "backer")

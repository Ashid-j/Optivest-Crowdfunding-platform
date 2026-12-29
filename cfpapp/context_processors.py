from .models import Backer, Founder


def backer_context(request):
    backer = None
    if request.user.is_authenticated:
        backer = Backer.objects.filter(user=request.user).first()
    return {'logged_in_backer': backer}


def founder_context(request):
    founder = None
    if request.user.is_authenticated:
        founder = Founder.objects.filter(user=request.user).first()
    return {'logged_in_founder': founder}


def admin_context(request):
    if request.user.is_authenticated and request.user.is_staff:
        return {'logged_in_admin': request.user}
    return {}

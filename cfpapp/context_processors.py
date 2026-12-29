from .models import Backer, Founder, AdminProfile

def backer_context(request):
    backer = None
    if request.session.get("backeremail"):
        try:
            backer = Backer.objects.get(email=request.session["backeremail"])
        except Backer.DoesNotExist:
            pass
    return {'logged_in_backer': backer}

def founder_context(request):
    founder = None
    if request.session.get("founderemail"):
        try:
            founder = Founder.objects.get(email=request.session["founderemail"])
        except Founder.DoesNotExist:
            pass
    return {'logged_in_founder': founder}


def admin_context(request):
    if request.session.get('adminemail'):
        try:
            admin = AdminProfile.objects.get(email=request.session['adminemail'])
            return {'logged_in_admin': admin}
        except AdminProfile.DoesNotExist:
            pass
    return {}
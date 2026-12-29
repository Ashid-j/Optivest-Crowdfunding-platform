from django.shortcuts import render,redirect
from django.contrib import messages
from .decorators import admin_required, backer_required, founder_required
from .models import AdminProfile, Founder, Backer, Campaign, Category, Pledge, Investment, Startup, RewardTier
from django.db.models import Sum
from django.shortcuts import redirect, get_object_or_404
from decimal import Decimal, InvalidOperation
from django.db.models import F, Sum


# Create your views here.
def index(request):
    # Render the index page
    return render(request, 'cfpapp/index.html')

def adminlogin(request):
    if request.method=="POST":
        #fetch the form data
        email=request.POST.get("email")
        password=request.POST.get("password")

        #check if input matches with row in AddminProfile table
        try:
            adminprofileobj=AdminProfile.objects.get(email=email,password=password)
            request.session['adminemail']=email
            request.session['adminpassword']=password
            request.session['adminloggedin']=True
            return redirect("adminhome")
        except AdminProfile.DoesNotExist:
            messages.error(request,"Invalid email or password")
    return render(request,'cfpapp/adminlogin.html')

@admin_required
def adminhome(request):
    total_users = Founder.objects.count() + Backer.objects.count()
    active_campaigns = Campaign.objects.filter(status='approved').count()
    pending_approvals = Campaign.objects.filter(status='pending').count()
    return render(request, 'cfpapp/adminhome.html', {
        'total_users': total_users,
        'active_campaigns': active_campaigns,
        'pending_approvals': pending_approvals,
    })

def adminlogout(request):
    #Clears the session data
    request.session.flush()
    messages.success(request,"You have logged out, login again")

    #redirect to adminlogin page with a msg
    return redirect("adminlogin")

def adminchangepassword(request):
    # Check if user is logged in
    if not request.session.get("adminloggedin"):  
        return redirect("adminlogin")

    if request.method == "POST":
        # Get logged-in user's regno
        email = request.session.get("adminemail")  
        currentpassword = request.POST["currentpassword"]
        newpassword = request.POST["newpassword"]
        try:
            adminobj = AdminProfile.objects.get(email=email)
            # Verify current password without hashing
            if currentpassword == request.session.get("adminpassword"): 
                # Directly update new password
                adminobj.password = newpassword  
                adminobj.save()
                messages.success(request, "Password changed successfully!")
                return redirect("adminlogin")
            else:
                messages.error(request, "Current password is invalid.")
        except AdminProfile.DoesNotExist:
            messages.error(request, "This admin  does not exist.")
    return render(request, "cfpapp/adminchangepassword.html")


@admin_required
def founderlist(request):
    founders = Founder.objects.all()
    return render(request, 'cfpapp/founderlist.html', {'founders': founders})

@admin_required
def blockfounder(request, id):
    founder = get_object_or_404(Founder, id=id)
    founder.status = "Blocked"
    founder.save()
    return redirect('founderlist')

@admin_required
def unblockfounder(request, id):
    founder = get_object_or_404(Founder, id=id)
    founder.status = "Active"
    founder.save()
    return redirect('founderlist')


@admin_required
def backerlist(request):
    backers = Backer.objects.all()
    return render(request, 'cfpapp/backerlist.html', {'backers': backers})

@admin_required
def blockbacker(request, id):
    backer = get_object_or_404(Backer, id=id)
    backer.status = "Blocked"
    backer.save()
    return redirect('backerlist')

@admin_required
def unblockbacker(request, id):
    backer = get_object_or_404(Backer, id=id)
    backer.status = "Active"
    backer.save()
    return redirect('backerlist')


@admin_required
def category(request):
    message = None
    if request.method == 'POST': 
        name = request.POST.get('name')
        categorytype = request.POST.get('type')

        if name and categorytype in ['reward', 'equity']:
            # Check if category already exists
            category = Category.objects.get_or_create(name=name, type=categorytype)
            if category:
                message = f"Category '{name}' added successfully!"
            else:
                message = f"Category '{name}' already exists."
        else:
            message = "Please provide valid data."

    categories = Category.objects.all().order_by('type', 'name')
    return render(request, 'cfpapp/category.html', {'message': message,  'categories': categories})

@admin_required
def editcategory(request, id):
    try:
        category = Category.objects.get(id=id)
    except Category.DoesNotExist:
        messages.error(request, "Category not found.")
        return redirect('category')

    if request.method == 'POST':
        name = request.POST.get('name')
        categorytype = request.POST.get('type')

        if name and categorytype in ['reward', 'equity']:
            category.name = name
            category.type = categorytype
            category.save()
            messages.success(request, "Category updated successfully!")
            return redirect('category')
        else:
            messages.error(request, "Please provide valid data.")

    return render(request, 'cfpapp/editcategory.html', {'category': category})

@admin_required
def deletecategory(request, id):
    try:
        category = Category.objects.get(id=id)
        category.delete()
        messages.success(request, "Category deleted successfully!")
    except Category.DoesNotExist:
        messages.error(request, "Category not found.")
    return redirect('category')

from datetime import date

@admin_required
def admincampaigns(request):
    today = date.today()

    pending_campaigns = Campaign.objects.filter(status='pending', deadline__gte=today)
    approved_campaigns = Campaign.objects.filter(status='approved', deadline__gte=today)
    rejected_campaigns = Campaign.objects.filter(status='rejected', deadline__gte=today)

    return render(request, 'cfpapp/admincampaigns.html', {
        'pending_campaigns': pending_campaigns,
        'approved_campaigns': approved_campaigns,
        'rejected_campaigns': rejected_campaigns,
    })

@admin_required
def rejectcampaign(request, id):
    campaign = get_object_or_404(Campaign, id=id)
    
    if request.method == 'POST':
        message = request.POST.get('rejection_message')
        campaign.status = 'rejected'
        campaign.rejection_message = message
        campaign.save()
        messages.success(request, "Campaign rejected and feedback sent to founder.")
        return redirect('admincampaigns')  # or wherever your admin goes next

    return render(request, 'cfpapp/rejectcampaign.html', {'campaign': campaign})


@admin_required
def approvecampaign(request, id):
    campaign = Campaign.objects.get(id=id)
    campaign.status = 'approved'
    campaign.save()
    return redirect('admincampaigns')

@admin_required
def admincontributions(request):
    campaigns = Campaign.objects.all()
    selected_campaign_id = request.GET.get('campaign')
    selected_backer_name = request.GET.get('backer')

    pledges = Pledge.objects.all().select_related('campaign', 'backer')
    investments = Investment.objects.all().select_related('campaign', 'backer')

    if selected_campaign_id and selected_campaign_id != 'all':
        pledges = pledges.filter(campaign__id=selected_campaign_id)
        investments = investments.filter(campaign__id=selected_campaign_id)

    if selected_backer_name:
        pledges = pledges.filter(backer__name__icontains=selected_backer_name)
        investments = investments.filter(backer__name__icontains=selected_backer_name)

    return render(request, 'cfpapp/admincontributions.html', {
        'pledges': pledges,
        'investments': investments,
        'campaigns': campaigns,
        'selected_campaign': selected_campaign_id,
        'selected_backer': selected_backer_name
    })


#Login AND logout view function for both the users
def userlogin(request):
    if request.method == 'POST':
        email = request.POST.get("email")
        password = request.POST.get("password")

        # Check if email exists in Founder model
        if Founder.objects.filter(email=email).exists():
            founderobj = Founder.objects.get(email=email)
            if founderobj.password == password:  # Use check_password if passwords are hashed
                if founderobj.status == "Blocked":
                    messages.error(request, "Your Founder account is blocked. Please contact the admin.")
                    return redirect("userlogin")
                else:
                    request.session['founderemail'] = email
                    request.session['founderpassword'] = password
                    request.session['founderloggedin'] = True
                    return redirect("founderhome")
            else:
                messages.error(request, "Invalid password for Founder")
                return redirect("userlogin")

        # Check if email exists in Backer model
        elif Backer.objects.filter(email=email).exists():
            backerobj = Backer.objects.get(email=email)
            if backerobj.password == password:  # Use check_password if passwords are hashed
                if backerobj.status == "Blocked":
                    messages.error(request, "Your Backer account is blocked. Please contact the admin.")
                    return redirect("userlogin")
                else:
                    request.session['backeremail'] = email
                    request.session['backerpassword'] = password
                    request.session['backerloggedin'] = True
                    return redirect("backerhome")
            else:
                messages.error(request, "Invalid password for Backer")
                return redirect("userlogin")
        else:
            messages.error(request, "No account found with this email")
            return redirect("userlogin")

    return render(request, 'cfpapp/userlogin.html')
    
def userlogout(request):
    #Clears the session data
    request.session.flush()
    messages.success(request,"You have logged out, login again")

    #redirect to adminlogin page with a msg
    return redirect("userlogin")
 
# Sign-up view for Founder
def foundersignup(request):
    if request.method == "POST":
        #check for the form is filled or not
        email=request.POST.get("email")
        name=request.POST.get("name")
        password=request.POST.get("password")
        confirmpassword=request.POST.get("confirmpassword")
        phno=request.POST.get("phno")

        #check for duplicate email signups, if the email already exist then print a msg
        if Founder.objects.filter(email=email).exists():
            messages.error(request, "Email already exists. Please use a different email.")
        #Check entered passwoerd are matching or not
        elif password != confirmpassword:
            messages.error(request, "Passwords do not match!")
        else:
            # Create a new Founder user
            founderobj=Founder(email=email, name=name, password=password, phno=phno,)
            founderobj.save()
            messages.success(request,"Account Created successfully")
    return render(request, 'cfpapp/foundersignup.html')

def founderhome(request):
    if not request.session.get("founderloggedin"):
        return redirect("userlogin")

    founder = Founder.objects.get(email=request.session['founderemail'])

    campaigns = Campaign.objects.filter(founder=founder)
    total_campaigns = campaigns.count()
    total_raised = sum(c.amount_raised for c in campaigns)
    total_contributors = Pledge.objects.filter(campaign__in=campaigns).count() + Investment.objects.filter(campaign__in=campaigns).count()

    context = {
        'founder': founder,
        'total_campaigns': total_campaigns,
        'total_raised': total_raised,
        'total_contributors': total_contributors,
    }
    return render(request, 'cfpapp/founderhome.html', context)

#change password for Founder
def founderchangepassword(request):
    # Check if user is logged in
    if not request.session.get("founderloggedin"):  
        return redirect("userlogin")

    if request.method == "POST":
        # Get logged-in user's regno
        email = request.session.get("founderemail")  
        currentpassword = request.POST["currentpassword"]
        newpassword = request.POST["newpassword"]
        try:
            founderobj = Founder.objects.get(email=email)
            # Verify current password without hashing
            if currentpassword == request.session.get("founderpassword"): 
                # Directly update new password
                founderobj.password = newpassword  
                founderobj.save()
                messages.success(request, "Password changed successfully!")
                return redirect("userlogin")
            else:
                messages.error(request, "Current password is invalid.")
        except Founder.DoesNotExist:
            messages.error(request, "This admin  does not exist.")
    return render(request, "cfpapp/founderchangepassword.html")

@founder_required
def startup(request):
    founder = Founder.objects.get(email=request.session['founderemail'])

    startup = Startup.objects.filter(founder=founder).first()

    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        foundedyear = request.POST.get('foundedyear')
        location = request.POST.get('location')
        startup_type = request.POST.get('startup_type')

        if startup:
            startup.name = name
            startup.description = description
            startup.foundedyear = foundedyear
            startup.location = location
            startup.startup_type = startup_type
            startup.save()
        else:
            Startup.objects.create(
                founder=founder,
                name=name,
                description=description,
                foundedyear=foundedyear,
                location=location,
                startup_type=startup_type
            )
        return redirect('startup')

    return render(request, 'cfpapp/startup.html', {
        'startup': startup
    })


def createcampaign(request):
    if not request.session.get('founderloggedin'):
        messages.error(request, "You must be logged in as a Founder to create a campaign.")
        return redirect('userlogin')
    return render(request, 'cfpapp/createcampaign.html')

@founder_required
def rewardcampaign(request):
    categories = Category.objects.filter(type='reward')
    today = date.today().isoformat()  # For HTML input min value

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        goal_amount = request.POST.get('goal_amount')
        deadline = request.POST.get('deadline')
        category_id = request.POST.get('category')

        try:
            if not deadline or date.fromisoformat(deadline) <= date.today():
                messages.error(request, "Deadline must be a future date.")
                return render(request, 'cfpapp/rewardcampaign.html', {
                    'categories': categories,
                    'today': today
                })

            founder = Founder.objects.get(email=request.session['founderemail'])
            category = Category.objects.get(id=category_id)

            campaign = Campaign(
                founder=founder,
                title=title,
                description=description,
                goal_amount=goal_amount,
                deadline=deadline,
                category=category,
                funding_type='reward'
            )
            campaign.save()
            messages.success(request, "Reward-Based Campaign Created Successfully!")
            return redirect('foundermycampaigns')
        except Exception as e:
            messages.error(request, f"Error: {e}")

    return render(request, 'cfpapp/rewardcampaign.html', {
        'categories': categories,
        'today': today
    })

@founder_required
def equitycampaign(request):
    categories = Category.objects.filter(type='equity')
    today = date.today().isoformat()  # For HTML min attribute

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        goal_amount = request.POST.get('goal_amount')
        equity_offered = request.POST.get('equity_offered')
        deadline = request.POST.get('deadline')
        max_backers = request.POST.get('max_backers')
        category_id = request.POST.get('category')

        try:
            if not deadline or date.fromisoformat(deadline) <= date.today():
                messages.error(request, "Deadline must be a future date.")
                return render(request, 'cfpapp/equitycampaign.html', {
                    'categories': categories,
                    'today': today
                })

            founder = Founder.objects.get(email=request.session['founderemail'])
            category = Category.objects.get(id=category_id)

            campaign = Campaign(
                founder=founder,
                title=title,
                description=description,
                goal_amount=goal_amount,
                equity_offered=equity_offered,
                deadline=deadline,
                category=category,
                funding_type='equity',
                max_backers=max_backers
            )
            campaign.save()
            messages.success(request, "Equity-Based Campaign Created Successfully!")
            return redirect('foundermycampaigns')
        except Exception as e:
            messages.error(request, f"Error: {e}")

    return render(request, 'cfpapp/equitycampaign.html', {
        'categories': categories,
        'today': today  # Pass to template for input min value
    })


@founder_required
def rewardtier(request, id):
    campaign = get_object_or_404(Campaign, id=id, founder__email=request.session['founderemail'])

    # Check: only allow adding reward tiers for reward-based campaigns
    if campaign.funding_type != 'reward':
        return redirect('foundermycampaigns')

    if request.method == 'POST':
        title = request.POST.get('title')
        amount_required = request.POST.get('amount_required')

        RewardTier.objects.create(
            campaign=campaign,
            title=title,
            amount_required=amount_required
        )
        return redirect('foundermycampaigns')

    return render(request, 'cfpapp/rewardtier.html', {'campaign': campaign})


def foundermycampaigns(request):
    if not request.session.get('founderloggedin'):
        messages.error(request, "You must be logged in as a Founder to view your campaigns.")
        return redirect('userlogin')

    founder_email = request.session.get('founderemail')
    try:
        founder = Founder.objects.get(email=founder_email)
        campaigns = Campaign.objects.filter(founder=founder)
        return render(request, 'cfpapp/foundermycampaigns.html', {'campaigns': campaigns})
    except Founder.DoesNotExist:
        messages.error(request, "Founder does not exist.")
        return redirect('userlogin')

@founder_required
def foundercampaigndetails(request, id):
    try:
        campaign = Campaign.objects.get(id=id, founder__email=request.session['founderemail'])
        return render(request, 'cfpapp/foundercampaigndetails.html', {'campaign': campaign})
    except Campaign.DoesNotExist:
        messages.error(request, "Campaign does not exist.")
        return redirect('foundermycampaigns')

@founder_required
def deletecampaign(request, id):
    try:
        campaign = Campaign.objects.get(id=id, founder__email=request.session['founderemail'])
        campaign.delete()
        messages.success(request, "Campaign deleted successfully!")
    except Campaign.DoesNotExist:
        messages.error(request, "Campaign does not exist.")
    return redirect('foundermycampaigns')

@founder_required
def founderallcampaigns(request):
    founder = Founder.objects.get(email=request.session['founderemail'])
    campaigns = Campaign.objects.exclude(founder=founder).filter(status='approved').filter(amount_raised__lt=F('goal_amount'))
    return render(request, 'cfpapp/founderallcampaigns.html', {'campaigns': campaigns})

@founder_required
def founderallcampaigndetails(request, id):
    campaign = Campaign.objects.get(id=id)
    reward_tiers = campaign.reward_tiers.all()

    context = {
        'campaign': campaign,
        'reward_tiers': reward_tiers,
    }
    return render(request, 'cfpapp/founderallcampaigndetails.html', context)

def foundercontributions(request):
    founder_email = request.session.get('founderemail')
    if not founder_email:
        return redirect('userlogin')

    founder = Founder.objects.get(email=founder_email)
    campaigns = Campaign.objects.filter(founder=founder)

    selected_campaign_id = request.GET.get('campaign')
    selected_backer_name = request.GET.get('backer')

    pledges = Pledge.objects.filter(campaign__in=campaigns).select_related('campaign', 'backer')
    investments = Investment.objects.filter(campaign__in=campaigns).select_related('campaign', 'backer')

    if selected_campaign_id and selected_campaign_id != 'all':
        pledges = pledges.filter(campaign__id=selected_campaign_id)
        investments = investments.filter(campaign__id=selected_campaign_id)

    if selected_backer_name:
        pledges = pledges.filter(backer__name__icontains=selected_backer_name)
        investments = investments.filter(backer__name__icontains=selected_backer_name)

    return render(request, 'cfpapp/foundercontributions.html', {
        'pledges': pledges,
        'investments': investments,
        'campaigns': campaigns,
        'selected_campaign': selected_campaign_id,
        'selected_backer': selected_backer_name
    })

@founder_required
def foundermanagerewards(request):
    founder = Founder.objects.get(email=request.session['founderemail'])
    campaigns = Campaign.objects.filter(founder=founder)
    pledges = Pledge.objects.filter(campaign__in=campaigns, reward_tier__isnull=False)

    if request.method == "POST":
        pledge_id = request.POST.get('pledge_id')
        new_status = request.POST.get('reward_status')
        pledge = get_object_or_404(pledges, id=pledge_id)
        pledge.reward_status = new_status
        pledge.save()
        return redirect('foundermanagerewards')

    context = {
        'pending_pledges': pledges.filter(reward_status='pending'),
        'shipped_pledges': pledges.filter(reward_status='shipped'),
        'delivered_pledges': pledges.filter(reward_status='delivered'),
    }
    return render(request, 'cfpapp/foundermanagerewards.html', context)


# Sign-up view for Backer
def backersignup(request):
    if request.method == "POST":
        #check for the form is filled or not
        email=request.POST.get("email")
        name=request.POST.get("name")
        password=request.POST.get("password")
        confirmpassword=request.POST.get("confirmpassword")
        phno=request.POST.get("phno")

        #check for duplicate email signups, if the email already exist then print a msg
        if Backer.objects.filter(email=email).exists():
            messages.error(request, "Email already exists. Please use a different email.")
        #Check entered passwoerd are matching or not
        elif password != confirmpassword:
            messages.error(request, "Passwords do not match!")
        else:
            # Create a new Founder user
            backerobj=Backer(email=email, name=name, password=password, phno=phno,)
            backerobj.save()
            messages.success(request,"Account Created successfully")
    return render(request, 'cfpapp/backersignup.html')

#Dashboard for Backer
from django.db.models import Sum

def backerhome(request):
    if not request.session.get("backerloggedin"):
        return redirect("userlogin")

    backer = Backer.objects.get(email=request.session['backeremail'])

    pledge_sum = Pledge.objects.filter(backer=backer).aggregate(Sum("amount"))["amount__sum"] or 0
    investment_sum = Investment.objects.filter(backer=backer).aggregate(Sum("amount_invested"))["amount_invested__sum"] or 0
    total_invested = pledge_sum + investment_sum

    campaigns_backed = (
        Pledge.objects.filter(backer=backer).values("campaign").distinct().count()
        + Investment.objects.filter(backer=backer).values("campaign").distinct().count()
    )

    rewards_earned = Pledge.objects.filter(backer=backer, reward_tier__isnull=False).count()

    return render(request, "cfpapp/backerhome.html", {
        "logged_in_backer": backer,
        "total_invested": total_invested,
        "campaigns_backed": campaigns_backed,
        "rewards_earned": rewards_earned
    })

#change password for Backer
def backerchangepassword(request):
    # Check if user is logged in
    if not request.session.get("backerloggedin"):  
        return redirect("userlogin")

    if request.method == "POST":
        # Get logged-in user's regno
        email = request.session.get("backeremail")  
        currentpassword = request.POST["currentpassword"]
        newpassword = request.POST["newpassword"]
        try:
            backerobj = Backer.objects.get(email=email)
            # Verify current password without hashing
            if currentpassword == request.session.get("backerpassword"): 
                # Directly update new password
                backerobj.password = newpassword  
                backerobj.save()
                messages.success(request, "Password changed successfully!")
                return redirect("userlogin")
            else:
                messages.error(request, "Current password is invalid.")
        except Backer.DoesNotExist:
            messages.error(request, "This admin  does not exist.")
    return render(request, "cfpapp/backerchangepassword.html")

#Campaigns list for Backers
@backer_required
def backercampaigns(request):
    funding_type = request.GET.get('funding_type')
    
    if funding_type:
        campaigns = Campaign.objects.filter(funding_type=funding_type, status='approved')
    else:
        campaigns = Campaign.objects.filter(status='approved')

    return render(request, 'cfpapp/backercampaigns.html', {'campaigns': campaigns})

@backer_required
def backercampaigndetails(request, id):
    campaign = get_object_or_404(Campaign, id=id)
    
    # For reward campaigns, get reward tiers
    reward_tiers = None
    if campaign.funding_type == 'reward':
        reward_tiers = RewardTier.objects.filter(campaign=campaign)

    return render(request, 'cfpapp/backercampaigndetails.html', {
        'campaign': campaign,
        'reward_tiers': reward_tiers
    })

@backer_required
def fundcampaign(request, id):
    campaign = get_object_or_404(Campaign, id=id)
    
    # Get the backer using session email
    backer = get_object_or_404(Backer, email=request.session['backeremail'])

    if request.method == 'POST':
        try:
            amount = Decimal(request.POST.get('amount'))
            if amount <= 0:
                raise ValueError("Invalid amount")
        except (TypeError, ValueError, InvalidOperation):
            return render(request, 'cfpapp/fundcampaign.html', {
                'campaign': campaign,
                'error': 'Please enter a valid funding amount.'
            })

        if campaign.funding_type == 'reward':
            # Automatically assign reward tier based on amount
            reward = campaign.reward_tiers.filter(
                amount_required__lte=amount
            ).order_by('-amount_required').first()

            Pledge.objects.create(
                backer=backer,
                campaign=campaign,
                amount=amount,
                reward_tier=reward
            )
        else:
            # Equity-based funding calculation
            equity = float(amount / campaign.goal_amount) * campaign.equity_offered
            Investment.objects.create(
                backer=backer,
                campaign=campaign,
                amount_invested=amount,
                equity_percentage=equity
            )

        # Update total raised amount
        campaign.amount_raised += amount
        campaign.save()

        return redirect('backerinvestments')

    return render(request, 'cfpapp/fundcampaign.html', {'campaign': campaign})

@backer_required
def backerinvestments(request):
    backer = Backer.objects.get(email=request.session['backeremail'])

    reward_investments = Pledge.objects.filter(backer=backer).select_related('campaign', 'reward_tier')
    equity_investments = Investment.objects.filter(backer=backer).select_related('campaign')

    context = {
        'reward_investments': reward_investments,
        'equity_investments': equity_investments
    }
    return render(request, 'cfpapp/backerinvestments.html', context)

# views.py
@backer_required
def backerrewardtracker(request):
    backer = Backer.objects.get(email=request.session['backeremail'])
    pledges = Pledge.objects.filter(backer=backer).select_related('campaign', 'reward_tier')
    return render(request, 'cfpapp/backerrewardtracker.html', {'pledges': pledges})



def demo(request):
    # This is a demo view that can be used for testing purposes
    return render(request, 'cfpapp/demo.html')


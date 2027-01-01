from django.shortcuts import render,redirect
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import transaction
from django.views.decorators.http import require_POST
from .decorators import admin_required, backer_required, founder_required
from .models import Founder, Backer, Campaign, Category, Pledge, Investment, Startup, RewardTier, CampaignUpdate
from django.db.models import Sum
from django.shortcuts import redirect, get_object_or_404
from decimal import Decimal, InvalidOperation
from django.db.models import F, Q, Sum


# Create your views here.
def index(request):
    # Render the index page
    return render(request, 'cfpapp/index.html')

def adminlogin(request):
    if request.method == "POST":
        # authenticate() checks the password against the hashed one
        user = authenticate(
            request,
            username=request.POST.get("email", "").strip(),
            password=request.POST.get("password", ""),
        )
        if user is not None and user.is_staff:
            login(request, user)
            return redirect("adminhome")
        messages.error(request, "Invalid login details")
    return render(request, 'cfpapp/adminlogin.html')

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
    logout(request)
    messages.success(request,"You have logged out, login again")

    #redirect to adminlogin page with a msg
    return redirect("adminlogin")

def _change_password(request, template, login_page):
    """Shared by the admin, founder and backer change password pages."""
    if request.method == "POST":
        user = request.user
        newpassword = request.POST.get("newpassword", "")
        if not user.check_password(request.POST.get("currentpassword", "")):
            messages.error(request, "Current password is invalid.")
        else:
            try:
                validate_password(newpassword, user)
            except ValidationError as error:
                for text in error.messages:
                    messages.error(request, text)
            else:
                user.set_password(newpassword)
                user.save()
                logout(request)
                messages.success(request, "Password changed successfully! Please log in again.")
                return redirect(login_page)
    return render(request, template)

@admin_required
def adminchangepassword(request):
    return _change_password(request, "cfpapp/adminchangepassword.html", "adminlogin")


@admin_required
def founderlist(request):
    founders = Founder.objects.all()
    return render(request, 'cfpapp/founderlist.html', {'founders': founders})

@admin_required
@require_POST
def blockfounder(request, id):
    founder = get_object_or_404(Founder, id=id)
    founder.status = "Blocked"
    founder.save()
    return redirect('founderlist')

@admin_required
@require_POST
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
@require_POST
def blockbacker(request, id):
    backer = get_object_or_404(Backer, id=id)
    backer.status = "Blocked"
    backer.save()
    return redirect('backerlist')

@admin_required
@require_POST
def unblockbacker(request, id):
    backer = get_object_or_404(Backer, id=id)
    backer.status = "Active"
    backer.save()
    return redirect('backerlist')


@admin_required
def category(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        categorytype = request.POST.get('type')

        if name and categorytype in ['reward', 'equity']:
            # Check if category already exists, ignoring capital letters
            if Category.objects.filter(name__iexact=name, type=categorytype).exists():
                messages.error(request, f"Category '{name}' already exists.")
            else:
                Category.objects.create(name=name, type=categorytype)
                messages.success(request, f"Category '{name}' added successfully!")
        else:
            messages.error(request, "Please provide valid data.")

    categories = Category.objects.all().order_by('type', 'name')
    return render(request, 'cfpapp/category.html', {'categories': categories})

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
@require_POST
def deletecategory(request, id):
    try:
        category = Category.objects.get(id=id)
        category.delete()
        messages.success(request, "Category deleted successfully!")
    except Category.DoesNotExist:
        messages.error(request, "Category not found.")
    return redirect('category')

from datetime import date, timedelta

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
    if campaign.has_payments:
        messages.error(request, "This campaign has payments, so it cannot be rejected.")
        return redirect('admincampaigns')

    if request.method == 'POST':
        message = request.POST.get('rejection_message')
        campaign.status = 'rejected'
        campaign.rejection_message = message
        campaign.save()
        messages.success(request, "Campaign rejected and feedback sent to founder.")
        return redirect('admincampaigns')  # or wherever your admin goes next

    return render(request, 'cfpapp/rejectcampaign.html', {'campaign': campaign})


@admin_required
@require_POST
def approvecampaign(request, id):
    campaign = get_object_or_404(Campaign, id=id)
    campaign.status = 'approved'
    campaign.save()
    return redirect('admincampaigns')

@admin_required
def admincontributions(request):
    campaigns = Campaign.objects.all()
    selected_campaign_id = request.GET.get('campaign')
    selected_backer_name = request.GET.get('backer', '').strip()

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
        # authenticate() checks the password against the hashed one
        user = authenticate(
            request,
            username=request.POST.get("email", "").strip().lower(),
            password=request.POST.get("password", ""),
        )
        founder = Founder.objects.filter(user=user).first() if user else None
        backer = Backer.objects.filter(user=user).first() if user else None
        profile = founder or backer

        if profile is None:
            messages.error(request, "Invalid email or password")
        elif profile.status == "Blocked":
            messages.error(request, "Your account is blocked. Please contact the admin.")
        else:
            login(request, user)
            return redirect("founderhome" if founder else "backerhome")
        return redirect("userlogin")

    return render(request, 'cfpapp/userlogin.html')
    
def userlogout(request):
    logout(request)
    messages.success(request,"You have logged out, login again")

    #redirect to userlogin page with a msg
    return redirect("userlogin")
 
def _sign_up(request, profile_model, template):
    """Shared by the founder and backer sign-up pages."""
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        name = request.POST.get("name", "").strip()
        password = request.POST.get("password", "")
        phno = request.POST.get("phno", "").strip()
        user = User(username=email, email=email, first_name=name)

        if not (email and name and password and phno):
            messages.error(request, "Please fill in every field.")
        elif User.objects.filter(username=email).exists():
            messages.error(request, "Email already exists. Please use a different email.")
        elif password != request.POST.get("confirmpassword"):
            messages.error(request, "Passwords do not match!")
        else:
            try:
                validate_password(password, user)
            except ValidationError as error:
                for text in error.messages:
                    messages.error(request, text)
            else:
                # Save both records, or neither if something goes wrong
                with transaction.atomic():
                    user.set_password(password)
                    user.save()
                    profile_model.objects.create(user=user, email=email, name=name, phno=phno)
                messages.success(request, "Account Created successfully")
    return render(request, template)

# Sign-up view for Founder
def foundersignup(request):
    return _sign_up(request, Founder, 'cfpapp/foundersignup.html')

@founder_required
def founderhome(request):
    founder = request.founder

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
@founder_required
def founderchangepassword(request):
    return _change_password(request, "cfpapp/founderchangepassword.html", "userlogin")

@founder_required
def startup(request):
    startup = Startup.objects.filter(founder=request.founder).first()
    show_form = startup is None or 'edit' in request.GET
    error = None

    if request.method == 'POST':
        # Update the founder's startup, or start a new one
        startup = startup or Startup(founder=request.founder)
        startup.name = request.POST.get('name', '').strip()
        startup.description = request.POST.get('description', '').strip()
        startup.foundedyear = request.POST.get('foundedyear') or None  # blank is allowed
        startup.location = request.POST.get('location', '').strip()
        startup.startup_type = request.POST.get('startup_type', '').strip()

        try:
            # Check the values before saving; clean() is in models.py
            startup.clean_fields()
            startup.clean()
            startup.save()
            return redirect('startup')
        except ValidationError as problem:
            # Show the form again, with what the founder typed
            error = ' '.join(problem.messages)
            show_form = True

    return render(request, 'cfpapp/startup.html', {
        'startup': startup,
        'show_form': show_form,
        'error': error,
        'this_year': date.today().year
    })


@founder_required
def createcampaign(request):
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

            founder = request.founder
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
            # Check the values before saving; clean() is in models.py
            campaign.clean_fields()
            campaign.clean()
            campaign.save()
            messages.success(request, "Reward-Based Campaign Created Successfully!")
            return redirect('foundermycampaigns')
        except ValidationError as error:
            for text in error.messages:
                messages.error(request, text)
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

            founder = request.founder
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
            # Check the values before saving; clean() is in models.py
            campaign.clean_fields()
            campaign.clean()
            campaign.save()
            messages.success(request, "Equity-Based Campaign Created Successfully!")
            return redirect('foundermycampaigns')
        except ValidationError as error:
            for text in error.messages:
                messages.error(request, text)
        except Exception as e:
            messages.error(request, f"Error: {e}")

    return render(request, 'cfpapp/equitycampaign.html', {
        'categories': categories,
        'today': today  # Pass to template for input min value
    })


@founder_required
def rewardtier(request, id):
    campaign = get_object_or_404(Campaign, id=id, founder=request.founder)

    # Check: only allow adding reward tiers for reward-based campaigns
    if campaign.funding_type != 'reward':
        return redirect('foundermycampaigns')

    error = None
    if request.method == 'POST':
        tier = RewardTier(
            campaign=campaign,
            title=request.POST.get('title', '').strip(),
            amount_required=request.POST.get('amount_required')
        )
        try:
            # Check the values before saving; clean() is in models.py
            tier.clean_fields()
            tier.clean()
            tier.save()
            return redirect('foundermycampaigns')
        except ValidationError as problem:
            error = ' '.join(problem.messages)

    return render(request, 'cfpapp/rewardtier.html', {'campaign': campaign, 'error': error})


@founder_required
def foundermycampaigns(request):
    campaigns = Campaign.objects.filter(founder=request.founder)
    return render(request, 'cfpapp/foundermycampaigns.html', {'campaigns': campaigns})

@founder_required
def foundercampaigndetails(request, id):
    try:
        campaign = Campaign.objects.get(id=id, founder=request.founder)
        return render(request, 'cfpapp/foundercampaigndetails.html', {'campaign': campaign})
    except Campaign.DoesNotExist:
        messages.error(request, "Campaign does not exist.")
        return redirect('foundermycampaigns')

@founder_required
def editcampaign(request, id):
    campaign = get_object_or_404(Campaign, id=id, founder=request.founder)
    if not campaign.can_edit:
        messages.error(request, "This campaign can no longer be edited.")
        return redirect('foundercampaigndetails', id=id)

    categories = Category.objects.filter(type=campaign.funding_type).order_by('name')
    deadline = campaign.deadline.isoformat()

    if request.method == 'POST':
        campaign.title = request.POST.get('title', '').strip()
        campaign.description = request.POST.get('description', '').strip()
        campaign.goal_amount = request.POST.get('goal_amount')
        category_id = request.POST.get('category', '')
        campaign.category = categories.filter(id=category_id).first() if category_id.isdecimal() else None
        if campaign.funding_type == 'equity':
            campaign.equity_offered = request.POST.get('equity_offered')
            campaign.max_backers = request.POST.get('max_backers')
        deadline = request.POST.get('deadline', '')

        try:
            campaign.deadline = deadline
            # Check the values before saving; clean() is in models.py
            campaign.clean_fields()
            campaign.clean()
            if campaign.deadline <= date.today():
                raise ValidationError("Deadline must be a future date.")
            if campaign.category is None:
                raise ValidationError("Please choose a category.")

            # The admin has to check the new version, so the old feedback goes
            campaign.status = 'pending'
            campaign.rejection_message = None
            campaign.save()
            messages.success(request, "Campaign saved and sent to the admin for approval.")
            return redirect('foundercampaigndetails', id=id)
        except ValidationError as error:
            for text in error.messages:
                messages.error(request, text)

    return render(request, 'cfpapp/editcampaign.html', {
        'campaign': campaign,
        'categories': categories,
        'deadline': deadline,
        'tomorrow': (date.today() + timedelta(days=1)).isoformat()
    })

@founder_required
@require_POST
def postupdate(request, id):
    """Post news on a campaign. Backers see it on the campaign page."""
    campaign = get_object_or_404(Campaign, id=id, founder=request.founder, status='approved')
    text = request.POST.get('update_text', '').strip()
    if text:
        CampaignUpdate.objects.create(campaign=campaign, update_text=text)
        messages.success(request, "Update posted.")
    else:
        messages.error(request, "Please write something before posting.")
    return redirect('foundercampaigndetails', id=id)

@founder_required
@require_POST
def deletecampaign(request, id):
    try:
        campaign = Campaign.objects.get(id=id, founder=request.founder)
        if campaign.has_payments:
            # Deleting it would also delete the backers' payment records
            messages.error(request, "This campaign has payments, so it cannot be deleted.")
        else:
            campaign.delete()
            messages.success(request, "Campaign deleted successfully!")
    except Campaign.DoesNotExist:
        messages.error(request, "Campaign does not exist.")
    return redirect('foundermycampaigns')

@founder_required
def founderallcampaigns(request):
    founder = request.founder
    campaigns = Campaign.objects.exclude(founder=founder).filter(status='approved').filter(amount_raised__lt=F('goal_amount'))
    return render(request, 'cfpapp/founderallcampaigns.html', {'campaigns': campaigns})

@founder_required
def founderallcampaigndetails(request, id):
    campaign = get_object_or_404(Campaign, id=id, status='approved')
    reward_tiers = campaign.reward_tiers.all()

    context = {
        'campaign': campaign,
        'reward_tiers': reward_tiers,
    }
    return render(request, 'cfpapp/founderallcampaigndetails.html', context)

@founder_required
def foundercontributions(request):
    founder = request.founder
    campaigns = Campaign.objects.filter(founder=founder)

    selected_campaign_id = request.GET.get('campaign')
    selected_backer_name = request.GET.get('backer', '').strip()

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
    founder = request.founder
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
    return _sign_up(request, Backer, 'cfpapp/backersignup.html')

#Dashboard for Backer
from django.db.models import Sum

@backer_required
def backerhome(request):
    backer = request.backer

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
@backer_required
def backerchangepassword(request):
    return _change_password(request, "cfpapp/backerchangepassword.html", "userlogin")

#Campaigns list for Backers
@backer_required
def backercampaigns(request):
    campaigns = Campaign.objects.filter(status='approved').select_related('founder', 'category')

    # Each filter is used only if the backer filled it in, so they can be combined
    search = request.GET.get('search', '').strip()
    funding_type = request.GET.get('funding_type')
    category_id = request.GET.get('category', '')

    if search:
        campaigns = campaigns.filter(Q(title__icontains=search) | Q(description__icontains=search))
    if funding_type:
        campaigns = campaigns.filter(funding_type=funding_type)
    if category_id.isdecimal():
        campaigns = campaigns.filter(category_id=category_id)

    return render(request, 'cfpapp/backercampaigns.html', {
        'campaigns': campaigns,
        'categories': Category.objects.order_by('type', 'name'),
        'search': search,
        'category_id': category_id
    })

@backer_required
def backercampaigndetails(request, id):
    campaign = get_object_or_404(Campaign, id=id, status='approved')
    
    # For reward campaigns, get reward tiers
    reward_tiers = None
    if campaign.funding_type == 'reward':
        reward_tiers = RewardTier.objects.filter(campaign=campaign)

    return render(request, 'cfpapp/backercampaigndetails.html', {
        'campaign': campaign,
        'reward_tiers': reward_tiers,
        'closed_reason': campaign.closed_reason(request.backer)
    })

@backer_required
def fundcampaign(request, id):
    backer = request.backer

    # Save the payment and the new total together, or neither.
    # select_for_update() makes a second payment wait, on databases that support it.
    with transaction.atomic():
        campaign = get_object_or_404(Campaign.objects.select_for_update(), id=id, status='approved')
        closed_reason = campaign.closed_reason(backer)
        error = None

        if request.method == 'POST' and not closed_reason:
            try:
                amount = Decimal(request.POST.get('amount', ''))
                # Refuse zero, negative amounts and anything smaller than a paisa
                valid = amount > 0 and amount == round(amount, 2)
            except InvalidOperation:
                valid = False

            if not valid:
                error = 'Please enter a valid funding amount.'
            elif amount > campaign.amount_left:
                error = f'This campaign can accept only ₹{campaign.amount_left} more.'
            else:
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
                campaign.save(update_fields=['amount_raised'])
                return redirect('backerinvestments')

    return render(request, 'cfpapp/fundcampaign.html', {
        'campaign': campaign,
        'closed_reason': closed_reason,
        'error': error
    })

@backer_required
def backerinvestments(request):
    backer = request.backer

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
    backer = request.backer
    pledges = Pledge.objects.filter(backer=backer).select_related('campaign', 'reward_tier')
    return render(request, 'cfpapp/backerrewardtracker.html', {'pledges': pledges})



def demo(request):
    # This is a demo view that can be used for testing purposes
    return render(request, 'cfpapp/demo.html')


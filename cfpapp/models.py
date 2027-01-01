from datetime import date

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models

#2. For User role profile
class Founder(models.Model):
    # The Django account used to log in; it stores the hashed password
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='founder')
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=50)
    phno=models.CharField(max_length=15)
    status = models.CharField(max_length=10, default="Active")  # Active or Blocked

#2. For User role profile
class Backer(models.Model):
    # The Django account used to log in; it stores the hashed password
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='backer')
    email = models.EmailField(unique=True)
    name = models.CharField(max_length=50)
    phno=models.CharField(max_length=15)
    status = models.CharField(max_length=10, default="Active")  # Active or Blocked

class Startup(models.Model):
    founder = models.OneToOneField(Founder, on_delete=models.CASCADE, related_name='startup')
    name = models.CharField(max_length=100)
    description = models.TextField()
    foundedyear = models.PositiveIntegerField(null=True, blank=True)
    location = models.CharField(max_length=100)
    startup_type = models.CharField(max_length=100, null=True, blank=True)

    def clean(self):
        """The founding year may be blank, but it must make sense if given."""
        this_year = date.today().year
        if self.foundedyear is not None and not 1900 <= self.foundedyear <= this_year:
            raise ValidationError(f"Founded year must be between 1900 and {this_year}.")

#3. For Categories
class Category(models.Model):
    CATEGORY_TYPE = [
    ('reward', 'Reward-Based'),
    ('equity', 'Equity-Based')
    ]

    name=models.CharField(max_length=100)
    type = models.CharField(max_length=10, choices=CATEGORY_TYPE, default='reward')

#4. For Campaign
class Campaign(models.Model):
    STATUS_CHOICES=[
        ('pending','Pending'),
        ('approved','Approved'),
        ('rejected','Rejected'),
    ]

    FUNDING_TYPE=[
        ('reward','Reward-Based'),
        ('equity','Equity-Based'),
    ]

    funding_type=models.CharField(max_length=10,choices=FUNDING_TYPE,default='reward')
    founder=models.ForeignKey(Founder, on_delete=models.CASCADE, related_name='campaigns')
    title = models.CharField(max_length=200, default="Untitled")
    description=models.TextField()
    goal_amount=models.DecimalField(max_digits=12, decimal_places=2)
    equity_offered = models.FloatField(null=True,blank=True,help_text="Applicable for equity-based campaigns only")
    max_backers = models.IntegerField(null=True, blank=True)
    amount_raised=models.DecimalField(max_digits=12, decimal_places=2, default=0)
    deadline=models.DateField()
    category=models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    status=models.CharField(max_length=20, choices=STATUS_CHOICES, default="pending")
    created_at=models.DateTimeField(auto_now_add=True)
    rejection_message = models.TextField(null=True, blank=True)

    def clean(self):
        """Check the numbers a founder enters. Django's admin pages use this too."""
        if self.goal_amount is not None and self.goal_amount <= 0:
            raise ValidationError("Goal amount must be more than 0.")
        if self.funding_type == 'equity':
            if not self.equity_offered or not 0 < self.equity_offered <= 100:
                raise ValidationError("Equity offered must be more than 0% and at most 100%.")
            if not self.max_backers or self.max_backers < 1:
                raise ValidationError("Max backers must be at least 1.")

    @property
    def amount_left(self):
        """How much more the campaign can accept before it reaches its goal."""
        return max(self.goal_amount - self.amount_raised, 0)

    @property
    def percent_raised(self):
        """Whole percentage of the goal raised so far, for the progress bar."""
        if self.goal_amount <= 0:
            return 0
        return min(int(self.amount_raised * 100 / self.goal_amount), 100)

    @property
    def has_payments(self):
        return self.pledges.exists() or self.investment_set.exists()

    @property
    def can_edit(self):
        """Lock the terms once a campaign is approved or someone has paid."""
        return self.status != 'approved' and not self.has_payments

    @property
    def latest_updates(self):
        """The founder's updates, newest first."""
        return self.updates.order_by('-posted_at', '-id')

    def closed_reason(self, backer):
        """Say why this backer cannot fund the campaign, or return None if they can."""
        if self.status != 'approved':
            return "This campaign is not approved for funding."
        if self.deadline < date.today():
            return "This campaign's deadline has passed."
        if self.amount_left <= 0:
            return "This campaign has reached its goal."
        if self.funding_type == 'equity' and self.max_backers:
            # One backer can invest several times, so count people and not payments
            backer_ids = set(self.investment_set.values_list('backer_id', flat=True))
            if backer.id not in backer_ids and len(backer_ids) >= self.max_backers:
                return "This campaign has reached its maximum number of backers."
        return None

#5. for Reward Tier
class RewardTier(models.Model):
    campaign=models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='reward_tiers')
    title=models.CharField(max_length=100)
    amount_required=models.DecimalField(max_digits=10,decimal_places=2)

    def clean(self):
        if self.amount_required is not None and self.amount_required <= 0:
            raise ValidationError("Amount required must be more than 0.")

class Pledge(models.Model):
    backer = models.ForeignKey(Backer, on_delete=models.CASCADE, related_name='pledges')
    campaign = models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='pledges')
    reward_tier = models.ForeignKey(RewardTier, on_delete=models.SET_NULL, null=True, blank=True)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    pledged_at = models.DateTimeField(auto_now_add=True)
    
    # New field
    reward_status = models.CharField(max_length=20, choices=[
        ('pending', 'Pending'),
        ('shipped', 'Shipped'),
        ('delivered', 'Delivered')
    ], default='pending')


#8. For Equity Based investments
class Investment(models.Model):
    backer=models.ForeignKey(Backer,on_delete=models.CASCADE)
    campaign=models.ForeignKey(Campaign,on_delete=models.CASCADE)
    amount_invested=models.DecimalField(max_digits=10,decimal_places=2)
    equity_percentage=models.FloatField(help_text="Equity share given to backer")
    invested_at=models.DateTimeField(auto_now_add=True)

#9. For Campaign Update
class CampaignUpdate(models.Model):
    campaign=models.ForeignKey(Campaign,on_delete=models.CASCADE,related_name='updates')
    update_text=models.TextField()
    posted_at=models.DateTimeField(auto_now_add=True)
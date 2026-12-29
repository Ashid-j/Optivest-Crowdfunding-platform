from django.conf import settings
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

#5. for Reward Tier
class RewardTier(models.Model):
    campaign=models.ForeignKey(Campaign, on_delete=models.CASCADE, related_name='reward_tiers')
    title=models.CharField(max_length=100)
    amount_required=models.DecimalField(max_digits=10,decimal_places=2)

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
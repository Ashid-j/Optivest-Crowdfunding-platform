from django.contrib import admin
from .models import AdminProfile,Founder,Backer,Category,Campaign,RewardTier,Pledge,Investment,CampaignUpdate,Startup

# Registeration for Admin Profile model.
@admin.register(AdminProfile)
class AdminProfile(admin.ModelAdmin):
    list_display=('email','name','password')

# Registeration for fonder model.
@admin.register(Founder)
class FounderAdmin(admin.ModelAdmin):
    list_display=('email','name','password','phno','status')

# Registeration for Backer model.
@admin.register(Backer)
class BackerAdmin(admin.ModelAdmin):
    list_display=('email','name','password','phno', 'status')

# Registeration for Categories model.
@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display=('name','type',)

# Registeration for Campaign model.
@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    list_display=('funding_type','title','founder','description','goal_amount','equity_offered','max_backers','amount_raised','deadline','category','status','created_at')

# Registeration for Reward Tier model.
@admin.register(RewardTier)
class RewardTierAdmin(admin.ModelAdmin):
    list_display=('campaign','title','amount_required')

# Registration for Pledge model.
@admin.register(Pledge)
class PledgeAdmin(admin.ModelAdmin):
    list_display=('backer','campaign','reward_tier','amount','pledged_at')

# Registration for Investment model.
@admin.register(Investment)
class InvestmentAdmin(admin.ModelAdmin):
    list_display=('backer','campaign','amount_invested','equity_percentage','invested_at')

# Registeration for Campaign Update model.
@admin.register(CampaignUpdate)
class CampaignUpdateAdmin(admin.ModelAdmin):
    list_display=('campaign','update_text','posted_at')

# Register your models here.
@admin.register(Startup)
class StartupAdmin(admin.ModelAdmin):
    list_display=('founder','name','description')

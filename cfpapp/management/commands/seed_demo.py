"""Fill an empty database with made-up accounts and campaigns:  python manage.py seed_demo"""
from datetime import date, timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from cfpapp.models import (
    Backer, Campaign, CampaignUpdate, Category, Founder, Investment, Pledge, RewardTier, Startup,
)

PASSWORD = "Optivest@123"

# email name: (full name, startup name, type, founding year, location, description)
FOUNDERS = {
    "founder": ("Priya Nair", "SunLeaf Energy", "Clean energy", 2022, "Kochi, Kerala",
                "Low-cost solar products for homes without steady power."),
    "founder2": ("Rahul Mehta", "BrightPath Learning", "Education", 2021, "Pune, Maharashtra",
                 "Hands-on science kits and lessons for school children."),
    "founder3": ("Sara Khan", "FreshRoute", "Food and farming", 2023, "Bengaluru, Karnataka",
                 "Gets vegetables from small farms to city homes within a day."),
}
BACKERS = {"backer": "Arjun Das", "backer2": "Neha Joshi", "backer3": "Vikram Rao"}
CATEGORIES = {
    "reward": ["Education", "Food and Farming", "Gadgets"],
    "equity": ["Clean Energy", "Logistics", "Health"],
}

# "ends" and the numbers in "payments" and "updates" are days from today.
# payments: (backer, amount, days ago, reward status)     updates: (text, days ago)
CAMPAIGNS = [
    {
        "founder": "founder", "type": "reward", "category": "Gadgets", "status": "approved",
        "title": "Solar Study Lamp", "goal": 100000, "started": 40, "ends": 75,
        "description": "A bright desk lamp that charges in the sun and lasts eight hours. "
                       "Your support pays for the first 500 lamps.",
        "tiers": [("Thank-you card", 500), ("One lamp", 2000), ("Lamp and charger set", 5000)],
        "payments": [("backer", 5000, 30, "delivered"), ("backer2", 2000, 21, "shipped"),
                     ("backer3", 25000, 12, "pending"), ("backer", 30000, 3, "pending")],
        "updates": [("The first 50 lamps passed their safety tests.", 20),
                    ("Our packaging is ready, and deliveries have started.", 6)],
    },
    {
        "founder": "founder", "type": "equity", "category": "Clean Energy", "status": "approved",
        "title": "Village Solar Microgrids", "goal": 800000, "started": 30, "ends": 90,
        "equity": 8, "max_backers": 20,
        "description": "Small shared solar grids for villages with frequent power cuts. "
                       "We will build the first three this year.",
        "payments": [("backer", 100000, 18, None), ("backer3", 180000, 9, None)],
        "updates": [("We signed an agreement with our first village.", 10)],
    },
    {
        "founder": "founder2", "type": "reward", "category": "Education", "status": "approved",
        "title": "Science Kits for Rural Schools", "goal": 60000, "started": 60, "ends": 20,
        "description": "Boxes with 20 simple experiments for classes 6 to 8. Each box serves 40 students.",
        "tiers": [("Digital certificate", 1000), ("One science kit", 3000), ("Sponsor a classroom", 15000)],
        "payments": [("backer2", 15000, 50, "delivered"), ("backer", 20000, 41, "delivered"),
                     ("backer3", 25000, 33, "shipped")],
        "updates": [("We reached our goal. Thank you!", 32)],
    },
    {
        "founder": "founder3", "type": "equity", "category": "Logistics", "status": "approved",
        "title": "FreshRoute Cold Vans", "goal": 500000, "started": 25, "ends": 60,
        "equity": 6, "max_backers": 3,
        "description": "Two refrigerated vans, so that less food is wasted between farm and city.",
        "payments": [("backer2", 75000, 15, None)],
    },
    {
        "founder": "founder3", "type": "reward", "category": "Food and Farming", "status": "approved",
        "title": "Farm Box Pilot", "goal": 40000, "started": 90, "ends": -10,
        "description": "A trial of weekly vegetable boxes for 50 families. This campaign has ended.",
        "tiers": [("One farm box", 800), ("A month of boxes", 3000)],
        "payments": [("backer", 3000, 60, "delivered"), ("backer2", 11000, 45, "delivered")],
    },
    {
        "founder": "founder2", "type": "equity", "category": "Health", "status": "pending",
        "title": "First Aid Training App", "goal": 300000, "started": 2, "ends": 80,
        "equity": 5, "max_backers": 10,
        "description": "Short first aid lessons in five Indian languages. Waiting for the admin's approval.",
    },
    {
        "founder": "founder3", "type": "reward", "category": "Food and Farming", "status": "rejected",
        "title": "Rooftop Garden Starter Pack", "goal": 50000, "started": 8, "ends": 70,
        "description": "Seeds, soil and pots for a small rooftop garden.",
        "tiers": [("Seed pack", 500)],
        "feedback": "Please explain how the money will be spent, then send it again.",
    },
]


class Command(BaseCommand):
    help = "Fill an empty database with demo accounts, campaigns and payments."

    def handle(self, *args, **options):
        # Everyone can read the demo password, so never use it on a live site
        if not settings.DEBUG:
            raise CommandError("Demo accounts are for local use only. Set DEBUG=True in .env to add them.")
        if User.objects.exists() or Category.objects.exists():
            raise CommandError("The database is not empty, so nothing was added.")

        with transaction.atomic():  # add everything, or nothing if a step fails
            User.objects.create_superuser("admin", "admin@example.com", PASSWORD, first_name="Admin")
            self.add_people()
            for details in CAMPAIGNS:
                self.add_campaign(details)

        self.stdout.write(self.style.SUCCESS("Demo data added. Every account uses the password " + PASSWORD))
        self.stdout.write("Admin:    admin")
        self.stdout.write("Founders: " + ", ".join(f"{key}@example.com" for key in FOUNDERS))
        self.stdout.write("Backers:  " + ", ".join(f"{key}@example.com" for key in BACKERS))

    def add_person(self, model, key, name, number):
        email = f"{key}@example.com"
        user = User.objects.create_user(email, email, PASSWORD, first_name=name)
        return model.objects.create(user=user, email=email, name=name, phno=f"90000000{number:02}")

    def add_people(self):
        self.founders, self.backers, self.categories = {}, {}, {}
        for number, (key, (name, startup, kind, year, place, about)) in enumerate(FOUNDERS.items(), 1):
            founder = self.founders[key] = self.add_person(Founder, key, name, number)
            Startup.objects.create(
                founder=founder, name=startup, startup_type=kind, foundedyear=year, location=place, description=about
            )
        for number, (key, name) in enumerate(BACKERS.items(), 11):
            self.backers[key] = self.add_person(Backer, key, name, number)
        for kind, names in CATEGORIES.items():
            for name in names:
                self.categories[kind, name] = Category.objects.create(name=name, type=kind)

    def add_campaign(self, details):
        now = timezone.now()
        payments = details.get("payments", [])
        campaign = Campaign(
            founder=self.founders[details["founder"]],
            category=self.categories[details["type"], details["category"]],
            funding_type=details["type"],
            status=details["status"],
            title=details["title"],
            description=details["description"],
            goal_amount=Decimal(details["goal"]),
            amount_raised=Decimal(sum(payment[1] for payment in payments)),
            equity_offered=details.get("equity"),
            max_backers=details.get("max_backers"),
            deadline=date.today() + timedelta(days=details["ends"]),
            rejection_message=details.get("feedback"),
        )
        campaign.clean()
        campaign.save()
        for title, amount in details.get("tiers", []):
            RewardTier.objects.create(campaign=campaign, title=title, amount_required=amount)

        # These dates are normally set to "now" on saving, so move them back afterwards
        Campaign.objects.filter(id=campaign.id).update(created_at=now - timedelta(days=details["started"]))

        for backer, amount, days_ago, reward_status in payments:
            paid_at = now - timedelta(days=days_ago)
            if campaign.funding_type == "reward":
                tier = campaign.reward_tiers.filter(amount_required__lte=amount).order_by("-amount_required").first()
                pledge = Pledge.objects.create(
                    backer=self.backers[backer], campaign=campaign, amount=amount, reward_tier=tier,
                    reward_status=reward_status,
                )
                Pledge.objects.filter(id=pledge.id).update(pledged_at=paid_at)
            else:
                investment = Investment.objects.create(
                    backer=self.backers[backer], campaign=campaign, amount_invested=amount,
                    equity_percentage=amount / details["goal"] * details["equity"],
                )
                Investment.objects.filter(id=investment.id).update(invested_at=paid_at)

        for text, days_ago in details.get("updates", []):
            update = CampaignUpdate.objects.create(campaign=campaign, update_text=text)
            CampaignUpdate.objects.filter(id=update.id).update(posted_at=now - timedelta(days=days_ago))

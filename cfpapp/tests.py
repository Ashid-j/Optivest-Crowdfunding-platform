from datetime import date, timedelta

from django.test import TestCase
from django.urls import reverse

from .models import AdminProfile, Backer, Campaign, Category, Founder, Pledge, RewardTier


class AdminAccessTests(TestCase):
    """Admin pages must open for a logged-in admin and for nobody else."""

    def setUp(self):
        AdminProfile.objects.create(email="admin@example.com", name="Admin", password="demo")
        self.founder = Founder.objects.create(email="founder@example.com", name="Founder", password="demo", phno="0")
        self.backer = Backer.objects.create(email="backer@example.com", name="Backer", password="demo", phno="0")
        self.category = Category.objects.create(name="Tech", type="reward")
        self.campaign = Campaign.objects.create(
            founder=self.founder,
            title="Test campaign",
            description="Test",
            goal_amount=1000,
            deadline=date.today() + timedelta(days=30),
            category=self.category,
        )
        # Pages that only show something
        self.pages = [
            reverse("adminhome"),
            reverse("founderlist"),
            reverse("backerlist"),
            reverse("category"),
            reverse("editcategory", args=[self.category.id]),
            reverse("admincampaigns"),
            reverse("rejectcampaign", args=[self.campaign.id]),
            reverse("admincontributions"),
        ]
        # Links that change something as soon as they are opened
        self.actions = [
            reverse("blockfounder", args=[self.founder.id]),
            reverse("unblockfounder", args=[self.founder.id]),
            reverse("blockbacker", args=[self.backer.id]),
            reverse("unblockbacker", args=[self.backer.id]),
            reverse("approvecampaign", args=[self.campaign.id]),
            reverse("deletecategory", args=[self.category.id]),
        ]

    def login_admin(self):
        self.client.post(reverse("adminlogin"), {"email": "admin@example.com", "password": "demo"})

    def assert_all_turned_away(self):
        for url in self.pages + self.actions:
            with self.subTest(url=url):
                self.assertRedirects(self.client.get(url), reverse("adminlogin"))

    def test_logged_out_visitor_is_sent_to_admin_login(self):
        self.assert_all_turned_away()

    def test_founder_cannot_open_admin_pages(self):
        self.client.post(reverse("userlogin"), {"email": "founder@example.com", "password": "demo"})
        self.assertTrue(self.client.session.get("founderloggedin"))
        self.assert_all_turned_away()

    def test_backer_cannot_open_admin_pages(self):
        self.client.post(reverse("userlogin"), {"email": "backer@example.com", "password": "demo"})
        self.assertTrue(self.client.session.get("backerloggedin"))
        self.assert_all_turned_away()

    def test_logged_out_visitor_cannot_change_anything(self):
        for url in self.actions:
            self.client.get(url)
        self.client.post(reverse("rejectcampaign", args=[self.campaign.id]), {"rejection_message": "no"})
        self.client.post(reverse("category"), {"name": "Added", "type": "reward"})
        self.client.post(reverse("editcategory", args=[self.category.id]), {"name": "Changed", "type": "equity"})

        self.founder.refresh_from_db()
        self.backer.refresh_from_db()
        self.campaign.refresh_from_db()
        self.assertEqual(self.founder.status, "Active")
        self.assertEqual(self.backer.status, "Active")
        self.assertEqual(self.campaign.status, "pending")
        self.assertEqual(list(Category.objects.values_list("name", "type")), [("Tech", "reward")])

    def test_admin_can_open_every_page(self):
        self.login_admin()
        for url in self.pages:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 200)

    def test_admin_actions_still_work(self):
        self.login_admin()

        self.client.get(reverse("approvecampaign", args=[self.campaign.id]))
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.status, "approved")

        self.client.post(reverse("rejectcampaign", args=[self.campaign.id]), {"rejection_message": "Too short"})
        self.campaign.refresh_from_db()
        self.assertEqual((self.campaign.status, self.campaign.rejection_message), ("rejected", "Too short"))

        for user, block, unblock in (
            (self.founder, "blockfounder", "unblockfounder"),
            (self.backer, "blockbacker", "unblockbacker"),
        ):
            self.client.get(reverse(block, args=[user.id]))
            user.refresh_from_db()
            self.assertEqual(user.status, "Blocked")
            self.client.get(reverse(unblock, args=[user.id]))
            user.refresh_from_db()
            self.assertEqual(user.status, "Active")

        self.client.get(reverse("deletecategory", args=[self.category.id]))
        self.assertFalse(Category.objects.filter(id=self.category.id).exists())

    def test_admin_is_locked_out_after_logout(self):
        self.login_admin()
        self.client.get(reverse("adminlogout"))
        self.assertRedirects(self.client.get(reverse("adminhome")), reverse("adminlogin"))


class FounderAndBackerAccessTests(TestCase):
    """Founder and backer pages need the right login, and founders control only their own campaigns."""

    def setUp(self):
        self.owner = Founder.objects.create(email="owner@example.com", name="Owner", password="demo", phno="0")
        self.other = Founder.objects.create(email="other@example.com", name="Other", password="demo", phno="0")
        self.backer = Backer.objects.create(email="backer@example.com", name="Backer", password="demo", phno="0")
        self.category = Category.objects.create(name="Tech", type="reward")
        self.campaign = Campaign.objects.create(
            founder=self.owner,
            title="Owner campaign",
            description="Test",
            goal_amount=1000,
            deadline=date.today() + timedelta(days=30),
            category=self.category,
            status="approved",
        )
        self.tier = RewardTier.objects.create(campaign=self.campaign, title="Mug", amount_required=100)
        self.pledge = Pledge.objects.create(
            backer=self.backer, campaign=self.campaign, reward_tier=self.tier, amount=100
        )
        campaign_id = [self.campaign.id]
        self.founder_pages = [
            reverse("startup"),
            reverse("rewardcampaign"),
            reverse("equitycampaign"),
            reverse("rewardtier", args=campaign_id),
            reverse("foundercampaigndetails", args=campaign_id),
            reverse("founderallcampaigns"),
            reverse("founderallcampaigndetails", args=campaign_id),
            reverse("foundermanagerewards"),
        ]
        self.delete_url = reverse("deletecampaign", args=campaign_id)
        self.backer_pages = [
            reverse("backercampaigns"),
            reverse("backercampaigndetails", args=campaign_id),
            reverse("fundcampaign", args=campaign_id),
            reverse("backerinvestments"),
            reverse("backerrewardtracker"),
        ]

    def login(self, user):
        self.client.post(reverse("userlogin"), {"email": user.email, "password": "demo"})

    def assert_turned_away(self, urls):
        for url in urls:
            with self.subTest(url=url):
                self.assertRedirects(self.client.get(url), reverse("userlogin"))

    def test_logged_out_visitor_is_sent_to_login(self):
        self.assert_turned_away(self.founder_pages + [self.delete_url] + self.backer_pages)
        self.assertTrue(Campaign.objects.filter(id=self.campaign.id).exists())

    def test_backer_cannot_use_founder_pages(self):
        self.login(self.backer)
        self.assert_turned_away(self.founder_pages + [self.delete_url])
        self.assertTrue(Campaign.objects.filter(id=self.campaign.id).exists())

    def test_founder_cannot_use_backer_pages(self):
        self.login(self.owner)
        self.assert_turned_away(self.backer_pages)

    def test_right_login_opens_every_page(self):
        for user, pages in ((self.owner, self.founder_pages), (self.backer, self.backer_pages)):
            self.client.logout()
            self.login(user)
            for url in pages:
                with self.subTest(user=user.name, url=url):
                    self.assertEqual(self.client.get(url).status_code, 200)

    def test_founder_cannot_open_or_delete_another_founders_campaign(self):
        self.login(self.other)
        self.assertRedirects(
            self.client.get(reverse("foundercampaigndetails", args=[self.campaign.id])), reverse("foundermycampaigns")
        )
        self.client.get(self.delete_url)
        self.assertTrue(Campaign.objects.filter(id=self.campaign.id).exists())

    def test_founder_cannot_add_reward_tier_to_another_founders_campaign(self):
        self.login(self.other)
        response = self.client.post(
            reverse("rewardtier", args=[self.campaign.id]), {"title": "Fake", "amount_required": "1"}
        )
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self.campaign.reward_tiers.count(), 1)

    def test_founder_cannot_update_another_founders_rewards(self):
        self.login(self.other)
        response = self.client.post(
            reverse("foundermanagerewards"), {"pledge_id": self.pledge.id, "reward_status": "delivered"}
        )
        self.assertEqual(response.status_code, 404)
        self.pledge.refresh_from_db()
        self.assertEqual(self.pledge.reward_status, "pending")

    def test_owner_actions_still_work(self):
        self.login(self.owner)
        self.client.post(reverse("rewardtier", args=[self.campaign.id]), {"title": "Shirt", "amount_required": "200"})
        self.assertEqual(self.campaign.reward_tiers.count(), 2)

        self.client.post(reverse("foundermanagerewards"), {"pledge_id": self.pledge.id, "reward_status": "shipped"})
        self.pledge.refresh_from_db()
        self.assertEqual(self.pledge.reward_status, "shipped")

        self.client.get(self.delete_url)
        self.assertFalse(Campaign.objects.filter(id=self.campaign.id).exists())

    def test_backer_can_still_fund_a_campaign(self):
        self.login(self.backer)
        self.client.post(reverse("fundcampaign", args=[self.campaign.id]), {"amount": "150"})
        self.assertEqual(Pledge.objects.filter(backer=self.backer, amount=150, reward_tier=self.tier).count(), 1)

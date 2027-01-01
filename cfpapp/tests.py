from datetime import date, timedelta
from decimal import Decimal
from io import StringIO

from django.contrib.auth import get_user
from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase, override_settings
from django.urls import reverse

from .management.commands.seed_demo import PASSWORD as DEMO_PASSWORD
from .models import Backer, Campaign, Category, Founder, Investment, Pledge, RewardTier, Startup

PASSWORD = "Quiet-River-42"
NEW_PASSWORD = "Brave-Maple-77"

# Real password hashing is slow on purpose. This quick one keeps the tests fast.
fast_passwords = override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])


def create_admin(username):
    """Create an admin, which is a Django user marked as staff."""
    return User.objects.create_user(username=username, password=PASSWORD, is_staff=True)


def create_account(model, email, name):
    """Create a founder or backer together with the Django user they log in as."""
    user = User.objects.create_user(username=email, email=email, password=PASSWORD, first_name=name)
    return model.objects.create(user=user, email=email, name=name, phno="0")


@fast_passwords
class AdminAccessTests(TestCase):
    """Admin pages must open for a logged-in admin and for nobody else."""

    def setUp(self):
        create_admin("admin@example.com")
        self.founder = create_account(Founder, "founder@example.com", "Founder")
        self.backer = create_account(Backer, "backer@example.com", "Backer")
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
            reverse("adminchangepassword"),
            reverse("founderlist"),
            reverse("backerlist"),
            reverse("category"),
            reverse("editcategory", args=[self.category.id]),
            reverse("admincampaigns"),
            reverse("rejectcampaign", args=[self.campaign.id]),
            reverse("admincontributions"),
        ]
        # Buttons that change something
        self.actions = [
            reverse("blockfounder", args=[self.founder.id]),
            reverse("unblockfounder", args=[self.founder.id]),
            reverse("blockbacker", args=[self.backer.id]),
            reverse("unblockbacker", args=[self.backer.id]),
            reverse("approvecampaign", args=[self.campaign.id]),
            reverse("deletecategory", args=[self.category.id]),
        ]

    def login_admin(self):
        self.client.post(reverse("adminlogin"), {"email": "admin@example.com", "password": PASSWORD})

    def assert_all_turned_away(self):
        for url in self.pages + self.actions:
            with self.subTest(url=url):
                self.assertRedirects(self.client.get(url), reverse("adminlogin"))

    def test_logged_out_visitor_is_sent_to_admin_login(self):
        self.assert_all_turned_away()

    def test_founder_cannot_open_admin_pages(self):
        self.client.post(reverse("userlogin"), {"email": "founder@example.com", "password": PASSWORD})
        self.assertEqual(get_user(self.client), self.founder.user)
        self.assert_all_turned_away()

    def test_backer_cannot_open_admin_pages(self):
        self.client.post(reverse("userlogin"), {"email": "backer@example.com", "password": PASSWORD})
        self.assertEqual(get_user(self.client), self.backer.user)
        self.assert_all_turned_away()

    def test_logged_out_visitor_cannot_change_anything(self):
        for url in self.actions:
            self.client.post(url)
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

        self.client.post(reverse("approvecampaign", args=[self.campaign.id]))
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.status, "approved")

        self.client.post(reverse("rejectcampaign", args=[self.campaign.id]), {"rejection_message": "Too short"})
        self.campaign.refresh_from_db()
        self.assertEqual((self.campaign.status, self.campaign.rejection_message), ("rejected", "Too short"))

        for user, block, unblock in (
            (self.founder, "blockfounder", "unblockfounder"),
            (self.backer, "blockbacker", "unblockbacker"),
        ):
            self.client.post(reverse(block, args=[user.id]))
            user.refresh_from_db()
            self.assertEqual(user.status, "Blocked")
            self.client.post(reverse(unblock, args=[user.id]))
            user.refresh_from_db()
            self.assertEqual(user.status, "Active")

        self.client.post(reverse("deletecategory", args=[self.category.id]))
        self.assertFalse(Category.objects.filter(id=self.category.id).exists())

    def test_buttons_do_nothing_when_opened_as_links(self):
        self.login_admin()
        for url in self.actions:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 405)
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.status, "pending")
        self.assertTrue(Category.objects.filter(id=self.category.id).exists())

    def test_buttons_need_the_page_security_token(self):
        client = self.client_class(enforce_csrf_checks=True)
        client.force_login(User.objects.get(username="admin@example.com"))
        url = reverse("blockfounder", args=[self.founder.id])
        self.assertEqual(client.post(url).status_code, 403)

        page = client.get(reverse("founderlist"))
        self.assertContains(page, f'action="{url}"')
        token = {"csrfmiddlewaretoken": page.context["csrf_token"]}
        self.assertRedirects(client.post(url, token), reverse("founderlist"))
        self.founder.refresh_from_db()
        self.assertEqual(self.founder.status, "Blocked")

    def test_campaign_with_payments_cannot_be_rejected(self):
        self.login_admin()
        Campaign.objects.update(status="approved")
        Pledge.objects.create(backer=self.backer, campaign=self.campaign, amount=100)
        url = reverse("rejectcampaign", args=[self.campaign.id])
        self.assertContains(self.client.post(url, {"rejection_message": "no"}, follow=True), "cannot be rejected")
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.status, "approved")

    def test_messages_show_once_on_the_next_page(self):
        self.login_admin()
        response = self.client.post(reverse("deletecategory", args=[self.category.id]), follow=True)
        self.assertContains(response, "Category deleted successfully!", count=1)
        self.assertNotContains(self.client.get(reverse("category")), "Category deleted successfully!")

        self.client.force_login(self.founder.user)
        response = self.client.post(reverse("deletecampaign", args=[self.campaign.id]), follow=True)
        self.assertContains(response, "Campaign deleted successfully!", count=1)

        response = self.client.post(
            reverse("founderchangepassword"), {"currentpassword": "wrong", "newpassword": NEW_PASSWORD}
        )
        self.assertContains(response, "Current password is invalid.", count=1)

    def test_category_cannot_be_added_twice(self):
        self.login_admin()
        for name, kind, message in (
            ("tech", "reward", "already exists"),
            ("Tech", "equity", "added successfully"),
            ("", "reward", "Please provide valid data."),
        ):
            with self.subTest(name=name, kind=kind):
                response = self.client.post(reverse("category"), {"name": name, "type": kind})
                self.assertContains(response, message, count=1)
        self.assertEqual(Category.objects.count(), 2)

    def test_backer_filter_starts_empty(self):
        Pledge.objects.create(backer=self.backer, campaign=self.campaign, amount=100)
        for user, page in (
            (User.objects.get(username="admin@example.com"), "admincontributions"),
            (self.founder.user, "foundercontributions"),
        ):
            with self.subTest(page=page):
                self.client.force_login(user)
                response = self.client.get(reverse(page))
                self.assertContains(response, 'name="backer" value=""')
                # An empty name box must not hide anything, and a real name must still work
                for name, found in (("", 1), (" back ", 1), ("nobody", 0)):
                    response = self.client.get(reverse(page), {"campaign": "all", "backer": name})
                    self.assertEqual(len(response.context["pledges"]), found)

    def test_approving_a_missing_campaign_says_not_found(self):
        self.login_admin()
        self.assertEqual(self.client.post(reverse("approvecampaign", args=[99999])).status_code, 404)

    def test_admin_is_locked_out_after_logout(self):
        self.login_admin()
        self.client.get(reverse("adminlogout"))
        self.assertRedirects(self.client.get(reverse("adminhome")), reverse("adminlogin"))


@fast_passwords
class FounderAndBackerAccessTests(TestCase):
    """Founder and backer pages need the right login, and founders control only their own campaigns."""

    def setUp(self):
        self.owner = create_account(Founder, "owner@example.com", "Owner")
        self.other = create_account(Founder, "other@example.com", "Other")
        self.backer = create_account(Backer, "backer@example.com", "Backer")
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
            reverse("founderhome"),
            reverse("founderchangepassword"),
            reverse("startup"),
            reverse("createcampaign"),
            reverse("rewardcampaign"),
            reverse("equitycampaign"),
            reverse("rewardtier", args=campaign_id),
            reverse("foundermycampaigns"),
            reverse("foundercampaigndetails", args=campaign_id),
            reverse("founderallcampaigns"),
            reverse("founderallcampaigndetails", args=campaign_id),
            reverse("foundercontributions"),
            reverse("foundermanagerewards"),
        ]
        self.delete_url = reverse("deletecampaign", args=campaign_id)
        self.backer_pages = [
            reverse("backerhome"),
            reverse("backerchangepassword"),
            reverse("backercampaigns"),
            reverse("backercampaigndetails", args=campaign_id),
            reverse("fundcampaign", args=campaign_id),
            reverse("backerinvestments"),
            reverse("backerrewardtracker"),
        ]

    def login(self, user):
        self.client.post(reverse("userlogin"), {"email": user.email, "password": PASSWORD})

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
        self.client.post(self.delete_url)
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

        # A campaign with payments stays, so the payment records are safe
        details = reverse("foundercampaigndetails", args=[self.campaign.id])
        self.assertNotContains(self.client.get(details), "Delete Campaign")
        self.assertContains(self.client.post(self.delete_url, follow=True), "cannot be deleted")
        self.assertTrue(Pledge.objects.filter(id=self.pledge.id).exists())

        self.pledge.delete()
        self.assertContains(self.client.get(details), "Delete Campaign")
        self.client.post(self.delete_url)
        self.assertFalse(Campaign.objects.filter(id=self.campaign.id).exists())

    def test_backer_can_still_fund_a_campaign(self):
        self.login(self.backer)
        self.client.post(reverse("fundcampaign", args=[self.campaign.id]), {"amount": "150"})
        self.assertEqual(Pledge.objects.filter(backer=self.backer, amount=150, reward_tier=self.tier).count(), 1)


@fast_passwords
class LoginTests(TestCase):
    """Each login page lets in the right accounts and nobody else."""

    def setUp(self):
        self.founder = create_account(Founder, "founder@example.com", "Founder")
        self.backer = create_account(Backer, "backer@example.com", "Backer")
        create_admin("admin@example.com")
        User.objects.create_superuser("boss", password=PASSWORD)

    def login(self, page, email, password=PASSWORD):
        return self.client.post(reverse(page), {"email": email, "password": password}, follow=True)

    def assert_refused(self, response, message):
        self.assertContains(response, message)
        self.assertFalse(get_user(self.client).is_authenticated)

    def test_each_account_reaches_its_own_home_page(self):
        for page, email, home in (
            ("userlogin", "founder@example.com", "founderhome"),
            ("userlogin", " Founder@Example.com ", "founderhome"),
            ("userlogin", "backer@example.com", "backerhome"),
            ("adminlogin", "admin@example.com", "adminhome"),
            ("adminlogin", "boss", "adminhome"),
        ):
            with self.subTest(page=page, email=email):
                self.client.logout()
                self.assertRedirects(self.login(page, email), reverse(home))

    def test_wrong_details_all_get_the_same_message(self):
        for email, password in (
            ("founder@example.com", "wrong"),
            ("backer@example.com", "wrong"),
            ("nobody@example.com", PASSWORD),
            ("", ""),
        ):
            with self.subTest(email=email):
                self.assert_refused(self.login("userlogin", email, password), "Invalid email or password")
        self.assert_refused(self.login("adminlogin", "admin@example.com", "wrong"), "Invalid login details")

    def test_accounts_cannot_use_the_other_login_page(self):
        self.assert_refused(self.login("adminlogin", "founder@example.com"), "Invalid login details")
        self.assert_refused(self.login("adminlogin", "backer@example.com"), "Invalid login details")
        self.assert_refused(self.login("userlogin", "admin@example.com"), "Invalid email or password")

    def test_blocked_account_cannot_log_in(self):
        for profile in (self.founder, self.backer):
            with self.subTest(email=profile.email):
                profile.status = "Blocked"
                profile.save()
                response = self.login("userlogin", profile.email)
                self.assert_refused(response, "Your account is blocked")
                # Sent straight back to the login page, without reaching the home page first
                self.assertEqual(response.redirect_chain, [(reverse("userlogin"), 302)])

    def test_account_blocked_while_logged_in_is_sent_out(self):
        for profile, home in ((self.founder, "founderhome"), (self.backer, "backerhome")):
            with self.subTest(email=profile.email):
                self.login("userlogin", profile.email)
                self.assertEqual(self.client.get(reverse(home)).status_code, 200)
                profile.status = "Blocked"
                profile.save()
                self.assert_refused(self.client.get(reverse(home), follow=True), "Your account is blocked")

    def test_founder_is_locked_out_after_logout(self):
        self.login("userlogin", "founder@example.com")
        self.client.get(reverse("userlogout"))
        self.assertRedirects(self.client.get(reverse("founderhome")), reverse("userlogin"))

    def test_session_does_not_hold_the_password(self):
        self.login("userlogin", "founder@example.com")
        self.assertNotIn(PASSWORD, str(dict(self.client.session)))


@fast_passwords
class SignUpTests(TestCase):
    """Signing up creates one Django user and one profile, or nothing at all."""

    def sign_up(self, page, **changes):
        form = {
            "email": "new@example.com",
            "name": "Asha Rao",
            "password": PASSWORD,
            "confirmpassword": PASSWORD,
            "phno": "9000000000",
        }
        return self.client.post(reverse(page), form | changes)

    def test_new_account_has_a_hashed_password_and_can_log_in(self):
        for page, model, home in (
            ("foundersignup", Founder, "founderhome"),
            ("backersignup", Backer, "backerhome"),
        ):
            with self.subTest(page=page):
                email = f"{page}@example.com"
                self.assertContains(self.sign_up(page, email=email), "Account Created successfully")

                user = model.objects.get(email=email, name="Asha Rao", phno="9000000000").user
                self.assertNotIn(PASSWORD, user.password)
                self.assertFalse(user.is_staff)

                self.client.logout()
                response = self.client.post(reverse("userlogin"), {"email": email, "password": PASSWORD})
                self.assertRedirects(response, reverse(home))

    def test_one_email_cannot_be_used_twice(self):
        self.sign_up("foundersignup")
        for page, email in (
            ("foundersignup", "new@example.com"),
            ("foundersignup", "NEW@example.com"),
            ("backersignup", "new@example.com"),
        ):
            with self.subTest(page=page, email=email):
                self.assertContains(self.sign_up(page, email=email), "Email already exists")
        self.assertEqual((User.objects.count(), Founder.objects.count(), Backer.objects.count()), (1, 1, 0))

    def test_bad_form_creates_nothing(self):
        for changes, message in (
            ({"email": ""}, "Please fill in every field."),
            ({"name": " "}, "Please fill in every field."),
            ({"phno": ""}, "Please fill in every field."),
            ({"password": "", "confirmpassword": ""}, "Please fill in every field."),
            ({"confirmpassword": "different"}, "Passwords do not match!"),
            ({"password": "Ab1!", "confirmpassword": "Ab1!"}, "This password is too short."),
            ({"password": "password1", "confirmpassword": "password1"}, "This password is too common."),
            ({"password": "Asha@Rao", "confirmpassword": "Asha@Rao"}, "too similar to the first name"),
        ):
            for page in ("foundersignup", "backersignup"):
                with self.subTest(page=page, changes=changes):
                    self.assertContains(self.sign_up(page, **changes), message)
                    self.assertFalse(User.objects.exists())


@fast_passwords
class ChangePasswordTests(TestCase):
    """Changing a password needs the current one and a strong new one."""

    def setUp(self):
        create_admin("admin@example.com")
        create_account(Founder, "founder@example.com", "Founder")
        create_account(Backer, "backer@example.com", "Backer")
        self.roles = [
            ("admin@example.com", "adminchangepassword", "adminlogin"),
            ("founder@example.com", "founderchangepassword", "userlogin"),
            ("backer@example.com", "backerchangepassword", "userlogin"),
        ]

    def change(self, page, current, new):
        return self.client.post(reverse(page), {"currentpassword": current, "newpassword": new})

    def test_new_password_replaces_the_old_one(self):
        for email, page, login_page in self.roles:
            with self.subTest(page=page):
                self.client.login(username=email, password=PASSWORD)
                self.assertRedirects(self.change(page, PASSWORD, NEW_PASSWORD), reverse(login_page))
                self.assertFalse(get_user(self.client).is_authenticated)

                user = User.objects.get(username=email)
                self.assertTrue(user.check_password(NEW_PASSWORD))
                self.assertFalse(user.check_password(PASSWORD))

    def test_wrong_current_or_weak_new_password_changes_nothing(self):
        for email, page, _ in self.roles:
            self.client.login(username=email, password=PASSWORD)
            for current, new, message in (
                ("wrong", NEW_PASSWORD, "Current password is invalid."),
                (PASSWORD, "Ab1!", "This password is too short."),
                (PASSWORD, "password1", "This password is too common."),
            ):
                with self.subTest(page=page, message=message):
                    self.assertContains(self.change(page, current, new), message)
                    self.assertTrue(User.objects.get(username=email).check_password(PASSWORD))


@fast_passwords
class FundingRulesTests(TestCase):
    """A campaign takes money only while it is open, and never more than its goal."""

    def setUp(self):
        self.founder = create_account(Founder, "founder@example.com", "Founder")
        self.backer = create_account(Backer, "backer@example.com", "Backer")
        self.client.login(username="backer@example.com", password=PASSWORD)

    def create_campaign(self, **changes):
        values = {
            "founder": self.founder,
            "title": "Test campaign",
            "description": "Test",
            "goal_amount": 1000,
            "deadline": date.today() + timedelta(days=30),
            "status": "approved",
        }
        return Campaign.objects.create(**(values | changes))

    def create_equity_campaign(self, **changes):
        return self.create_campaign(**({"funding_type": "equity", "equity_offered": 10, "max_backers": 1} | changes))

    def fund(self, campaign, amount):
        return self.client.post(reverse("fundcampaign", args=[campaign.id]), {"amount": amount})

    def assert_nothing_saved(self, campaign, raised=0):
        campaign.refresh_from_db()
        self.assertEqual(campaign.amount_raised, raised)
        self.assertFalse(Pledge.objects.exists() or Investment.objects.exists())

    def test_closed_campaigns_show_why_and_take_no_money(self):
        yesterday = date.today() - timedelta(days=1)
        for changes, raised, reason in (
            ({"deadline": yesterday}, 0, "deadline has passed"),
            ({"amount_raised": 1000}, 1000, "has reached its goal"),
        ):
            with self.subTest(reason=reason):
                campaign = self.create_campaign(**changes)
                details = self.client.get(reverse("backercampaigndetails", args=[campaign.id]))
                self.assertContains(details, reason)
                self.assertNotContains(details, "Fund Now")
                self.assertContains(self.fund(campaign, "100"), reason)
                self.assert_nothing_saved(campaign, raised)

    def test_unapproved_campaigns_cannot_be_opened_or_funded(self):
        for status in ("pending", "rejected"):
            with self.subTest(status=status):
                campaign = self.create_campaign(status=status)
                details = self.client.get(reverse("backercampaigndetails", args=[campaign.id]))
                self.assertEqual(details.status_code, 404)
                self.assertEqual(self.fund(campaign, "100").status_code, 404)
                self.assert_nothing_saved(campaign)

    def test_campaign_is_open_on_its_deadline_day(self):
        campaign = self.create_campaign(deadline=date.today())
        self.assertContains(self.client.get(reverse("backercampaigndetails", args=[campaign.id])), "Fund Now")
        self.assertRedirects(self.fund(campaign, "100"), reverse("backerinvestments"))

    def test_payment_cannot_go_past_the_goal(self):
        campaign = self.create_campaign()
        self.fund(campaign, "600.50")
        self.assertContains(self.fund(campaign, "399.51"), "only ₹399.50 more")
        self.assertRedirects(self.fund(campaign, "399.50"), reverse("backerinvestments"))
        campaign.refresh_from_db()
        self.assertEqual(campaign.amount_raised, 1000)
        self.assertEqual(Pledge.objects.count(), 2)

    def test_bad_amounts_are_refused(self):
        campaign = self.create_campaign()
        for amount in ("", "abc", "0", "-5", "0.001", "NaN", "Infinity", "1e999999"):
            with self.subTest(amount=amount):
                self.assertContains(self.fund(campaign, amount), "Please enter a valid funding amount.")
                self.assert_nothing_saved(campaign)

    def test_equity_given_stops_at_the_equity_offered(self):
        campaign = self.create_equity_campaign()
        for amount in ("250", "750", "1"):
            self.fund(campaign, amount)
        shares = list(Investment.objects.order_by("id").values_list("equity_percentage", flat=True))
        self.assertEqual(shares, [2.5, 7.5])

    def test_backer_limit_stops_new_backers_only(self):
        campaign = self.create_equity_campaign()
        self.fund(campaign, "100")

        create_account(Backer, "second@example.com", "Second")
        self.client.login(username="second@example.com", password=PASSWORD)
        self.assertContains(self.fund(campaign, "100"), "maximum number of backers")
        self.assertEqual(Investment.objects.count(), 1)

        self.client.login(username="backer@example.com", password=PASSWORD)
        self.assertRedirects(self.fund(campaign, "100"), reverse("backerinvestments"))
        self.assertEqual(Investment.objects.count(), 2)

    def test_new_campaign_needs_sensible_numbers(self):
        self.client.login(username="founder@example.com", password=PASSWORD)
        form = {
            "title": "New",
            "description": "Test",
            "goal_amount": "1000",
            "equity_offered": "10",
            "max_backers": "5",
            "deadline": (date.today() + timedelta(days=30)).isoformat(),
        }
        for kind, changes, message in (
            ("reward", {"goal_amount": "0"}, "Goal amount must be more than 0."),
            ("equity", {"goal_amount": "-1"}, "Goal amount must be more than 0."),
            ("equity", {"equity_offered": "0"}, "Equity offered must be"),
            ("equity", {"equity_offered": "101"}, "Equity offered must be"),
            ("equity", {"equity_offered": "nan"}, "Equity offered must be"),
            ("equity", {"max_backers": "0"}, "Max backers must be at least 1."),
        ):
            with self.subTest(kind=kind, changes=changes):
                category = Category.objects.create(name=kind, type=kind)
                response = self.client.post(reverse(f"{kind}campaign"), form | {"category": category.id} | changes)
                self.assertContains(response, message)
                self.assertFalse(Campaign.objects.exists())

        for kind in ("reward", "equity"):
            category = Category.objects.create(name=kind, type=kind)
            response = self.client.post(reverse(f"{kind}campaign"), form | {"category": category.id})
            self.assertRedirects(response, reverse("foundermycampaigns"))
        self.assertEqual(Campaign.objects.filter(status="pending").count(), 2)


@fast_passwords
class FounderFormTests(TestCase):
    """Bad values show a message and save nothing."""

    def setUp(self):
        self.founder = create_account(Founder, "founder@example.com", "Founder")
        self.client.login(username="founder@example.com", password=PASSWORD)

    def create_campaign(self, founder, status):
        return Campaign.objects.create(
            founder=founder, title="Test", description="Test", goal_amount=1000, deadline=date.today(), status=status
        )

    def save_startup(self, **changes):
        form = {"name": "Acme", "description": "Test", "foundedyear": "2020", "location": "Pune", "startup_type": "Tech"}
        return self.client.post(reverse("startup"), form | changes)

    def test_founding_year_can_be_blank(self):
        self.assertRedirects(self.save_startup(foundedyear=""), reverse("startup"))
        self.assertIsNone(Startup.objects.get().foundedyear)
        self.assertContains(self.client.get(reverse("startup")), "Not given")

    def test_bad_startup_details_are_refused(self):
        next_year = str(date.today().year + 1)
        for changes, message in (
            ({"foundedyear": "1899"}, "Founded year must be between"),
            ({"foundedyear": next_year}, "Founded year must be between"),
            ({"foundedyear": "abc"}, "must be an integer"),
            ({"name": " "}, "cannot be blank"),
        ):
            with self.subTest(changes=changes):
                response = self.save_startup(**changes)
                self.assertContains(response, message)
                self.assertContains(response, 'value="Pune"')  # what was typed is kept
                self.assertFalse(Startup.objects.exists())

    def test_bad_edit_keeps_the_saved_startup(self):
        self.save_startup()
        self.assertContains(self.save_startup(foundedyear="1"), "Founded year must be between")
        self.assertRedirects(self.save_startup(location="Goa"), reverse("startup"))
        self.assertEqual(Startup.objects.values_list("foundedyear", "location").get(), (2020, "Goa"))

    def test_bad_reward_tiers_are_refused(self):
        campaign = self.create_campaign(self.founder, "approved")
        for title, amount in (("Mug", ""), ("Mug", "abc"), ("Mug", "0"), ("Mug", "-5"), ("", "100")):
            with self.subTest(title=title, amount=amount):
                response = self.client.post(
                    reverse("rewardtier", args=[campaign.id]), {"title": title, "amount_required": amount}
                )
                self.assertContains(response, "alert-danger")
                self.assertFalse(RewardTier.objects.exists())

    def test_only_approved_campaigns_of_others_can_be_opened(self):
        other = create_account(Founder, "other@example.com", "Other")
        for status, expected in (("approved", 200), ("pending", 404), ("rejected", 404)):
            with self.subTest(status=status):
                url = reverse("founderallcampaigndetails", args=[self.create_campaign(other, status).id])
                self.assertEqual(self.client.get(url).status_code, expected)
        self.assertEqual(self.client.get(reverse("founderallcampaigndetails", args=[99999])).status_code, 404)


@fast_passwords
class CampaignListTests(TestCase):
    """Backers can search and filter campaigns, and see how much each has raised."""

    def setUp(self):
        self.founder = create_account(Founder, "founder@example.com", "Founder")
        create_account(Backer, "backer@example.com", "Backer")
        self.client.login(username="backer@example.com", password=PASSWORD)
        self.food = Category.objects.create(name="Food", type="reward")
        self.tech = Category.objects.create(name="Tech", type="equity")
        self.create_campaign("Solar lamp", "Light for villages", "equity", self.tech)
        self.create_campaign("Spice box", "Cook with solar heat", "reward", self.food)
        self.create_campaign("Tea stall", "Hot tea", "reward", self.food)
        self.create_campaign("Solar secret", "Not approved", "equity", self.tech, status="pending")

    def create_campaign(self, title, description, kind, category, **extra):
        values = {"goal_amount": 1000, "deadline": date.today(), "status": "approved"} | extra
        return Campaign.objects.create(
            founder=self.founder, title=title, description=description, funding_type=kind, category=category, **values
        )

    def test_search_and_filters(self):
        for filters, expected in (
            ({}, ["Solar lamp", "Spice box", "Tea stall"]),
            ({"search": " SOLAR "}, ["Solar lamp", "Spice box"]),
            ({"search": "solar", "funding_type": "reward"}, ["Spice box"]),
            ({"category": self.food.id}, ["Spice box", "Tea stall"]),
            ({"category": self.food.id, "search": "tea"}, ["Tea stall"]),
            ({"category": "abc"}, ["Solar lamp", "Spice box", "Tea stall"]),
            ({"search": "nothing like this"}, []),
        ):
            with self.subTest(filters=filters):
                response = self.client.get(reverse("backercampaigns"), filters)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(sorted(c.title for c in response.context["campaigns"]), expected)

    def test_percent_raised(self):
        for raised, goal, percent in ((0, 1000, 0), (333, 1000, 33), (999.99, 1000, 99), (1000, 1000, 100), (1500, 1000, 100), (0, 0, 0)):
            with self.subTest(raised=raised, goal=goal):
                campaign = Campaign(amount_raised=Decimal(str(raised)), goal_amount=Decimal(goal))
                self.assertEqual(campaign.percent_raised, percent)

    def test_progress_shows_on_cards_and_details(self):
        campaign = Campaign.objects.get(title="Tea stall")
        campaign.amount_raised = 420
        campaign.save()
        self.assertContains(self.client.get(reverse("backercampaigns")), "42% raised")
        self.assertContains(self.client.get(reverse("backercampaigndetails", args=[campaign.id])), "42% raised")
        self.client.force_login(self.founder.user)
        self.assertContains(self.client.get(reverse("foundermycampaigns")), "42% raised")
        self.assertContains(self.client.get(reverse("foundercampaigndetails", args=[campaign.id])), "42% raised")


@fast_passwords
class EditCampaignTests(TestCase):
    """Founders can change their own campaigns until they are approved or paid into."""

    def setUp(self):
        self.founder = create_account(Founder, "founder@example.com", "Founder")
        self.client.login(username="founder@example.com", password=PASSWORD)
        self.category = Category.objects.create(name="Tech", type="equity")
        self.campaign = Campaign.objects.create(
            founder=self.founder, title="Old", description="Old", funding_type="equity", goal_amount=1000,
            equity_offered=5, max_backers=3, deadline=date.today(), category=self.category,
            status="rejected", rejection_message="Too vague",
        )
        self.url = reverse("editcampaign", args=[self.campaign.id])

    def edit(self, **changes):
        form = {
            "title": "New",
            "description": "Better",
            "goal_amount": "2000",
            "equity_offered": "7.5",
            "max_backers": "4",
            "deadline": (date.today() + timedelta(days=30)).isoformat(),
            "category": self.category.id,
        }
        return self.client.post(self.url, form | changes)

    def test_edited_campaign_goes_back_to_the_admin(self):
        self.assertContains(self.client.get(self.url), "Too vague")
        self.assertRedirects(self.edit(), reverse("foundercampaigndetails", args=[self.campaign.id]))
        self.campaign.refresh_from_db()
        self.assertEqual((self.campaign.status, self.campaign.rejection_message), ("pending", None))
        self.assertEqual((self.campaign.title, self.campaign.goal_amount), ("New", 2000))
        self.assertEqual((self.campaign.equity_offered, self.campaign.max_backers), (7.5, 4))

    def test_bad_values_change_nothing(self):
        other_type = Category.objects.create(name="Food", type="reward")
        for changes, message in (
            ({"title": " "}, "cannot be blank"),
            ({"goal_amount": "abc"}, "must be a decimal number"),
            ({"goal_amount": "0"}, "Goal amount must be more than 0."),
            ({"equity_offered": "150"}, "Equity offered must be"),
            ({"max_backers": "0"}, "Max backers must be at least 1."),
            ({"deadline": date.today().isoformat()}, "Deadline must be a future date."),
            ({"deadline": "soon"}, "invalid date format"),
            ({"deadline": ""}, "invalid date format"),
            ({"category": other_type.id}, "Please choose a category."),
            ({"category": ""}, "Please choose a category."),
            ({"category": "abc"}, "Please choose a category."),
        ):
            with self.subTest(changes=changes):
                self.assertContains(self.edit(**changes), message)
                self.campaign.refresh_from_db()
                self.assertEqual((self.campaign.title, self.campaign.status), ("Old", "rejected"))

    def test_approved_or_paid_campaigns_are_locked(self):
        for status, paid in (("approved", False), ("rejected", True)):
            with self.subTest(status=status, paid=paid):
                Campaign.objects.update(status=status)
                if paid:
                    backer = create_account(Backer, "backer@example.com", "Backer")
                    Investment.objects.create(
                        backer=backer, campaign=self.campaign, amount_invested=100, equity_percentage=0.5
                    )
                details = reverse("foundercampaigndetails", args=[self.campaign.id])
                self.assertNotContains(self.client.get(details), "Edit Campaign")
                self.assertRedirects(self.edit(), details)
                self.campaign.refresh_from_db()
                self.assertEqual((self.campaign.title, self.campaign.status), ("Old", status))

    def test_only_the_owner_can_edit(self):
        create_account(Founder, "other@example.com", "Other")
        self.client.login(username="other@example.com", password=PASSWORD)
        self.assertEqual(self.edit().status_code, 404)
        self.client.logout()
        self.assertRedirects(self.edit(), reverse("userlogin"))


@fast_passwords
class CampaignUpdateTests(TestCase):
    """Founders post news on their approved campaigns, and backers read it."""

    def setUp(self):
        self.founder = create_account(Founder, "founder@example.com", "Founder")
        self.backer = create_account(Backer, "backer@example.com", "Backer")
        self.campaign = Campaign.objects.create(
            founder=self.founder, title="Test", description="Test", goal_amount=1000, deadline=date.today(),
            status="approved",
        )
        self.client.force_login(self.founder.user)

    def post(self, text):
        return self.client.post(reverse("postupdate", args=[self.campaign.id]), {"update_text": text}, follow=True)

    def test_backers_see_updates_newest_first(self):
        self.assertContains(self.post("First news"), "Update posted.")
        self.post("Second <b>news</b>")
        self.client.force_login(self.backer.user)
        page = self.client.get(reverse("backercampaigndetails", args=[self.campaign.id])).content.decode()
        self.assertLess(page.index("Second &lt;b&gt;news"), page.index("First news"))

    def test_blank_update_is_refused(self):
        self.assertContains(self.post("  "), "Please write something before posting.")
        self.assertFalse(self.campaign.updates.exists())

    def test_only_the_owner_can_post_and_only_when_approved(self):
        Campaign.objects.update(status="pending")
        self.assertEqual(self.post("News").status_code, 404)
        Campaign.objects.update(status="approved")

        self.client.force_login(create_account(Founder, "other@example.com", "Other").user)
        self.assertEqual(self.post("News").status_code, 404)
        for user in (self.backer.user, None):
            self.client.logout()
            if user:
                self.client.force_login(user)
            self.assertRedirects(self.post("News"), reverse("userlogin"))
        self.assertFalse(self.campaign.updates.exists())


@override_settings(DEBUG=True, PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class SeedDemoTests(TestCase):
    """The demo data must follow the same rules as real data, and never touch an existing database."""

    def seed(self):
        out = StringIO()
        call_command("seed_demo", stdout=out)
        return out.getvalue()

    def test_every_demo_account_can_log_in(self):
        self.assertIn(DEMO_PASSWORD, self.seed())
        self.assertEqual((Founder.objects.count(), Backer.objects.count(), Campaign.objects.count()), (3, 3, 7))
        for user in User.objects.all():
            page, home = ("adminlogin", "adminhome") if user.is_staff else ("userlogin", "founderhome")
            if Backer.objects.filter(user=user).exists():
                home = "backerhome"
            with self.subTest(user=user.username):
                self.client.logout()
                response = self.client.post(reverse(page), {"email": user.username, "password": DEMO_PASSWORD})
                self.assertRedirects(response, reverse(home))

    def test_demo_campaigns_follow_the_funding_rules(self):
        self.seed()
        for campaign in Campaign.objects.all():
            with self.subTest(campaign=campaign.title):
                campaign.full_clean()
                payments = list(campaign.pledges.values_list("amount", flat=True))
                payments += campaign.investment_set.values_list("amount_invested", flat=True)
                self.assertEqual(campaign.amount_raised, sum(payments))
                self.assertLessEqual(campaign.amount_raised, campaign.goal_amount)
                self.assertTrue(campaign.status == "approved" or not payments)

    def test_existing_data_or_a_live_site_is_left_alone(self):
        with override_settings(DEBUG=False), self.assertRaisesMessage(CommandError, "local use only"):
            self.seed()
        self.assertFalse(User.objects.exists())

        create_admin("someone")
        with self.assertRaisesMessage(CommandError, "not empty"):
            self.seed()
        self.assertEqual(User.objects.count(), 1)

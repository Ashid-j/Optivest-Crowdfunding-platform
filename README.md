# Optivest: a crowdfunding platform for startups

Optivest (short for "Optimized Investment") is a Django web app where startup founders raise money and backers support them. Founders create campaigns, an admin approves them, and backers contribute in return for a reward or a share of equity.

It began as my BCA final-year project, and I am now improving it. Funding is simulated: no real money is involved.

![Optivest home page](docs/screenshots/home.png)

## Features

**Founders**
- Sign up and add their startup's details
- Create reward-based or equity-based campaigns, and add reward tiers
- Edit a campaign until it is approved, including after a rejection
- Post updates on approved campaigns for backers to read
- See contributions, and mark rewards as pending, shipped or delivered

**Backers**
- Search approved campaigns, filter them by funding type or category, and see how close each is to its goal
- Fund a campaign, and get a matching reward tier or equity share
- See their investments and track their rewards

**Admins**
- Approve campaigns, or reject them with a message to the founder
- Manage categories, and block or unblock users
- See every contribution, filtered by campaign or backer

## Screenshots

All names, campaigns and amounts are made-up demo data.

**Backers search and filter campaigns**

![Campaign list with search, filters and progress bars](docs/screenshots/campaigns.png)

**A campaign with its reward tiers and updates**

![Campaign details page as a backer sees it](docs/screenshots/campaign-details.png)

**Founders follow their campaign and post updates**

![Founder's campaign page with the update form](docs/screenshots/founder-campaign.png)

**Founders track rewards**

![Table of pending rewards with a status menu](docs/screenshots/founder-rewards.png)

**The admin approves or rejects campaigns**

![Admin page with a pending campaign](docs/screenshots/admin.png)

## Built with

- Python and Django 5.2
- SQLite
- Django templates, HTML, CSS, JavaScript and Bootstrap 5

## Run it on your computer

You need Python 3.10 or newer, and Git.

**1. Download the project**

```bash
git clone https://github.com/Ashid-j/Optivest-Crowdfunding-platform.git
cd Optivest-Crowdfunding-platform
```

**2. Create and activate a virtual environment**

```bash
python -m venv venv
source venv/Scripts/activate   # Windows (Git Bash)
source venv/bin/activate       # macOS or Linux
```

Run only the `activate` line that matches your system.

**3. Install the packages**

```bash
pip install -r requirements.txt
```

**4. Create your settings file**

```bash
cp .env.example .env
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

Open `.env` and paste the printed key straight after `SECRET_KEY=`.

**5. Create the database and add the demo data**

```bash
python manage.py migrate
python manage.py seed_demo
```

`seed_demo` adds made-up accounts, campaigns and payments, so you can try everything straight away.

**6. Start the site**

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000.

### Demo logins

Every demo account uses the password `Optivest@123`.

| Role | Login | Where |
|---|---|---|
| Admin | `admin` | http://127.0.0.1:8000/cfpapp/adminlogin/ |
| Founder | `founder@example.com`, `founder2@example.com`, `founder3@example.com` | http://127.0.0.1:8000/cfpapp/userlogin/ |
| Backer | `backer@example.com`, `backer2@example.com`, `backer3@example.com` | http://127.0.0.1:8000/cfpapp/userlogin/ |

The password is public, so these accounts are for your own computer only. `seed_demo` runs only when `DEBUG=True` and the database is empty.

### Start without demo data

In step 5, run `python manage.py createsuperuser` instead of `seed_demo`. Then:

1. Log in at http://127.0.0.1:8000/cfpapp/adminlogin/ with the administrator you just created. The same login also works on Django's own admin pages, at `/admin/`.
2. Open **Categories**, and add at least one reward category and one equity category.
3. Sign up as a founder and as a backer from the home page.

Use made-up emails and passwords, because this version is for demonstration only.

## In progress

- A live demo

## Author

Ashid Jamadar ([@Ashid-j](https://github.com/Ashid-j))

## Licence

Released under the [MIT License](LICENSE).

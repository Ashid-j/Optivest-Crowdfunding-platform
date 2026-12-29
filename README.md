# Optivest: a crowdfunding platform for startups

Optivest (short for "Optimized Investment") is a Django web app where startup founders raise money and backers support them. Founders create campaigns, an admin approves them, and backers contribute in return for a reward or a share of equity.

It began as my BCA final-year project, and I am now improving it. Funding is simulated: no real money is involved.

## Features

**Founders**
- Sign up and add their startup's details
- Create reward-based or equity-based campaigns, and add reward tiers
- See contributions, and mark rewards as pending, shipped or delivered

**Backers**
- Browse approved campaigns and filter them by funding type
- Fund a campaign, and get a matching reward tier or equity share
- See their investments and track their rewards

**Admins**
- Approve campaigns, or reject them with a message to the founder
- Manage categories, and block or unblock users
- See every contribution, filtered by campaign or backer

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

**5. Create the database and an administrator**

```bash
python manage.py migrate
python manage.py createsuperuser
```

**6. Start the site**

```bash
python manage.py runserver
```

Open http://127.0.0.1:8000.

### First-time setup

A new database is empty, so do this once:

1. Log in at http://127.0.0.1:8000/admin/ with the administrator you just created.
2. Add an **Admin profile**. This is the login for Optivest's own admin pages, at `/cfpapp/adminlogin/`.
3. Add at least one reward category and one equity category.
4. Sign up as a founder and as a backer from the home page.

Use made-up emails and passwords, because this version is for demonstration only.

## In progress

- Moving all logins to Django's built-in authentication, with hashed passwords
- Stricter access checks for each role
- Funding rules for deadlines, approval and equity limits
- Campaign editing, founder updates, progress bars and search
- Automated tests, demo data and screenshots

## Author

Ashid Jamadar ([@Ashid-j](https://github.com/Ashid-j))

## Licence

Released under the [MIT License](LICENSE).

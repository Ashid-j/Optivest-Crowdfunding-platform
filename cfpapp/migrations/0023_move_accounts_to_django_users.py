from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.db import migrations


def move_accounts(apps, schema_editor):
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))

    def create_user(email, name, password, is_staff=False):
        username = email.strip().lower()
        if User.objects.filter(username__iexact=username).exists():
            raise RuntimeError(
                'Two accounts use the same email. Change one of them, then run migrate again.'
            )
        return User.objects.create(
            username=username,
            email=username,
            first_name=name or '',
            password=make_password(password),
            is_staff=is_staff,
        )

    for model_name in ('Founder', 'Backer'):
        for profile in apps.get_model('cfpapp', model_name).objects.all():
            profile.user = create_user(profile.email, profile.name, profile.password)
            profile.email = profile.user.email
            profile.save()

    for admin in apps.get_model('cfpapp', 'AdminProfile').objects.all():
        create_user(admin.email, admin.name, admin.password, is_staff=True)

    # Old sessions hold plain-text passwords, so remove them. Everyone logs in again.
    apps.get_model('sessions', 'Session').objects.all().delete()


class Migration(migrations.Migration):
    """Step 2 of 3: create a Django user, with a hashed password, for every account."""

    dependencies = [
        ('cfpapp', '0022_founder_backer_user'),
        ('sessions', '0001_initial'),
    ]

    operations = [
        migrations.RunPython(move_accounts),
    ]

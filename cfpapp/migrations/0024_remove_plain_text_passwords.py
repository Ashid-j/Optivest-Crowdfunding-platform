import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """Step 3 of 3: remove the plain-text passwords and the old admin table."""

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('cfpapp', '0023_move_accounts_to_django_users'),
    ]

    operations = [
        migrations.AlterField(
            model_name='founder',
            name='user',
            field=models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='founder', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AlterField(
            model_name='backer',
            name='user',
            field=models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='backer', to=settings.AUTH_USER_MODEL),
        ),
        migrations.RemoveField(model_name='founder', name='password'),
        migrations.RemoveField(model_name='backer', name='password'),
        migrations.DeleteModel(name='AdminProfile'),
    ]

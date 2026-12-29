import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


class Migration(migrations.Migration):
    """Step 1 of 3: let each founder and backer point to a Django user account."""

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('cfpapp', '0021_campaign_rejection_message'),
    ]

    operations = [
        migrations.AddField(
            model_name='founder',
            name='user',
            field=models.OneToOneField(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='founder', to=settings.AUTH_USER_MODEL),
        ),
        migrations.AddField(
            model_name='backer',
            name='user',
            field=models.OneToOneField(null=True, on_delete=django.db.models.deletion.CASCADE, related_name='backer', to=settings.AUTH_USER_MODEL),
        ),
    ]

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def assign_existing_decks(apps, schema_editor):
    """Give decks created before auth existed an owner.

    They go to the first superuser, or to an inactive "legacy" user
    if there is none, so no data is lost.
    """
    Deck = apps.get_model('decks', 'Deck')
    orphans = Deck.objects.filter(owner__isnull=True)
    if not orphans.exists():
        return
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))
    owner = User.objects.filter(is_superuser=True).order_by('pk').first()
    if owner is None:
        owner, _ = User.objects.get_or_create(
            username='legacy', defaults={'is_active': False, 'password': '!'}
        )
    orphans.update(owner=owner)


class Migration(migrations.Migration):

    dependencies = [
        ('decks', '0002_card'),
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name='deck',
            name='owner',
            field=models.ForeignKey(
                null=True,
                on_delete=django.db.models.deletion.CASCADE,
                related_name='decks',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
        migrations.RunPython(assign_existing_decks, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='deck',
            name='owner',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='decks',
                to=settings.AUTH_USER_MODEL,
            ),
        ),
    ]

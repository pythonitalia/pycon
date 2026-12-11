from django.db import migrations
from django.db.models.functions import Lower

MEDIA_PARTNER_LEVELS = ["media partners", "partners", "partner"]


def copy_media_partner_sponsors(apps, schema_editor):
    SponsorLevel = apps.get_model("sponsors", "SponsorLevel")
    Community = apps.get_model("media_partners", "Community")
    MediaPartnership = apps.get_model("media_partners", "MediaPartnership")

    levels = (
        SponsorLevel.objects.annotate(lower_name=Lower("name"))
        .filter(lower_name__in=MEDIA_PARTNER_LEVELS)
        .prefetch_related("sponsors")
    )

    for level in levels:
        for sponsor in level.sponsors.all():
            community = Community.objects.filter(name__iexact=sponsor.name).first()
            if community is None:
                community = Community.objects.create(
                    name=sponsor.name, website=sponsor.link, logo=sponsor.image.name
                )

            MediaPartnership.objects.get_or_create(
                conference_id=level.conference_id,
                community=community,
                defaults={
                    "status": "published",
                    "logo": _override(sponsor.image.name, community.logo.name),
                    "website": _override(sponsor.link, community.website),
                },
            )


def _override(value, community_value):
    return value if value != community_value else ""


class Migration(migrations.Migration):
    dependencies = [
        ("media_partners", "0001_initial"),
        ("sponsors", "0014_alter_sponsorbenefit_options_and_more"),
    ]

    operations = [
        migrations.RunPython(copy_media_partner_sponsors, migrations.RunPython.noop),
    ]

import re
import unicodedata

from django.db import migrations
from django.db.models.functions import Lower

MEDIA_PARTNER_LEVELS = ["media partners", "partners", "partner"]


# Frozen copy of media_partners.names.name_key: a migration must not change
# when app code does.
def name_key(name):
    ascii_name = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", ascii_name.lower().replace("python", "py"))


def copy_media_partner_sponsors(apps, schema_editor):
    SponsorLevel = apps.get_model("sponsors", "SponsorLevel")
    Community = apps.get_model("media_partners", "Community")
    MediaPartnership = apps.get_model("media_partners", "MediaPartnership")

    levels = (
        SponsorLevel.objects.annotate(lower_name=Lower("name"))
        .filter(lower_name__in=MEDIA_PARTNER_LEVELS)
        # The newest edition seeds the community, older ones become overrides.
        .order_by("-conference__start")
        .prefetch_related("sponsors")
    )

    communities = {name_key(c.name): c for c in Community.objects.all()}

    for level in levels:
        for sponsor in level.sponsors.all():
            community = communities.get(name_key(sponsor.name))
            if community is None:
                community = Community.objects.create(
                    name=sponsor.name, website=sponsor.link, logo=sponsor.image.name
                )
                communities[name_key(community.name)] = community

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
        ("media_partners", "0002_community_full_name"),
        ("sponsors", "0014_alter_sponsorbenefit_options_and_more"),
    ]

    operations = [
        migrations.RunPython(copy_media_partner_sponsors, migrations.RunPython.noop),
    ]

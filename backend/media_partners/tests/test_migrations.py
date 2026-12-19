from datetime import UTC, datetime
from importlib import import_module

import pytest
from django.apps import apps

from conferences.tests.factories import ConferenceFactory
from media_partners.models import Community, MediaPartnership
from media_partners.tests.factories import CommunityFactory
from sponsors.tests.factories import SponsorFactory, SponsorLevelFactory

pytestmark = pytest.mark.django_db

copy_media_partner_sponsors = import_module(
    "media_partners.migrations.0003_copy_media_partner_sponsors"
).copy_media_partner_sponsors


def test_media_partner_sponsors_become_published_partnerships():
    pyroma = SponsorFactory(name="PyRoma", link="https://pyroma.org")
    acme = SponsorFactory(name="Acme")
    edition_2022, edition_2025 = ConferenceFactory(), ConferenceFactory()
    SponsorLevelFactory(name="Partners", conference=edition_2022, sponsors=[pyroma])
    SponsorLevelFactory(
        name="Media Partners", conference=edition_2025, sponsors=[pyroma]
    )
    SponsorLevelFactory(
        name="Exclusive Tech Partner", conference=edition_2025, sponsors=[acme]
    )

    copy_media_partner_sponsors(apps, None)
    copy_media_partner_sponsors(apps, None)

    community = Community.objects.get()
    assert community.name == "PyRoma"
    assert community.website == "https://pyroma.org"
    assert community.logo.name == pyroma.image.name
    assert community.logo_optimized.url == pyroma.image_optimized.url
    assert set(
        MediaPartnership.objects.values_list("conference", "community", "status")
    ) == {
        (edition_2025.id, community.id, MediaPartnership.Status.PUBLISHED),
        (edition_2022.id, community.id, MediaPartnership.Status.PUBLISHED),
    }


def test_media_partner_sponsor_joins_the_community_with_the_same_name():
    community = CommunityFactory(name="PyRoma", website="https://pyroma.org")
    sponsor = SponsorFactory(name="pyroma", link="https://pyroma.org/new")
    SponsorLevelFactory(name="Media Partners", sponsors=[sponsor])

    copy_media_partner_sponsors(apps, None)

    partnership = MediaPartnership.objects.get()
    assert partnership.community == community
    assert partnership.website == "https://pyroma.org/new"
    assert partnership.logo.name == sponsor.image.name


def test_the_newest_edition_seeds_the_community():
    old_edition = ConferenceFactory(start=datetime(2022, 5, 1, tzinfo=UTC))
    new_edition = ConferenceFactory(start=datetime(2025, 5, 1, tzinfo=UTC))
    SponsorLevelFactory(
        name="Media Partners",
        conference=new_edition,
        sponsors=[SponsorFactory(name="PyRoma", link="https://pyroma.org/2025")],
    )
    SponsorLevelFactory(
        name="Partners",
        conference=old_edition,
        sponsors=[SponsorFactory(name="PyRoma", link="https://pyroma.org/2022")],
    )

    copy_media_partner_sponsors(apps, None)

    assert Community.objects.get().website == "https://pyroma.org/2025"
    assert dict(MediaPartnership.objects.values_list("conference", "website")) == {
        new_edition.id: "",
        old_edition.id: "https://pyroma.org/2022",
    }

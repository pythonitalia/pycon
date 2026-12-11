import factory
import pytest
from django.contrib.admin.models import LogEntry
from django.core.exceptions import ValidationError
from django.db import IntegrityError

from media_partners.models import InvalidStatusTransition, MediaPartnership
from media_partners.tests.factories import (
    CommunityContactFactory,
    CommunityFactory,
    MediaPartnershipFactory,
)
from users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db

Status = MediaPartnership.Status


def test_transition_updates_status_and_logs_who_changed_it(admin_user):
    partnership = MediaPartnershipFactory(status=Status.CONTACTED)

    partnership.transition_to(Status.ACCEPTED, changed_by=admin_user)

    assert partnership.status == Status.ACCEPTED
    partnership.refresh_from_db()
    assert partnership.status == Status.ACCEPTED
    log_entry = LogEntry.objects.get(object_id=str(partnership.pk))
    assert log_entry.user == admin_user
    assert log_entry.change_message == "Status changed from 'contacted' to 'accepted'."


@pytest.mark.parametrize(
    ("from_status", "to_status"),
    [
        (Status.TO_CONTACT, Status.ACCEPTED),
        (Status.CONTACTED, Status.CONTACTED),
        (Status.DECLINED, Status.PUBLISHED),
        (Status.FOLLOW_UP_SENT, Status.CONTACTED),
    ],
)
def test_transition_not_allowed_changes_nothing(admin_user, from_status, to_status):
    partnership = MediaPartnershipFactory(status=from_status)

    with pytest.raises(InvalidStatusTransition):
        partnership.transition_to(to_status, changed_by=admin_user)

    partnership.refresh_from_db()
    assert partnership.status == from_status
    assert not LogEntry.objects.exists()


def test_transition_checks_the_current_status_not_a_stale_copy(admin_user):
    partnership = MediaPartnershipFactory(status=Status.TO_CONTACT)
    stale_copy = MediaPartnership.objects.get(pk=partnership.pk)

    partnership.transition_to(Status.CONTACTED, changed_by=admin_user)

    with pytest.raises(InvalidStatusTransition):
        stale_copy.transition_to(Status.CONTACTED, changed_by=admin_user)

    assert LogEntry.objects.count() == 1


def test_status_cannot_be_saved_without_a_transition(admin_user):
    partnership = MediaPartnershipFactory(status=Status.CONTACTED)

    partnership.status = Status.ACCEPTED
    with pytest.raises(InvalidStatusTransition):
        partnership.save()

    partnership.refresh_from_db()
    partnership.transition_to(Status.ACCEPTED, changed_by=admin_user)
    partnership.notes = "Logo received"
    partnership.save()

    partnership.refresh_from_db()
    assert partnership.status == Status.ACCEPTED
    assert partnership.notes == "Logo received"


def test_saving_a_stale_copy_keeps_the_transitioned_status(admin_user):
    partnership = MediaPartnershipFactory(status=Status.CONTACTED)
    stale_copy = MediaPartnership.objects.get(pk=partnership.pk)

    partnership.transition_to(Status.ACCEPTED, changed_by=admin_user)
    stale_copy.notes = "Logo received"
    stale_copy.save()

    partnership.refresh_from_db()
    assert partnership.status == Status.ACCEPTED
    assert partnership.notes == "Logo received"


def test_only_staff_can_be_assigned():
    partnership = MediaPartnershipFactory(assignee=UserFactory(is_staff=False))
    with pytest.raises(ValidationError, match="assignee"):
        partnership.full_clean()

    partnership.assignee = UserFactory(is_staff=True)
    partnership.full_clean()


def test_community_name_is_unique_ignoring_case():
    CommunityFactory(name="PyData Milano")

    with pytest.raises(IntegrityError):
        CommunityFactory(name="Pydata milano")


def test_contact_email_is_unique_per_community_ignoring_case():
    contact = CommunityContactFactory(email="info@pydata.it")
    CommunityContactFactory(email="info@pydata.it")

    with pytest.raises(IntegrityError):
        CommunityContactFactory(community=contact.community, email="INFO@pydata.it")


def test_contact_needs_a_name_or_an_email():
    community = CommunityFactory()
    CommunityContactFactory(community=community, name="Juna", email="")
    CommunityContactFactory(community=community, name="Salvo", email="")

    with pytest.raises(IntegrityError):
        CommunityContactFactory(community=community, name="", email="")


def test_unknown_status_cannot_be_stored():
    with pytest.raises(IntegrityError):
        MediaPartnershipFactory(status="Contacted")


def test_partnership_logo_and_website_override_the_community_ones():
    community = CommunityFactory(
        logo=factory.django.ImageField(filename="community.png"),
        website="https://community.example.org",
    )
    inherited = MediaPartnershipFactory(community=community)
    overridden = MediaPartnershipFactory(
        community=community,
        logo=factory.django.ImageField(filename="edition.png"),
        website="https://edition.example.org",
    )

    assert inherited.display_logo == community.logo
    assert inherited.display_website == "https://community.example.org"
    assert overridden.display_logo == overridden.logo
    assert overridden.display_website == "https://edition.example.org"
    assert inherited.display_logo_optimized.url == community.logo_optimized.url
    assert overridden.display_logo_optimized.url == overridden.logo_optimized.url

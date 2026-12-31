from django.test import override_settings
from conferences.tests.factories import ConferenceFactory
from pytest import mark

from pretix import update_voucher

pytestmark = mark.django_db


@override_settings(PRETIX_API="https://pretix/api/")
def test_update_voucher(requests_mock):
    conference = ConferenceFactory()
    patch_mock = requests_mock.patch(
        "https://pretix/api/organizers/base-pretix-organizer-id/events/base-pretix-event-id/vouchers/456/",
        json={"id": 456},
    )

    update_voucher(
        conference=conference,
        voucher_id=456,
        tag="speaker",
        price_mode="set",
        value="0.00",
    )

    assert patch_mock.last_request.json() == {
        "tag": "speaker",
        "price_mode": "set",
        "value": "0.00",
    }

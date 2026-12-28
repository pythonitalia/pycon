import factory
import pytest

from conferences.tests.factories import ConferenceFactory
from media_partners.models import MediaPartnership
from media_partners.tests.factories import CommunityFactory, MediaPartnershipFactory

pytestmark = pytest.mark.django_db

Status = MediaPartnership.Status


def _query_media_partners(client, conference_code):
    return client.query(
        """query MediaPartners($code: String!) {
            conference(code: $code) {
                mediaPartners {
                    name
                    link
                    image
                }
            }
        }""",
        variables={"code": conference_code},
    )


def test_media_partners_are_the_published_ones_of_the_conference(graphql_client):
    conference = ConferenceFactory()
    MediaPartnershipFactory(
        conference=conference,
        community=CommunityFactory(name="PyRoma", website="https://pyroma.org"),
        status=Status.FOLLOW_UP_SENT,
    )
    MediaPartnershipFactory(
        conference=conference,
        community=CommunityFactory(name="GrUSP", website="https://grusp.org"),
        status=Status.PUBLISHED,
        website="https://grusp.org/2027",
    )
    MediaPartnershipFactory(conference=conference, status=Status.ACCEPTED)
    MediaPartnershipFactory(status=Status.PUBLISHED)

    resp = _query_media_partners(graphql_client, conference.code)

    assert not resp.get("errors")
    assert resp["data"]["conference"]["mediaPartners"] == [
        {"name": "GrUSP", "link": "https://grusp.org/2027", "image": ""},
        {"name": "PyRoma", "link": "https://pyroma.org", "image": ""},
    ]


def test_media_partner_image_falls_back_to_the_community_logo(graphql_client):
    conference = ConferenceFactory()
    community = CommunityFactory(
        logo=factory.django.ImageField(filename="community.png")
    )
    MediaPartnershipFactory(
        conference=conference, community=community, status=Status.PUBLISHED
    )

    resp = _query_media_partners(graphql_client, conference.code)

    image = resp["data"]["conference"]["mediaPartners"][0]["image"]
    assert image.startswith("http://testserver/")
    assert image.endswith(".png")

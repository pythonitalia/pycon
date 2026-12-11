import factory
from factory.django import DjangoModelFactory

from conferences.tests.factories import ConferenceFactory
from media_partners.models import Community, CommunityContact, MediaPartnership


class CommunityFactory(DjangoModelFactory):
    name = factory.Sequence(lambda n: f"Community {n}")
    website = factory.Faker("url")

    class Meta:
        model = Community


class CommunityContactFactory(DjangoModelFactory):
    community = factory.SubFactory(CommunityFactory)
    name = factory.Faker("name")
    email = factory.Faker("email")

    class Meta:
        model = CommunityContact


class MediaPartnershipFactory(DjangoModelFactory):
    conference = factory.SubFactory(ConferenceFactory)
    community = factory.SubFactory(CommunityFactory)

    class Meta:
        model = MediaPartnership

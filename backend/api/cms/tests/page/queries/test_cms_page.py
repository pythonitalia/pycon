import datetime
import json
import zoneinfo
from collections.abc import Callable
from decimal import Decimal
from api.tests.fixtures import NewGraphQLClient
from conferences.tests.factories import ConferenceFactory, DeadlineFactory
import pytest
from api.cms.tests.factories import GenericPageFactory, SiteFactory
from wagtail.models import Locale, PageViewRestriction

pytestmark = pytest.mark.django_db


def test_page(graphql_client, locale):
    parent = GenericPageFactory()
    page = GenericPageFactory(
        slug="bubble-tea",
        locale=locale("en"),
        parent=parent,
        title="Bubble",
        body__0__text_section__title__value="I've Got a Lovely Bunch of Coconuts",
        body__1__map__longitude=Decimal(3.14),
        body__2__homepage_hero__city="florence",
        body__3__homepage_hero__city=None,
    )
    page.save_revision().publish()
    SiteFactory(hostname="pycon", port=80, root_page=parent)
    page.copy_for_translation(locale=locale("it"))
    query = """
    query Page ($hostname: String!, $language: String!, $slug: String!) {
        cmsPage(hostname: $hostname, language: $language, slug: $slug){
            ...on GenericPage {
                title
                slug
                body {
                    ...on TextSection {
                        title
                    }
                    ...on CMSMap {
                        latitude
                        longitude
                    }
                    ... on HomepageHero {
                        city
                    }
                }
            }
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "pycon", "slug": "bubble-tea", "language": "en"}
    )

    assert response["data"] == {
        "cmsPage": {
            "title": "Bubble",
            "slug": "bubble-tea",
            "body": [
                {"title": "I've Got a Lovely Bunch of Coconuts"},
                {
                    "latitude": "43.766199999999997771737980656325817108154296875",  # noqa: E501
                    "longitude": "3.140000000000000124344978758017532527446746826171875",  # noqa: E501
                },
                {
                    "city": "FLORENCE",
                },
                {
                    "city": None,
                },
            ],
        }
    }


def test_home_intro_section_subtitle(graphql_client, locale):
    parent = GenericPageFactory()
    page = GenericPageFactory(
        slug="home",
        locale=locale("en"),
        parent=parent,
        body=json.dumps(
            [
                {
                    "type": "home_intro_section",
                    "id": "with-subtitle",
                    "value": {
                        "pretitle": "Pretitle",
                        "title": "Title",
                        "subtitle": "Subtitle",
                    },
                },
                {
                    "type": "home_intro_section",
                    "id": "saved-before-subtitle-existed",
                    "value": {"pretitle": "Pretitle", "title": "Title"},
                },
            ]
        ),
    )
    page.save_revision().publish()
    SiteFactory(hostname="pycon", port=80, root_page=parent)
    query = """
    query Page ($hostname: String!, $language: String!, $slug: String!) {
        cmsPage(hostname: $hostname, language: $language, slug: $slug){
            ...on GenericPage {
                body {
                    ...on HomeIntroSection {
                        title
                        subtitle
                    }
                }
            }
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "pycon", "slug": "home", "language": "en"}
    )

    assert response["data"] == {
        "cmsPage": {
            "body": [
                {"title": "Title", "subtitle": "Subtitle"},
                {"title": "Title", "subtitle": ""},
            ]
        }
    }


AOE_LINK = (
    '<a href="https://www.timeanddate.com/time/zones/aoe" '
    'target="_blank" rel="noopener noreferrer">AoE</a>'
)

DEADLINE_PLACEHOLDERS_QUERY = """
query Page ($hostname: String!, $language: String!, $slug: String!) {
    cmsPage(hostname: $hostname, language: $language, slug: $slug){
        ...on GenericPage {
            title
            body {
                ...on TextSection {
                    title
                    body
                    accordions {
                        title
                        body
                    }
                }
            }
        }
    }
}
"""


def _create_page_with_deadline_placeholders(
    locale: Callable[[str], Locale], *, hostname: str
) -> None:
    parent = GenericPageFactory()
    page = GenericPageFactory(
        slug="cfp",
        title="Call for proposals until {{deadline:cfp}}",
        locale=locale("en"),
        parent=parent,
        body=json.dumps(
            [
                {
                    "type": "text_section",
                    "id": "deadlines",
                    "value": {
                        "title": "Submit by {{deadline:cfp}}",
                        "body": "<p>Voting opens {{ deadline:voting:start }}, "
                        "grants close {{deadline:grants}}, "
                        "refunds close {{deadline:refund}}</p>",
                        "accordions": [
                            {
                                "title": "Closes {{deadline:CFP:end}}",
                                "body": "<p>Closes {{deadline:cfp}}, {{deadline:custom}}</p>",
                                "is_open": False,
                            }
                        ],
                    },
                },
            ]
        ),
    )
    page.save_revision().publish()
    page.copy_for_translation(locale=locale("it")).save_revision().publish()
    SiteFactory(hostname=hostname, port=80, root_page=parent)


@pytest.mark.parametrize(
    "language,expected",
    [
        (
            "en",
            {
                "title": "Call for proposals until January 15, 2027 (Anywhere on Earth)",
                "body": [
                    {
                        "title": "Submit by January 15, 2027 (Anywhere on Earth)",
                        "body": "<p>Voting opens February 2, 2027, "
                        "grants close {{deadline:grants}}, "
                        "refunds close {{deadline:refund}}</p>",
                        "accordions": [
                            {
                                "title": "Closes January 15, 2027 (Anywhere on Earth)",
                                "body": "<p>Closes January 15, 2027 "
                                f"{AOE_LINK}, {{{{deadline:custom}}}}</p>",
                            }
                        ],
                    }
                ],
            },
        ),
        (
            "it",
            {
                "title": "Call for proposals until 15 gennaio 2027 (Anywhere on Earth)",
                "body": [
                    {
                        "title": "Submit by 15 gennaio 2027 (Anywhere on Earth)",
                        "body": "<p>Voting opens 2 febbraio 2027, "
                        "grants close {{deadline:grants}}, "
                        "refunds close {{deadline:refund}}</p>",
                        "accordions": [
                            {
                                "title": "Closes 15 gennaio 2027 (Anywhere on Earth)",
                                "body": "<p>Closes 15 gennaio 2027 "
                                f"{AOE_LINK}, {{{{deadline:custom}}}}</p>",
                            }
                        ],
                    }
                ],
            },
        ),
    ],
)
def test_deadline_placeholders_show_the_deadline_dates(
    graphql_client: NewGraphQLClient,
    locale: Callable[[str], Locale],
    language: str,
    expected: dict[str, object],
) -> None:
    conference = ConferenceFactory(
        hostname="pycon", timezone=zoneinfo.ZoneInfo("Europe/Rome")
    )
    DeadlineFactory(
        conference=conference,
        type="cfp",
        start=datetime.datetime(2025, 12, 1, 12, tzinfo=datetime.UTC),
        end=datetime.datetime(2026, 1, 15, 12, tzinfo=datetime.UTC),
    )
    DeadlineFactory(
        conference=conference,
        type="cfp",
        start=datetime.datetime(2026, 12, 1, 12, tzinfo=datetime.UTC),
        end=datetime.datetime(2027, 1, 16, 11, 59, 59, tzinfo=datetime.UTC),
        ends_anywhere_on_earth=True,
    )
    DeadlineFactory(
        conference=conference,
        type="voting",
        start=datetime.datetime(2027, 2, 1, 23, 30, tzinfo=datetime.UTC),
        end=datetime.datetime(2027, 2, 15, 12, tzinfo=datetime.UTC),
    )
    DeadlineFactory(conference=conference, type="refund", end=None)
    DeadlineFactory(conference=conference, type="custom")
    DeadlineFactory(conference=ConferenceFactory(), type="grants")
    _create_page_with_deadline_placeholders(locale, hostname="pycon")

    response = graphql_client.query(
        DEADLINE_PLACEHOLDERS_QUERY,
        variables={"hostname": "pycon", "slug": "cfp", "language": language},
    )

    assert response["data"]["cmsPage"] == expected


def test_deadline_placeholders_stay_as_written_without_a_conference_for_the_site(
    graphql_client: NewGraphQLClient, locale: Callable[[str], Locale]
) -> None:
    DeadlineFactory(conference=ConferenceFactory(hostname="other"), type="cfp")
    _create_page_with_deadline_placeholders(locale, hostname="pycon")

    response = graphql_client.query(
        DEADLINE_PLACEHOLDERS_QUERY,
        variables={"hostname": "pycon", "slug": "cfp", "language": "en"},
    )

    assert response["data"]["cmsPage"] == {
        "title": "Call for proposals until {{deadline:cfp}}",
        "body": [
            {
                "title": "Submit by {{deadline:cfp}}",
                "body": "<p>Voting opens {{ deadline:voting:start }}, "
                "grants close {{deadline:grants}}, "
                "refunds close {{deadline:refund}}</p>",
                "accordions": [
                    {
                        "title": "Closes {{deadline:CFP:end}}",
                        "body": "<p>Closes {{deadline:cfp}}, {{deadline:custom}}</p>",
                    }
                ],
            }
        ],
    }


def test_page_with_ticket_restriction_and_ticket_returns_content(
    graphql_client, locale, user, mock_has_ticket
):
    graphql_client.force_login(user)
    conference = ConferenceFactory(code="pycon2025")
    mock_has_ticket(conference)

    parent = GenericPageFactory()
    page = GenericPageFactory(
        slug="bubble-tea",
        locale=locale("en"),
        parent=parent,
        title="Bubble",
        body__0__text_section__title__value="I've Got a Lovely Bunch of Coconuts",
        body__1__map__longitude=Decimal(3.14),
        body__2__homepage_hero__city="florence",
        body__3__homepage_hero__city=None,
    )
    page.save_revision().publish()
    PageViewRestriction.objects.create(
        page=page, restriction_type="password", password="ticket-pycon2025"
    )
    SiteFactory(hostname="pycon", port=80, root_page=parent)
    page.copy_for_translation(locale=locale("it"))
    query = """
    query Page ($hostname: String!, $language: String!, $slug: String!) {
        cmsPage(hostname: $hostname, language: $language, slug: $slug){
            ...on GenericPage {
                title
                slug
                body {
                    ...on TextSection {
                        title
                    }
                    ...on CMSMap {
                        latitude
                        longitude
                    }
                    ... on HomepageHero {
                        city
                    }
                }
            }
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "pycon", "slug": "bubble-tea", "language": "en"}
    )

    assert response["data"] == {
        "cmsPage": {
            "title": "Bubble",
            "slug": "bubble-tea",
            "body": [
                {
                    "latitude": "43.766199999999997771737980656325817108154296875",  # noqa: E501
                    "longitude": "3.140000000000000124344978758017532527446746826171875",  # noqa: E501
                },
                {
                    "city": "FLORENCE",
                },
                {
                    "city": None,
                },
            ],
        }
    }


def test_page_with_ticket_restriction_without_ticket_returns_first_block(
    graphql_client, locale, user, mock_has_ticket
):
    graphql_client.force_login(user)
    conference = ConferenceFactory(code="pycon2025")
    mock_has_ticket(conference, False)

    parent = GenericPageFactory()
    page = GenericPageFactory(
        slug="bubble-tea",
        locale=locale("en"),
        parent=parent,
        title="Bubble",
        body__0__text_section__title__value="I've Got a Lovely Bunch of Coconuts",
        body__1__map__longitude=Decimal(3.14),
        body__2__homepage_hero__city="florence",
        body__3__homepage_hero__city=None,
    )
    page.save_revision().publish()
    PageViewRestriction.objects.create(
        page=page, restriction_type="password", password="ticket-pycon2025"
    )
    SiteFactory(hostname="pycon", port=80, root_page=parent)
    page.copy_for_translation(locale=locale("it"))
    query = """
    query Page ($hostname: String!, $language: String!, $slug: String!) {
        cmsPage(hostname: $hostname, language: $language, slug: $slug){
            ...on GenericPage {
                title
                slug
                body {
                    ...on TextSection {
                        title
                    }
                    ...on CMSMap {
                        latitude
                        longitude
                    }
                    ... on HomepageHero {
                        city
                    }
                }
            }
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "pycon", "slug": "bubble-tea", "language": "en"}
    )

    assert response["data"] == {
        "cmsPage": {
            "title": "Bubble",
            "slug": "bubble-tea",
            "body": [
                {"title": "I've Got a Lovely Bunch of Coconuts"},
            ],
        }
    }


def test_page_returns_live_revision(graphql_client, locale):
    parent = GenericPageFactory()
    page = GenericPageFactory(
        slug="bubble-tea",
        locale=locale("en"),
        parent=parent,
        title="Bubble",
        body__0__text_section__title__value="I've Got a Lovely Bunch of Coconuts",
        body__1__map__longitude=Decimal(3.14),
    )
    revision_1 = page.save_revision()
    revision_1.publish()

    page.refresh_from_db()
    page.title = "Bubble Tea is very good!"
    revision_2 = page.save_revision(previous_revision=revision_1)

    SiteFactory(hostname="pycon", port=80, root_page=parent)

    query = """
    query Page ($hostname: String!, $language: String!, $slug: String!) {
        cmsPage(hostname: $hostname, language: $language, slug: $slug){
            ...on GenericPage {
                title
                slug
                body {
                    ...on TextSection {
                        title
                    }
                    ...on CMSMap {
                        latitude
                        longitude
                    }
                }
            }
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "pycon", "slug": "bubble-tea", "language": "en"}
    )

    assert not response.get("errors")
    assert response["data"]["cmsPage"]["title"] == "Bubble"

    revision_2.publish()
    response = graphql_client.query(
        query, variables={"hostname": "pycon", "slug": "bubble-tea", "language": "en"}
    )
    assert response["data"]["cmsPage"]["title"] == "Bubble Tea is very good!"

    revision_1.publish()
    response = graphql_client.query(
        query, variables={"hostname": "pycon", "slug": "bubble-tea", "language": "en"}
    )
    assert response["data"]["cmsPage"]["title"] == "Bubble"


def test_cannot_fetch_draft_pages(graphql_client, locale):
    parent = GenericPageFactory()
    GenericPageFactory(
        slug="bubble-tea",
        locale=locale("en"),
        parent=parent,
        title="Bubble",
        body__0__text_section__title__value="I've Got a Lovely Bunch of Coconuts",
        body__1__map__longitude=Decimal(3.14),
        live=False,
    )

    SiteFactory(hostname="pycon", port=80, root_page=parent)

    query = """
    query Page ($hostname: String!, $language: String!, $slug: String!) {
        cmsPage(hostname: $hostname, language: $language, slug: $slug){
            ...on GenericPage {
                title
                slug
                body {
                    ...on TextSection {
                        title
                    }
                    ...on CMSMap {
                        latitude
                        longitude
                    }
                }
            }
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "pycon", "slug": "bubble-tea", "language": "en"}
    )

    assert not response.get("errors")
    assert response["data"]["cmsPage"] is None


def test_cannot_fetch_draft_base_page_even_if_translation_is_live(graphql_client, locale):
    """
    Test that a draft base page cannot be fetched even if a translation exists that is live.
    This ensures the live=True filter is applied to the initial queryset.
    """
    parent = GenericPageFactory()
    # Create a draft base page (live=False)
    page = GenericPageFactory(
        slug="bubble-tea",
        locale=locale("en"),
        parent=parent,
        title="Bubble",
        body__0__text_section__title__value="I've Got a Lovely Bunch of Coconuts",
        live=False,
    )

    SiteFactory(hostname="pycon", port=80, root_page=parent)

    # Create a live Italian translation
    it_page = page.copy_for_translation(locale=locale("it"))
    it_page.title = "Bubble Italian"
    it_page.save_revision().publish()

    query = """
    query Page ($hostname: String!, $language: String!, $slug: String!) {
        cmsPage(hostname: $hostname, language: $language, slug: $slug){
            ...on GenericPage {
                title
                slug
            }
        }
    }
    """

    # Even though the Italian translation is live, the base page is draft
    # so it should not be fetchable
    response = graphql_client.query(
        query, variables={"hostname": "pycon", "slug": "bubble-tea", "language": "it"}
    )

    assert not response.get("errors")
    assert response["data"]["cmsPage"] is None


def test_page_for_unknown_locale(graphql_client, locale):
    parent = GenericPageFactory()
    page = GenericPageFactory(
        slug="bubble-tea",
        locale=locale("en"),
        parent=parent,
        title="Bubble",
        body__0__text_section__title__value="I've Got a Lovely Bunch of Coconuts",
        body__1__map__longitude=Decimal(3.14),
    )
    page.save_revision().publish()
    SiteFactory(hostname="pycon", port=80, root_page=parent)
    page.copy_for_translation(locale=locale("it"))
    query = """
    query Page ($hostname: String!, $language: String!, $slug: String!) {
        cmsPage(hostname: $hostname, language: $language, slug: $slug){
            ...on GenericPage {
                title
                body {
                    ...on TextSection {
                        title
                    }
                }
            }
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "pycon", "slug": "bubble-tea", "language": "de"}
    )

    assert response["data"] == {"cmsPage": None}


def test_page_not_found(graphql_client):
    SiteFactory(hostname="not-found", port=80)
    query = """
    query Page ($hostname: String!, $language: String!, $slug: String!) {
        cmsPage(hostname: $hostname, language: $language, slug: $slug){
            ...on GenericPage {
                body {
                    ...on TextSection {
                        title
                    }
                }
            }
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "not-found", "slug": "hot-tea", "language": "en"}
    )
    assert response["data"] == {"cmsPage": None}


def test_page_site_not_found(graphql_client):
    query = """
    query Page ($hostname: String!, $language: String!, $slug: String!) {
        cmsPage(hostname: $hostname, language: $language, slug: $slug){
            ...on SiteNotFoundError {
                message
            }
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "not-found", "slug": "hot-tea", "language": "en"}
    )
    assert response["data"] == {"cmsPage": {"message": "Site `not-found` not found"}}


def test_page_filter_by_site_and_language(graphql_client, locale):
    root_site_1 = GenericPageFactory()
    root_site_2 = GenericPageFactory()
    page_1 = GenericPageFactory(
        slug="bubble-tea",
        locale=locale("en"),
        parent=root_site_1,
        body__0__text_section__title__value="I've Got a Lovely Bunch of Coconuts",
    )
    page_2 = GenericPageFactory(
        slug="chocolate",
        locale=locale("en"),
        parent=root_site_2,
        body__0__text_section__title__value="There they are, all standing in a row",
    )
    page_1.save_revision().publish()
    page_2.save_revision().publish()
    SiteFactory(hostname="site1", port=80, root_page=root_site_1)
    SiteFactory(hostname="site2", port=80, root_page=root_site_2)
    page_1_it = page_1.copy_for_translation(locale=locale("it"))
    page_1_it.save_revision().publish()
    page_2_it = page_2.copy_for_translation(locale=locale("it"))
    page_2_it.save_revision().publish()

    query = """
    query Page ($hostname: String!, $language: String!, $slug: String!) {
        cmsPage(hostname: $hostname, language: $language, slug: $slug){
            ...on GenericPage {
                body {
                    ...on TextSection {
                        title
                    }
                }
            }
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "site2", "slug": "chocolate", "language": "en"}
    )

    assert response["data"] == {
        "cmsPage": {"body": [{"title": "There they are, all standing in a row"}]}
    }

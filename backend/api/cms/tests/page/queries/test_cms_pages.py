import datetime
from collections.abc import Callable

from django.db import connection
from django.test.utils import CaptureQueriesContext
from wagtail.models import Locale, PageViewRestriction
import pytest
from api.cms.tests.factories import GenericPageFactory, SiteFactory
from api.tests.fixtures import NewGraphQLClient
from conferences.tests.factories import ConferenceFactory, DeadlineFactory

pytestmark = pytest.mark.django_db


def test_pages(graphql_client, locale):
    parent = GenericPageFactory()
    parent.save_revision().publish()
    page_1 = GenericPageFactory(
        slug="bubble-tea",
        locale=locale("en"),
        parent=parent,
        body__0__text_section__title__value="I've Got a Lovely Bunch of Coconuts",
    )
    page_1.save_revision().publish()
    page_2 = GenericPageFactory(
        slug="chocolate",
        locale=locale("en"),
        parent=parent,
        body__0__text_section__title__value="There they are, all standing in a row",
    )
    page_2.save_revision().publish()
    SiteFactory(hostname="pycon", port=80, root_page=parent)

    query = """
    query Page ($hostname: String!, $language: String!) {
        cmsPages(hostname: $hostname, language: $language){
            body {
                ...on TextSection {
                    title
                }
            }
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "pycon", "language": "en"}
    )

    assert response["data"] == {
        "cmsPages": [
            {"body": []},
            {"body": [{"title": "I've Got a Lovely Bunch of Coconuts"}]},
            {"body": [{"title": "There they are, all standing in a row"}]},
        ]
    }


def test_restricted_pages_are_not_returned(graphql_client, locale):
    parent = GenericPageFactory()
    parent.save_revision().publish()
    page_1 = GenericPageFactory(
        slug="bubble-tea",
        locale=locale("en"),
        parent=parent,
        body__0__text_section__title__value="I've Got a Lovely Bunch of Coconuts",
    )
    page_1.save_revision().publish()
    PageViewRestriction.objects.create(
        page=page_1, restriction_type="password", password="ticket"
    )

    page_2 = GenericPageFactory(
        slug="chocolate",
        locale=locale("en"),
        parent=parent,
        body__0__text_section__title__value="There they are, all standing in a row",
    )
    page_2.save_revision().publish()
    SiteFactory(hostname="pycon", port=80, root_page=parent)

    query = """
    query Page ($hostname: String!, $language: String!) {
        cmsPages(hostname: $hostname, language: $language){
            id
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "pycon", "language": "en"}
    )

    assert response["data"] == {
        "cmsPages": [
            {"id": str(parent.id)},
            {"id": str(page_2.id)},
        ]
    }


def test_pages_site_not_found(graphql_client):
    query = """
    query Page ($hostname: String!, $language: String!) {
        cmsPages(hostname: $hostname, language: $language){
            body {
                ...on TextSection {
                    title
                }
            }
        }
    }
    """

    response = graphql_client.query(
        query, variables={"hostname": "not-found", "slug": "hot-tea", "language": "en"}
    )

    assert response["data"] == {"cmsPages": []}


def test_pages_share_one_deadline_lookup(
    graphql_client: NewGraphQLClient, locale: Callable[[str], Locale]
) -> None:
    DeadlineFactory(
        conference=ConferenceFactory(hostname="pycon"),
        type="cfp",
        end=datetime.datetime(2027, 1, 15, 12, tzinfo=datetime.UTC),
    )
    parent = GenericPageFactory()
    parent.save_revision().publish()
    for slug in ["cfp", "grants"]:
        GenericPageFactory(
            slug=slug,
            locale=locale("en"),
            parent=parent,
            body__0__text_section__title__value="Until {{deadline:cfp}}",
        ).save_revision().publish()
    SiteFactory(hostname="pycon", port=80, root_page=parent)

    with CaptureQueriesContext(connection) as queries:
        response = graphql_client.query(
            """
            query Pages ($hostname: String!, $language: String!) {
                cmsPages(hostname: $hostname, language: $language){
                    body {
                        ...on TextSection {
                            title
                        }
                    }
                }
            }
            """,
            variables={"hostname": "pycon", "language": "en"},
        )

    assert response["data"]["cmsPages"] == [
        {"body": []},
        {"body": [{"title": "Until January 15, 2027"}]},
        {"body": [{"title": "Until January 15, 2027"}]},
    ]
    assert (
        len(
            [
                query
                for query in queries.captured_queries
                if '"conferences_deadline"' in query["sql"]
            ]
        )
        == 1
    )

import csv
import io
from datetime import UTC, datetime

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.urls import reverse

from conferences.tests.factories import ConferenceFactory
from languages.tests.factories import LanguageFactory
from media_partners.models import Community, MediaPartnership
from media_partners.tests.factories import CommunityFactory, MediaPartnershipFactory
from users.tests.factories import UserFactory

pytestmark = pytest.mark.django_db

Status = MediaPartnership.Status

COLUMNS = [
    "Community",
    "Lingua",
    "Nome contatto",
    "Email",
    "Contattato",
    "Accettato",
    "Note",
    "TODO",
    "Da contattare per primi",
    "Assegnato",
    "Sconto Biglietti",
    "Voucher",
]


IMPORT_URL = reverse("admin:media-partners-import-notion")


def notion_csv(*rows):
    file = io.StringIO()
    writer = csv.DictWriter(file, fieldnames=COLUMNS, restval="")
    writer.writeheader()
    writer.writerows(rows)
    return SimpleUploadedFile("notion.csv", file.getvalue().encode("utf-8-sig"))


@pytest.fixture
def superuser_client(client, admin_superuser, mocker):
    mocker.patch(
        "custom_admin.template_backends.AstroContentLoader.get_contents",
        return_value="{% block content %}{% endblock %}",
    )
    client.force_login(admin_superuser)
    return client


@pytest.fixture
def import_notion(superuser_client):
    def run(conference, *rows, dry_run=False):
        data = {"conference": conference.pk, "csv_file": notion_csv(*rows)}
        if dry_run:
            data["dry_run"] = "on"
        response = superuser_client.post(IMPORT_URL, data)
        assert response.status_code == 200
        return response.context["report"]

    return run


@pytest.mark.parametrize(
    ("notion_name", "community_name"),
    [
        ("PyBari", "Python Bari"),
        ("Schrodinger Hat", "Schrödinger Hat"),
        ("SheTech", "She Tech"),
        ("Data Masters", "DataMasters"),
        ("WTM ITALIA", "WTM Italia"),
        ("PLUG / Come to code", "Come to Code"),
    ],
)
def test_notion_names_match_the_community_written_differently(
    import_notion, notion_name, community_name
):
    community = CommunityFactory(name=community_name)
    conference = ConferenceFactory()

    import_notion(conference, {"Community": notion_name})

    assert Community.objects.get() == community
    assert MediaPartnership.objects.get().community == community


def test_notion_name_matches_the_full_name_but_not_a_similar_name(import_notion):
    pymi = CommunityFactory(name="Python Milano", full_name="PyMI")
    CommunityFactory(name="PyRoma")
    conference = ConferenceFactory()

    import_notion(conference, {"Community": "PyMI"}, {"Community": "PyData Roma"})

    assert set(MediaPartnership.objects.values_list("community__name", flat=True)) == {
        pymi.name,
        "PyData Roma",
    }


def test_sponsor_data_wins_over_notion(import_notion):
    community = CommunityFactory(name="Python Pescara", website="https://pescara.dev")
    partnership = MediaPartnershipFactory(
        community=community, status=Status.PUBLISHED, notes=""
    )
    LanguageFactory(code="it")
    volunteer = UserFactory(full_name="Ada Lovelace", is_staff=True)

    import_notion(
        partnership.conference,
        {
            "Community": "PyPescara",
            "Lingua": "IT",
            "Nome contatto": "Paolo",
            "Contattato": "Yes",
            "Note": "Logo received",
            "Assegnato": "Ada Lovelace",
        },
    )

    community.refresh_from_db()
    partnership.refresh_from_db()
    assert community.name == "Python Pescara"
    assert community.website == "https://pescara.dev"
    assert community.language.code == "it"
    assert list(community.contacts.values_list("name", "email")) == [("Paolo", "")]
    assert partnership.status == Status.PUBLISHED
    assert partnership.assignee == volunteer
    assert partnership.notes == "Notes: Logo received"


@pytest.mark.parametrize(
    ("contacted", "accepted", "conference_end", "status"),
    [
        ("No", "No", datetime(2099, 1, 1, tzinfo=UTC), Status.TO_CONTACT),
        ("Yes", "No", datetime(2099, 1, 1, tzinfo=UTC), Status.CONTACTED),
        ("Yes", "No", datetime(2020, 1, 1, tzinfo=UTC), Status.NO_REPLY),
        ("No", "Yes", datetime(2020, 1, 1, tzinfo=UTC), Status.ACCEPTED),
    ],
)
def test_status_comes_from_the_checkboxes(
    import_notion, contacted, accepted, conference_end, status
):
    conference = ConferenceFactory(end=conference_end)

    import_notion(
        conference,
        {"Community": "GrUSP", "Contattato": contacted, "Accettato": accepted},
    )

    assert MediaPartnership.objects.get().status == status


@pytest.mark.parametrize(
    ("names", "emails", "contacts", "notes"),
    [
        (
            "Ada; Grace",
            "ada@example.org; grace@example.org",
            {("Ada", "ada@example.org"), ("Grace", "grace@example.org")},
            "",
        ),
        (
            "Ada",
            "ada@example.org grace@example.org",
            {("", "ada@example.org"), ("", "grace@example.org")},
            "Contacts from Notion: Ada",
        ),
        (
            "",
            "ada@example.orggrace@example.org",
            set(),
            "Contacts from Notion: ada@example.orggrace@example.org",
        ),
        ("", "da cercare", set(), "Contacts from Notion: da cercare"),
    ],
)
def test_contacts_are_split_and_what_cannot_be_parsed_goes_in_the_notes(
    import_notion, names, emails, contacts, notes
):
    conference = ConferenceFactory()

    import_notion(
        conference, {"Community": "GrUSP", "Nome contatto": names, "Email": emails}
    )

    community = Community.objects.get()
    assert set(community.contacts.values_list("name", "email")) == contacts
    assert MediaPartnership.objects.get().notes == notes


def test_url_names_and_do_not_contact_rows(import_notion):
    conference = ConferenceFactory()
    long_url = f"https://{'a' * 250}.org"

    report = import_notion(
        conference,
        {"Community": "https://www.assintel.it/soci/"},
        {
            "Community": "Data Pizza",
            "Da contattare per primi": "NON CONTATTARE",
            "Note": "Free tickets",
        },
        {"Community": "https://"},
        {"Community": "https://"},
        {"Community": long_url},
    )

    assintel = Community.objects.get(name="assintel.it")
    assert assintel.website == "https://www.assintel.it/soci/"
    assert assintel.is_active
    data_pizza = Community.objects.get(name="Data Pizza")
    assert data_pizza.is_active
    assert data_pizza.notes == (
        f"Not contacted for {conference.code}: NON CONTATTARE Free tickets"
    )
    assert Community.objects.get(name__startswith="aaa").website == ""
    assert report.count("Skipped, no name: https://") == 2
    assert set(MediaPartnership.objects.values_list("community__name", flat=True)) == {
        "assintel.it",
        long_url.removeprefix("https://")[:200],
    }


def test_reimport_fills_in_the_email_of_a_contact_known_by_name(import_notion):
    conference = ConferenceFactory()

    import_notion(conference, {"Community": "GrUSP", "Nome contatto": "Ada"})
    import_notion(
        conference,
        {"Community": "GrUSP", "Nome contatto": "Ada", "Email": "ada@example.org"},
    )

    community = Community.objects.get()
    assert list(community.contacts.values_list("name", "email")) == [
        ("Ada", "ada@example.org")
    ]


@pytest.mark.parametrize(
    ("content", "error"),
    [
        ("Community\nKäse".encode("latin-1"), "Save the CSV as UTF-8"),
        (b"Name\nGrUSP", "The CSV has no Community column."),
    ],
)
def test_a_bad_csv_is_a_form_error(superuser_client, content, error):
    conference = ConferenceFactory()

    response = superuser_client.post(
        IMPORT_URL,
        {
            "conference": conference.pk,
            "csv_file": SimpleUploadedFile("notion.csv", content),
        },
    )

    assert response.status_code == 200
    assert error in response.context["form"].errors["csv_file"][0]
    assert not Community.objects.exists()


def test_dry_run_reports_the_matches_and_saves_nothing(import_notion):
    CommunityFactory(name="Python Bari")
    conference = ConferenceFactory()

    report = import_notion(
        conference, {"Community": "PyBari"}, {"Community": "GrUSP"}, dry_run=True
    )

    assert report == [
        "Matched: PyBari -> Python Bari",
        "New community: GrUSP",
    ]
    assert Community.objects.get().name == "Python Bari"
    assert not MediaPartnership.objects.exists()


def test_import_needs_permission_to_add_media_partnerships(client, admin_user):
    client.force_login(admin_user)
    conference = ConferenceFactory()

    response = client.post(
        IMPORT_URL,
        {"conference": conference.pk, "csv_file": notion_csv({"Community": "GrUSP"})},
    )

    assert response.status_code == 403
    assert not Community.objects.exists()

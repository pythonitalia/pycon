import re
from urllib.parse import urlparse

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db.models import Q
from django.utils import timezone

from languages.models import Language
from media_partners.models import Community, CommunityContact, MediaPartnership
from users.models import User

EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")


def import_notion_rows(conference, rows):
    report = []
    for row in rows:
        name = _cell(row, "Community")
        if not name:
            continue

        community, created = _get_or_create_community(name, row)
        if community is None:
            report.append(f"Skipped, no name: {name}")
            continue

        report.append(
            f"New community: {community.name}"
            if created
            else f"Matched: {name} -> {community.name}"
        )
        notes = _add_contacts(community, row)
        if "non contatt" in _cell(row, "Da contattare per primi").lower():
            _note_not_contacted(conference, community, row)
            report.append(f"Not to contact, no partnership: {community.name}")
            continue

        _import_partnership(conference, community, row, notes)

    return report


def _cell(row, column):
    return (row.get(column) or "").strip()


def _get_or_create_community(name, row):
    website = ""
    if name.startswith("http"):
        website = name.rstrip(",")
        name = urlparse(website).netloc.removeprefix("www.")
        if len(website) > Community._meta.get_field("website").max_length:
            website = ""

    name = name[: Community._meta.get_field("name").max_length]
    if not name:
        return None, False

    communities = Community.objects.all()
    community = None
    for part in name.split("/"):
        community = community or communities.find_by_name(part)

    created = community is None
    if created:
        community = Community.objects.create(name=name, website=website)

    if community.language is None:
        community.language = Language.objects.filter(
            code=_cell(row, "Lingua").lower()
        ).first()

    community.save()
    return community, created


def _note_not_contacted(conference, community, row):
    reason = " ".join(
        filter(None, [_cell(row, "Da contattare per primi"), _cell(row, "Note")])
    )
    line = f"Not contacted for {conference.code}: {reason}"
    if line not in community.notes:
        community.notes = "\n".join(filter(None, [community.notes, line]))
        community.save(update_fields=["notes", "modified"])


def _add_contacts(community, row):
    raw_emails = _cell(row, "Email")
    emails = EMAIL_RE.findall(raw_emails)
    if raw_emails.count("@") != len(emails) or not all(map(_is_email, emails)):
        emails = []
    names = [n.strip() for n in re.split(r"[;,]", _cell(row, "Nome contatto"))]
    names = [n for n in names if n]

    leftovers = []
    if emails and len(names) == len(emails):
        contacts = list(zip(names, emails))
    elif emails:
        contacts = [("", email) for email in emails]
        leftovers += names
    else:
        contacts = [(name, "") for name in names]
    if raw_emails and not emails:
        leftovers.append(raw_emails)

    for name, email in contacts:
        if email and community.contacts.filter(email__iexact=email).exists():
            continue

        named = community.contacts.filter(name__iexact=name).first() if name else None
        if named and not email:
            continue

        if named and not named.email:
            named.email = email
            named.save(update_fields=["email"])
        else:
            CommunityContact.objects.create(community=community, name=name, email=email)

    return [f"Contacts from Notion: {', '.join(leftovers)}"] if leftovers else []


def _is_email(value):
    try:
        validate_email(value)
    except ValidationError:
        return False
    return True


def _import_partnership(conference, community, row, notes):
    for label, column in [
        ("Notes", "Note"),
        ("TODO", "TODO"),
        ("Contact first", "Da contattare per primi"),
    ]:
        if value := _cell(row, column):
            notes.append(f"{label}: {value}")

    assignee = None
    if assignee_name := _cell(row, "Assegnato").split(",")[0].strip():
        assignee = User.objects.filter(
            Q(full_name__iexact=assignee_name) | Q(email__iexact=assignee_name),
            is_staff=True,
        ).first()
        if assignee is None:
            notes.append(f"Assigned in Notion to {assignee_name}")

    partnership, _ = MediaPartnership.objects.get_or_create(
        conference=conference,
        community=community,
        defaults={"status": _status(conference, row)},
    )
    partnership.assignee = partnership.assignee or assignee
    partnership.notes = partnership.notes or "\n".join(notes)
    partnership.save()


def _status(conference, row):
    if _cell(row, "Accettato") == "Yes":
        return MediaPartnership.Status.ACCEPTED

    if _cell(row, "Contattato") == "Yes":
        if conference.end and conference.end < timezone.now():
            return MediaPartnership.Status.NO_REPLY
        return MediaPartnership.Status.CONTACTED

    return MediaPartnership.Status.TO_CONTACT

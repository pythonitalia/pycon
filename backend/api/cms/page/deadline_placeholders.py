import dataclasses
import functools
import re
from typing import Literal, Self, cast

from django.utils import formats, translation
from wagtail.models import Page
from wagtail.rich_text import RichText

from conferences import models as conference_models
from conferences.models.deadline import ANYWHERE_ON_EARTH, SINGLE_DEADLINE_TYPES

PLACEHOLDER_RE = re.compile(
    r"""
    \{\{ \s*
    deadline:(?P<type>\w+)        # deadline type, e.g. cfp
    (?: :(?P<edge>start|end) )?   # which date to show, the end if omitted
    \s* \}\}
    """,
    re.VERBOSE,
)

# Matches the frontend's Intl.DateTimeFormat with a long month.
DATE_FORMATS = {"en": "F j, Y", "it": "j F Y"}

AOE_LINK = (
    '<a href="https://www.timeanddate.com/time/zones/aoe" '
    'target="_blank" rel="noopener noreferrer">AoE</a>'
)


def format_deadline(
    deadline: conference_models.Deadline,
    edge: Literal["start", "end"],
    language: str,
    *,
    html: bool,
) -> str | None:
    moment = deadline.start if edge == "start" else deadline.end

    if moment is None:
        return None

    if edge == "end" and deadline.ends_anywhere_on_earth:
        day = moment.astimezone(ANYWHERE_ON_EARTH).date()
        suffix = f" {AOE_LINK}" if html else " (Anywhere on Earth)"
    else:
        day = moment.astimezone(deadline.conference.timezone).date()
        suffix = ""

    with translation.override(language):
        text = formats.date_format(day, DATE_FORMATS.get(language, "F j, Y"))

    # Django capitalises Italian month names, Italian writes them lowercase.
    return (text.lower() if language == "it" else text) + suffix


class DeadlinePlaceholders:
    def __init__(self, *, hostname: str, language: str) -> None:
        self.hostname = hostname
        self.language = language

    @classmethod
    def for_page(cls, page: Page) -> Self | None:
        site = page.get_site()

        if not site:
            return None

        return cls(hostname=site.hostname, language=page.locale.language_code)

    @functools.cached_property
    def deadlines(self) -> dict[str, conference_models.Deadline]:
        # Ascending, so the dict keeps the latest deadline of each type.
        deadlines = (
            conference_models.Deadline.objects.filter(
                conference__hostname=self.hostname, type__in=SINGLE_DEADLINE_TYPES
            )
            .select_related("conference")
            .order_by("start", "id")
        )
        return {deadline.type: deadline for deadline in deadlines}

    def fill[T](self, value: T) -> T:
        return cast(T, self._fill(value))

    def _fill(self, value: object) -> object:
        match value:
            case str() | RichText():
                text = str(value)

                if "{{" not in text:
                    return value

                html = isinstance(value, RichText)
                return PLACEHOLDER_RE.sub(
                    lambda match: self._replace(match, html=html), text
                )
            case list():
                return [self._fill(item) for item in value]
            case _ if dataclasses.is_dataclass(value) and not isinstance(value, type):
                for field in dataclasses.fields(value):
                    setattr(value, field.name, self._fill(getattr(value, field.name)))
                return value
            case _:
                return value

    def _replace(self, match: re.Match[str], *, html: bool) -> str:
        deadline = self.deadlines.get(match["type"].lower())

        if not deadline:
            return match[0]

        edge: Literal["start", "end"] = "start" if match["edge"] == "start" else "end"
        return format_deadline(deadline, edge, self.language, html=html) or match[0]

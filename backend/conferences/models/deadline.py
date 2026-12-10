import datetime
from enum import Enum

from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from model_utils import Choices
from model_utils.models import TimeFramedModel

from i18n.fields import I18nCharField, I18nTextField


ANYWHERE_ON_EARTH = datetime.timezone(datetime.timedelta(hours=-12), "AoE")


def end_of_day_anywhere_on_earth(day: datetime.date) -> datetime.datetime:
    return datetime.datetime.combine(
        day, datetime.time(23, 59, 59), tzinfo=ANYWHERE_ON_EARTH
    )


class DeadlineStatus(Enum):
    IN_THE_FUTURE = "in-the-future"
    HAPPENING_NOW = "happening-now"
    IN_THE_PAST = "in-the-past"


class Deadline(TimeFramedModel):
    TYPES = Choices(
        ("cfp", _("Call for proposal")),
        ("voting", _("Voting")),
        ("refund", _("Ticket refund")),
        ("grants", _("Grants")),
        ("badge_preview", _("Badge preview")),
        ("invitation_letter_request", _("Invitation letter request")),
        ("grants_waiting_list_update", _("Grants waiting list update")),
        ("custom", _("Custom deadline")),
    )

    conference = models.ForeignKey(
        "conferences.Conference",
        on_delete=models.CASCADE,
        verbose_name=_("conference"),
        related_name="deadlines",
    )

    name = I18nCharField(_("name"), max_length=100)
    description = I18nTextField(_("description"), blank=True, null=True)
    type = models.CharField(_("type"), choices=TYPES, max_length=256)
    ends_anywhere_on_earth = models.BooleanField(
        _("ends anywhere on earth"),
        default=False,
        help_text=_(
            "Closes at the end of the end date, Anywhere on Earth (UTC-12). "
            "Only the day of the end date counts, its time is ignored."
        ),
    )

    def __str__(self):
        return f"{self.type} ({self.name}) <{self.conference.code}>"

    @property
    def status(self) -> DeadlineStatus:
        now = timezone.now()

        if now >= self.start and now <= self.end:
            return DeadlineStatus.HAPPENING_NOW

        if self.start > now:
            return DeadlineStatus.IN_THE_FUTURE

        return DeadlineStatus.IN_THE_PAST


# Custom deadlines can repeat; a conference has one deadline of every other type.
SINGLE_DEADLINE_TYPES = [
    type_ for type_, _ in Deadline.TYPES if type_ != Deadline.TYPES.custom
]

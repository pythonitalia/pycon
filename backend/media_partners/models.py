from django.db import models, transaction
from django.db.models.functions import Lower
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from imagekit.models import ImageSpecField
from imagekit.processors import ResizeToFit
from model_utils import FieldTracker
from model_utils.models import TimeStampedModel

from custom_admin.audit import create_change_admin_log_entry
from media_partners.querysets import CommunityQuerySet, MediaPartnershipQuerySet


class InvalidStatusTransition(Exception):
    pass


def _logo_optimized():
    # Same spec as Sponsor.image_optimized: logos copied from sponsors reuse the
    # resized files the sponsors already generated.
    return ImageSpecField(
        source="logo",
        processors=[ResizeToFit(800, 400)],
        format="PNG",
        options={"quality": 60},
    )


class Community(TimeStampedModel):
    class Kind(models.TextChoices):
        PYTHON_COMMUNITY = "python_community", _("Python community")
        DIVERSITY = "diversity", _("Diversity")
        ASSOCIATION = "association", _("Association")
        OTHER = "other", _("Other")

    name = models.CharField(
        _("name"),
        max_length=200,
        help_text=_("The name shown on the website."),
    )
    full_name = models.CharField(
        _("full name"),
        max_length=200,
        blank=True,
        help_text=_("Longer name used internally, e.g. Python Milano for PyMI."),
    )
    description = models.TextField(
        _("description"),
        blank=True,
        help_text=_("What the community is and who it reaches."),
    )
    kind = models.CharField(
        _("kind"), max_length=30, choices=Kind.choices, default=Kind.OTHER
    )
    website = models.URLField(_("website"), blank=True)
    logo = models.ImageField(
        _("logo"), null=True, blank=True, upload_to="media-partners"
    )
    logo_optimized = _logo_optimized()
    language = models.ForeignKey(
        "languages.Language",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        verbose_name=_("language"),
        related_name="+",
    )
    contact_via = models.CharField(
        _("contact via"),
        max_length=200,
        blank=True,
        help_text=_("Who or what to go through to reach this community."),
    )
    is_active = models.BooleanField(
        _("is active"),
        default=True,
        help_text=_(
            "Inactive communities are not offered when adding a media partnership."
        ),
    )
    notes = models.TextField(_("notes"), blank=True)

    objects = CommunityQuerySet().as_manager()

    class Meta:
        ordering = ["name"]
        verbose_name = _("community")
        verbose_name_plural = _("communities")
        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                name="unique_community_name_case_insensitive",
                violation_error_message=_("A community with this name already exists."),
            )
        ]

    def __str__(self):
        return self.name


class CommunityContact(models.Model):
    community = models.ForeignKey(
        Community,
        on_delete=models.CASCADE,
        related_name="contacts",
        verbose_name=_("community"),
    )
    name = models.CharField(_("name"), max_length=200, blank=True)
    email = models.EmailField(_("email"), blank=True)

    class Meta:
        verbose_name = _("community contact")
        verbose_name_plural = _("community contacts")
        constraints = [
            models.UniqueConstraint(
                "community",
                Lower("email"),
                name="unique_community_contact_email_case_insensitive",
                condition=~models.Q(email=""),
                violation_error_message=_(
                    "This email is already a contact of this community."
                ),
            ),
            models.CheckConstraint(
                condition=~models.Q(name="", email=""),
                name="community_contact_has_name_or_email",
                violation_error_message=_("Enter a name or an email."),
            ),
        ]

    def __str__(self):
        if self.name and self.email:
            return f"{self.name} <{self.email}>"
        return self.name or self.email


class MediaPartnershipStatus(models.TextChoices):
    # The board shows one column per status, in this order.
    TO_CONTACT = "to_contact", _("To contact")
    CONTACTED = "contacted", _("Contacted")
    NO_REPLY = "no_reply", _("No reply")
    ACCEPTED = "accepted", _("Accepted")
    PUBLISHED = "published", _("Published on the website")
    FOLLOW_UP_SENT = "follow_up_sent", _("Follow-up sent")
    DECLINED = "declined", _("Declined")


class MediaPartnership(TimeStampedModel):
    Status = MediaPartnershipStatus

    # Partnerships with these statuses are shown on the website.
    PUBLISHED_STATUSES = (Status.PUBLISHED, Status.FOLLOW_UP_SENT)

    ALLOWED_TRANSITIONS = {
        Status.TO_CONTACT: {Status.CONTACTED},
        Status.CONTACTED: {
            Status.TO_CONTACT,
            Status.ACCEPTED,
            Status.DECLINED,
            Status.NO_REPLY,
        },
        Status.NO_REPLY: {Status.CONTACTED, Status.ACCEPTED, Status.DECLINED},
        Status.DECLINED: {Status.ACCEPTED},
        Status.ACCEPTED: {Status.DECLINED, Status.PUBLISHED},
        Status.PUBLISHED: {Status.FOLLOW_UP_SENT},
        Status.FOLLOW_UP_SENT: set(),
    }

    conference = models.ForeignKey(
        "conferences.Conference",
        on_delete=models.CASCADE,
        related_name="media_partnerships",
        verbose_name=_("conference"),
    )
    community = models.ForeignKey(
        Community,
        on_delete=models.PROTECT,
        related_name="partnerships",
        verbose_name=_("community"),
    )
    assignee = models.ForeignKey(
        "users.User",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="+",
        limit_choices_to={"is_staff": True},
        verbose_name=_("assignee"),
    )
    status = models.CharField(
        _("status"),
        max_length=30,
        choices=Status.choices,
        default=Status.TO_CONTACT,
    )
    logo = models.ImageField(
        _("logo"),
        null=True,
        blank=True,
        upload_to="media-partners",
        help_text=_("Leave empty to use the community logo."),
    )
    logo_optimized = _logo_optimized()
    website = models.URLField(
        _("website"),
        blank=True,
        help_text=_("Leave empty to use the community website."),
    )
    notes = models.TextField(_("notes"), blank=True)
    position = models.PositiveIntegerField(
        _("position"),
        default=0,
        help_text=_("Order within its status column on the board."),
    )

    objects = MediaPartnershipQuerySet().as_manager()
    status_tracker = FieldTracker(fields=["status"])

    class Meta:
        verbose_name = _("media partnership")
        verbose_name_plural = _("media partnerships")
        constraints = [
            models.UniqueConstraint(
                fields=["conference", "community"],
                name="unique_media_partnership_per_conference",
            ),
            models.CheckConstraint(
                condition=models.Q(status__in=MediaPartnershipStatus.values),
                name="media_partnership_status_is_valid",
            ),
        ]

    def __str__(self):
        return f"{self.community} ({self.conference})"

    @property
    def display_logo(self):
        return self.logo or self.community.logo

    @property
    def display_logo_optimized(self):
        if self.logo:
            return self.logo_optimized
        if self.community.logo:
            return self.community.logo_optimized
        return None

    @property
    def display_website(self) -> str:
        return self.website or self.community.website

    def save(self, *args, **kwargs):
        if not self._state.adding:
            if self.status_tracker.has_changed("status"):
                raise InvalidStatusTransition(
                    "Use partnership.transition_to(status, changed_by=user) "
                    "to change the status."
                )
            update_fields = kwargs.get("update_fields")
            if update_fields is None:
                update_fields = [
                    field.name
                    for field in self._meta.concrete_fields
                    if not field.primary_key
                ]
            # A stale copy would write back an old status over transition_to().
            kwargs["update_fields"] = [
                name for name in update_fields if name != "status"
            ]

        super().save(*args, **kwargs)

    def can_transition_to(self, status: MediaPartnershipStatus) -> bool:
        return status in self.ALLOWED_TRANSITIONS[self.status]

    def transition_to(self, status: MediaPartnershipStatus, *, changed_by) -> None:
        # The check runs on the locked row, not on self: another admin may have
        # moved this partnership since self was loaded.
        with transaction.atomic():
            locked = MediaPartnership.objects.select_for_update().get(pk=self.pk)

            if not locked.can_transition_to(status):
                target_label = dict(MediaPartnership.Status.choices).get(status, status)
                raise InvalidStatusTransition(
                    f"{self} cannot go from {locked.get_status_display()} "
                    f"to {target_label}"
                )

            # update() skips save() and post_save: side effects of a status
            # change belong in transition_to(), not in a signal receiver.
            MediaPartnership.objects.filter(pk=locked.pk).update(
                status=status, modified=timezone.now()
            )
            create_change_admin_log_entry(
                changed_by,
                self,
                change_message=(
                    f"Status changed from '{locked.status}' to '{status}'."
                ),
            )

        self.refresh_from_db(fields=["status", "modified"])

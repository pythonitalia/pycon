from django.apps import apps
from django.db import models
from django.db.models import F, OuterRef, Prefetch, Subquery

from conferences.querysets import ConferenceQuerySetMixin
from media_partners.names import name_key


def newest_first(prefix=""):
    # Conference.start is nullable, and Postgres puts NULLs first on DESC.
    return (F(f"{prefix}start").desc(nulls_last=True), f"-{prefix}id")


class CommunityQuerySet(models.QuerySet):
    def addable_to(self, conference_id):
        return self.filter(is_active=True).exclude(
            partnerships__conference_id=conference_id
        )

    def with_editions(self):
        MediaPartnership = apps.get_model("media_partners", "MediaPartnership")
        # Sets community.newest_editions: its partnerships, newest conference first.
        return self.prefetch_related(
            Prefetch(
                "partnerships",
                queryset=MediaPartnership.objects.select_related("conference").order_by(
                    *newest_first("conference__")
                ),
                to_attr="newest_editions",
            )
        )

    def with_last_edition(self):
        MediaPartnership = apps.get_model("media_partners", "MediaPartnership")
        last = MediaPartnership.objects.filter(community=OuterRef("pk")).order_by(
            *newest_first("conference__")
        )
        return self.annotate(
            last_conference=Subquery(last.values("conference__code")[:1]),
            last_status=Subquery(last.values("status")[:1]),
            last_conference_start=Subquery(last.values("conference__start")[:1]),
        )

    def find_by_name(self, name):
        key = name_key(name)
        if not key:
            return None

        for community in self:
            if key in {name_key(community.name), name_key(community.full_name)}:
                return community

        return None


class MediaPartnershipQuerySet(ConferenceQuerySetMixin, models.QuerySet):
    def published(self):
        return self.filter(status__in=self.model.PUBLISHED_STATUSES)

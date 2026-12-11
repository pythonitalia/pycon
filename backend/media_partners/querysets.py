from django.db import models

from conferences.querysets import ConferenceQuerySetMixin
from media_partners.names import name_key


class CommunityQuerySet(models.QuerySet):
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
        return self.filter(
            status__in=[
                self.model.Status.PUBLISHED,
                self.model.Status.FOLLOW_UP_SENT,
            ]
        )

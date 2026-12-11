from django.db import models

from conferences.querysets import ConferenceQuerySetMixin


class MediaPartnershipQuerySet(ConferenceQuerySetMixin, models.QuerySet):
    def published(self):
        return self.filter(
            status__in=[
                self.model.Status.PUBLISHED,
                self.model.Status.FOLLOW_UP_SENT,
            ]
        )

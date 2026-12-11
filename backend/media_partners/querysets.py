from django.db import models

from conferences.querysets import ConferenceQuerySetMixin


class MediaPartnershipQuerySet(ConferenceQuerySetMixin, models.QuerySet):
    pass

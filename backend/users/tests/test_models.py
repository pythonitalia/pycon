import pytest
from django.db import IntegrityError, transaction

from users.models import User

pytestmark = pytest.mark.django_db


def test_user_email_is_unique_and_looked_up_ignoring_case():
    user = User.objects.create(email="ester@example.org")

    assert User.objects.get(email="Ester@Example.org") == user
    with pytest.raises(IntegrityError), transaction.atomic():
        User.objects.create(email="Ester@Example.org")

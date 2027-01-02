from schedule.tests.factories import (
    ScheduleItemAdditionalSpeakerFactory,
    ScheduleItemFactory,
)
from submissions.tests.factories import SubmissionCoSpeakerFactory
import pytest
from django.core import exceptions
from pytest import mark
from schedule.models import ScheduleItem


@mark.django_db
def test_title_cannot_be_blank_if_type_is_custom():
    schedule_item = ScheduleItemFactory(type=ScheduleItem.TYPES.custom, title="")

    with pytest.raises(exceptions.ValidationError) as e:
        schedule_item.clean()

    assert "You have to specify a title when using the type `custom`" in str(e.value)


@mark.django_db
def test_custom_item_with_title_is_correct():
    schedule_item = ScheduleItemFactory(type=ScheduleItem.TYPES.custom, title="Hello")
    schedule_item.clean()


@mark.django_db
def test_save_with_update_fields():
    schedule_item = ScheduleItemFactory(type=ScheduleItem.TYPES.custom, title="Hello")

    schedule_item.title = "Example"
    schedule_item.save(update_fields=["title"])
    schedule_item.refresh_from_db()

    assert schedule_item.title == "Example"


@mark.django_db
def test_speakers_include_accepted_submission_co_speakers():
    schedule_item = ScheduleItemFactory(type=ScheduleItem.TYPES.talk)
    co_speaker = SubmissionCoSpeakerFactory(
        submission=schedule_item.submission, accepted=True
    )
    SubmissionCoSpeakerFactory(submission=schedule_item.submission)
    SubmissionCoSpeakerFactory(
        submission=schedule_item.submission, user=None, email="pending@example.org"
    )
    additional_speaker = ScheduleItemAdditionalSpeakerFactory(
        scheduleitem=schedule_item
    )
    ScheduleItemAdditionalSpeakerFactory(
        scheduleitem=schedule_item, user=co_speaker.user
    )

    assert schedule_item.speakers == [
        schedule_item.submission.speaker,
        co_speaker.user,
        additional_speaker.user,
    ]

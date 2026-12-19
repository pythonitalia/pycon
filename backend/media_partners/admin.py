import csv
import io

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.translation import gettext_lazy as _
from django.utils.translation import ngettext

from conferences.models import Conference
from custom_admin.admin import HTTPS_URL_FORMFIELD_OVERRIDES
from custom_admin.audit import (
    create_addition_admin_log_entry,
    create_change_admin_log_entry,
)
from media_partners.board import transition_partnership
from media_partners.invitations import InvitationError, send_invitation
from media_partners.models import (
    Community,
    CommunityContact,
    InvalidStatusTransition,
    MediaPartnership,
)
from media_partners.notion_import import import_notion_rows
from media_partners.querysets import newest_first


class CommunityContactInline(admin.TabularInline):
    model = CommunityContact
    extra = 1


def _conferences():
    return Conference.objects.order_by(*newest_first())


class NotInConferenceFilter(admin.SimpleListFilter):
    title = _("not yet in conference")
    parameter_name = "not_in_conference"

    def lookups(self, request, model_admin):
        return [(conference.id, conference.code) for conference in _conferences()]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.exclude(partnerships__conference_id=self.value())

        return queryset


class PartnerInFilter(admin.SimpleListFilter):
    title = _("partner in")
    parameter_name = "partner_in"

    def lookups(self, request, model_admin):
        return [(conference.id, conference.code) for conference in _conferences()]

    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(partnerships__conference_id=self.value())

        return queryset


class LastEditionStatusFilter(admin.SimpleListFilter):
    title = _("last edition status")
    parameter_name = "last_status"

    def lookups(self, request, model_admin):
        return MediaPartnership.Status.choices

    def queryset(self, request, queryset):
        # last_status is annotated by CommunityAdmin.get_queryset.
        if self.value():
            return queryset.filter(last_status=self.value())

        return queryset


class AddToConferenceForm(forms.Form):
    conference = forms.ModelChoiceField(queryset=_conferences())


@admin.action(
    description='Add to a conference as "To contact"', permissions=["add_partnership"]
)
def add_to_conference(modeladmin, request, queryset):
    if request.POST.get("apply"):
        form = AddToConferenceForm(request.POST)
    else:
        form = AddToConferenceForm()

    if not form.is_valid():
        return TemplateResponse(
            request,
            "admin/media_partners/community/add_to_conference.html",
            {
                **modeladmin.admin_site.each_context(request),
                "title": "Add communities to a conference",
                "opts": modeladmin.model._meta,
                "form": form,
                "communities": queryset,
                "action_name": add_to_conference.__name__,
            },
        )

    conference = form.cleaned_data["conference"]
    added = already_in = inactive = 0
    with transaction.atomic():
        for community in queryset:
            if not community.is_active:
                inactive += 1
                continue

            partnership, created = MediaPartnership.objects.get_or_create(
                conference=conference, community=community
            )
            if not created:
                already_in += 1
                continue

            create_addition_admin_log_entry(
                request.user, partnership, change_message="Added to the conference."
            )
            added += 1

    message = ngettext(
        "Added %(count)d community to %(code)s.",
        "Added %(count)d communities to %(code)s.",
        added,
    ) % {"count": added, "code": conference.code}
    skipped = [
        f"{already_in} already in it" if already_in else "",
        f"{inactive} inactive" if inactive else "",
    ]
    if any(skipped):
        message += f" Skipped: {', '.join(filter(None, skipped))}."

    (messages.success if added else messages.warning)(request, message)
    return None


@admin.register(Community)
class CommunityAdmin(admin.ModelAdmin):
    formfield_overrides = HTTPS_URL_FORMFIELD_OVERRIDES
    list_display = (
        "name",
        "full_name",
        "kind",
        "language",
        "is_active",
        "last_edition",
    )
    list_filter = (
        "kind",
        "language",
        "is_active",
        NotInConferenceFilter,
        PartnerInFilter,
        LastEditionStatusFilter,
    )
    search_fields = (
        "name",
        "full_name",
        "description",
        "contacts__email",
        "contacts__name",
    )
    inlines = [CommunityContactInline]
    actions = [add_to_conference]

    def get_queryset(self, request):
        return (
            super().get_queryset(request).select_related("language").with_last_edition()
        )

    @admin.display(description="Last edition", ordering="last_conference_start")
    def last_edition(self, obj):
        if not obj.last_conference:
            return "-"

        status = MediaPartnership.Status(obj.last_status).label
        return f"{obj.last_conference}: {status}"

    def has_add_partnership_permission(self, request):
        return request.user.has_perm("media_partners.add_mediapartnership")

    def get_search_results(self, request, queryset, search_term):
        queryset, may_have_duplicates = super().get_search_results(
            request, queryset, search_term
        )

        if request.path == reverse("admin:autocomplete"):
            queryset = queryset.filter(is_active=True)

        return queryset, may_have_duplicates


class AssignedToMeFilter(admin.SimpleListFilter):
    title = _("assigned to me")
    parameter_name = "assigned_to_me"

    def lookups(self, request, model_admin):
        return [("yes", _("Yes"))]

    def queryset(self, request, queryset):
        if self.value() == "yes":
            return queryset.filter(assignee=request.user)

        return queryset


@admin.action(description="Assign to me", permissions=["change"])
def assign_to_me(modeladmin, request, queryset):
    for partnership in queryset:
        partnership.assignee = request.user
        partnership.save(update_fields=["assignee", "modified"])
        create_change_admin_log_entry(
            request.user, partnership, change_message="Assigned to themselves."
        )

    messages.success(request, f"Assigned {len(queryset)} media partnerships to you.")


@admin.action(description="Send invitation email", permissions=["change"])
def send_invitation_email(modeladmin, request, queryset):
    sent = 0
    for partnership in queryset.select_related("community__language", "conference"):
        try:
            send_invitation(partnership, sent_by=request.user)
        except (InvitationError, InvalidStatusTransition) as e:
            messages.error(request, str(e))
            continue

        sent += 1

    if sent:
        messages.success(request, f"Sent the invitation to {sent} communities.")


def _make_transition_action(status):
    @admin.action(description=f"Mark as {status.label.lower()}", permissions=["change"])
    def action(modeladmin, request, queryset):
        moved = 0
        for partnership in queryset:
            try:
                transition_partnership(
                    partnership, status=status, changed_by=request.user
                )
            except InvalidStatusTransition as e:
                messages.error(request, str(e))
                continue

            moved += 1

        if moved:
            messages.success(
                request,
                f"Marked {moved} media partnerships as {status.label.lower()}.",
            )

    action.__name__ = f"mark_as_{status.value}"
    return action


mark_as_to_contact = _make_transition_action(MediaPartnership.Status.TO_CONTACT)
mark_as_contacted = _make_transition_action(MediaPartnership.Status.CONTACTED)
mark_as_accepted = _make_transition_action(MediaPartnership.Status.ACCEPTED)
mark_as_declined = _make_transition_action(MediaPartnership.Status.DECLINED)
mark_as_no_reply = _make_transition_action(MediaPartnership.Status.NO_REPLY)


class NotionImportForm(forms.Form):
    conference = forms.ModelChoiceField(queryset=_conferences())
    csv_file = forms.FileField(
        label="CSV file", help_text="Notion database exported as CSV."
    )
    dry_run = forms.BooleanField(
        required=False,
        initial=True,
        help_text="Show what would be imported without saving anything.",
    )

    def clean_csv_file(self):
        try:
            text = self.cleaned_data["csv_file"].read().decode("utf-8-sig")
            rows = list(csv.DictReader(io.StringIO(text)))
        except UnicodeDecodeError as e:
            raise forms.ValidationError(
                "Save the CSV as UTF-8 and upload it again."
            ) from e
        except csv.Error as e:
            raise forms.ValidationError(f"This is not a valid CSV: {e}") from e

        if rows and "Community" not in rows[0]:
            raise forms.ValidationError("The CSV has no Community column.")

        return rows


@admin.register(MediaPartnership)
class MediaPartnershipAdmin(admin.ModelAdmin):
    formfield_overrides = HTTPS_URL_FORMFIELD_OVERRIDES
    list_display = ("community", "conference", "status", "assignee")
    list_filter = (
        "conference",
        "status",
        AssignedToMeFilter,
        "community__kind",
        "community__language",
    )
    list_select_related = ("community", "conference", "assignee")
    search_fields = ("community__name", "community__contacts__email")
    autocomplete_fields = ("community", "assignee")
    readonly_fields = ("status",)
    actions = [
        send_invitation_email,
        assign_to_me,
        mark_as_to_contact,
        mark_as_contacted,
        mark_as_accepted,
        mark_as_declined,
        mark_as_no_reply,
    ]

    change_list_template = "admin/media_partners/mediapartnership/change_list.html"

    def get_urls(self):
        return [
            path(
                "import-notion/",
                self.admin_site.admin_view(self.import_notion_view),
                name="media-partners-import-notion",
            ),
            path(
                "board/<int:conference_id>/",
                self.admin_site.admin_view(self.board_view),
                name="media-partners-board",
            ),
        ] + super().get_urls()

    def board_view(self, request, conference_id):
        conference = get_object_or_404(Conference, pk=conference_id)
        if not request.user.has_perm(
            "media_partners.change_mediapartnership", conference
        ):
            raise PermissionDenied

        changelist_url = reverse("admin:media_partners_mediapartnership_changelist")
        context = dict(
            self.admin_site.each_context(request),
            conference_id=conference.id,
            breadcrumbs=[
                {
                    "title": str(self.model._meta.app_config.verbose_name),
                    "url": reverse(
                        "admin:app_list", kwargs={"app_label": "media_partners"}
                    ),
                },
                {
                    "title": str(self.model._meta.verbose_name_plural).capitalize(),
                    "url": f"{changelist_url}?conference__id__exact={conference.id}",
                },
                {"title": f"Board: {conference.name}", "url": None},
            ],
            title="Media partners board",
        )
        return TemplateResponse(request, "astro/media-partnership-board.html", context)

    def import_notion_view(self, request):
        if not self.has_add_permission(request):
            raise PermissionDenied

        form = NotionImportForm(request.POST or None, request.FILES or None)
        report = dry_run = None
        if request.method == "POST" and form.is_valid():
            data = form.cleaned_data
            dry_run = data["dry_run"]
            with transaction.atomic():
                report = sorted(
                    import_notion_rows(data["conference"], data["csv_file"])
                )
                if dry_run:
                    transaction.set_rollback(True)

        return TemplateResponse(
            request,
            "admin/media_partners/mediapartnership/import_notion.html",
            {
                **self.admin_site.each_context(request),
                "title": "Import media partners from Notion",
                "opts": self.model._meta,
                "form": form,
                "report": report,
                "dry_run": dry_run,
            },
        )

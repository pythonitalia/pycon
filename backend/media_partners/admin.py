import csv
import io

from django import forms
from django.contrib import admin, messages
from django.core.exceptions import PermissionDenied
from django.db import transaction
from django.template.response import TemplateResponse
from django.urls import path, reverse
from django.utils.translation import gettext_lazy as _

from conferences.models import Conference
from custom_admin.admin import HTTPS_URL_FORMFIELD_OVERRIDES
from custom_admin.audit import create_change_admin_log_entry
from media_partners.models import (
    Community,
    CommunityContact,
    InvalidStatusTransition,
    MediaPartnership,
)
from media_partners.notion_import import import_notion_rows


class CommunityContactInline(admin.TabularInline):
    model = CommunityContact
    extra = 1


@admin.register(Community)
class CommunityAdmin(admin.ModelAdmin):
    formfield_overrides = HTTPS_URL_FORMFIELD_OVERRIDES
    list_display = ("name", "full_name", "kind", "language", "is_active")
    list_filter = ("kind", "language", "is_active")
    search_fields = ("name", "full_name", "contacts__email", "contacts__name")
    inlines = [CommunityContactInline]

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


def _make_transition_action(status):
    @admin.action(description=f"Mark as {status.label.lower()}", permissions=["change"])
    def action(modeladmin, request, queryset):
        moved = 0
        for partnership in queryset:
            try:
                partnership.transition_to(status, changed_by=request.user)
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
    conference = forms.ModelChoiceField(queryset=Conference.objects.order_by("-start"))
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
        ] + super().get_urls()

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

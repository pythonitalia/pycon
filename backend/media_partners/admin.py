from django.contrib import admin, messages
from django.urls import reverse
from django.utils.translation import gettext_lazy as _

from custom_admin.admin import HTTPS_URL_FORMFIELD_OVERRIDES
from custom_admin.audit import create_change_admin_log_entry
from media_partners.models import (
    Community,
    CommunityContact,
    InvalidStatusTransition,
    MediaPartnership,
)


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

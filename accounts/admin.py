from django.conf import settings
from django.contrib import admin, messages
from django.contrib.auth.admin import UserAdmin
from django.utils import timezone

from .models import LecturerProfile, User


@admin.register(User)
class CustomUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (
        ("TeachLink", {"fields": ("role", "phone_number")}),
    )
    add_fieldsets = UserAdmin.add_fieldsets + (
        ("TeachLink", {"fields": ("role", "phone_number")}),
    )
    list_display = ("username", "email", "role", "is_staff")


@admin.register(LecturerProfile)
class LecturerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "approval_status", "evaluation_score", "submitted_at")
    list_filter = ("approval_status",)
    search_fields = ("user__username", "user__email")
    readonly_fields = ("submitted_at", "reviewed_by", "reviewed_at")


    actions = ["approve_profiles", "reject_profiles"]
    
    @admin.action(description="Approve selected lecturer profiles")
    def approve_profiles(self, request, queryset):
        eligible = queryset.filter(
            evaluation_score__gte=settings.LECTURER_PASS_SCORE
        )
        approved = eligible.update(
            approval_status=LecturerProfile.ApprovalStatus.APPROVED,
            reviewed_by=request.user,
            reviewed_at=timezone.now(),
        )
        skipped = queryset.count() - approved
        if approved:
            self.message_user(
                request, f"{approved} profile(s) approved.", messages.SUCCESS
            )
        if skipped:
            self.message_user(
                request,
                f"{skipped} profile(s) skipped: score below {settings.LECTURER_PASS_SCORE}.",
                messages.WARNING,
            )

    @admin.action(description="Reject selected lecturer profiles")
    def reject_profiles(self, request, queryset):
        queryset.update(
            approval_status=LecturerProfile.ApprovalStatus.REJECTED,
            reviewed_by=request.user,
            reviewed_at=timezone.now(),
        )
        
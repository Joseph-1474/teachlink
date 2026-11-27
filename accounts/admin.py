from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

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
    readonly_fields = ("submitted_at",)
    
from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Organization, User


@admin.register(Organization)
class OrganizationAdmin(admin.ModelAdmin):
    list_display = ('name', 'org_type', 'sector', 'location', 'is_verified', 'created_at')
    list_filter = ('org_type', 'is_verified')
    search_fields = ('name', 'sector', 'location', 'focus_areas')
    prepopulated_fields = {'slug': ('name',)}


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ('username', 'email', 'display_name', 'role', 'organization', 'is_verified', 'is_staff')
    list_filter = ('role', 'is_verified', 'is_staff', 'organization')
    search_fields = ('username', 'email', 'first_name', 'last_name', 'title')
    fieldsets = BaseUserAdmin.fieldsets + (
        (
            'CivicBridge Profile',
            {
                'fields': ('role', 'organization', 'title', 'bio', 'expertise_tags', 'location', 'is_verified'),
            },
        ),
    )

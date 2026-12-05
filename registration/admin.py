from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from .models import (
    AreaCouncil,
    CentralBranch,
    EventSession,
    Institution,
    Registration,
)
from .services import generate_qr_code, send_confirmation_email


@admin.register(Institution)
class InstitutionAdmin(admin.ModelAdmin):
    list_display = ('name', 'short_name', 'order', 'is_other', 'is_active')
    list_editable = ('order', 'is_active')
    list_filter = ('is_active', 'is_other')
    search_fields = ('name', 'short_name')


@admin.register(AreaCouncil)
class AreaCouncilAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'order', 'is_other', 'is_active')
    list_editable = ('order', 'is_active')
    list_filter = ('is_active', 'is_other')
    search_fields = ('name',)


@admin.register(CentralBranch)
class CentralBranchAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'order', 'is_other', 'is_active')
    list_editable = ('order', 'is_active')
    list_filter = ('is_active', 'is_other')
    search_fields = ('name',)


@admin.register(EventSession)
class EventSessionAdmin(admin.ModelAdmin):
    list_display = ('name', 'starts_at_label', 'confirmed_count', 'is_open')
    list_editable = ('is_open',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = (
        'reference', 'full_name', 'category', 'branch_display',
        'status', 'email_sent', 'created_at',
    )
    list_filter = (
        'status', 'category', 'gender', 'office',
        'institution', 'area_council', 'central_branch', 'session',
    )
    search_fields = (
        'reference', 'full_name', 'email', 'phone',
        'institution__name', 'institution_other',
        'area_council__name', 'area_council_other',
        'central_branch__name', 'central_branch_other',
    )
    readonly_fields = (
        'reference', 'ticket_uid', 'created_at', 'checked_in_at', 'ticket_link',
    )
    date_hierarchy = 'created_at'
    actions = ('resend_confirmation', 'regenerate_qr', 'mark_checked_in')

    @admin.display(description='Branch / Institution')
    def branch_display(self, obj):
        return obj.branch_name

    @admin.display(description='Ticket')
    def ticket_link(self, obj):
        if not obj.pk:
            return '-'
        url = reverse('registration:ticket', args=[obj.ticket_uid])
        return format_html('<a href="{}" target="_blank">Open ticket</a>', url)

    @admin.action(description='Resend ticket email')
    def resend_confirmation(self, request, queryset):
        sent = sum(1 for r in queryset if send_confirmation_email(r))
        self.message_user(request, f'{sent} of {queryset.count()} email(s) sent.')

    @admin.action(description='Regenerate QR code')
    def regenerate_qr(self, request, queryset):
        for r in queryset:
            generate_qr_code(r)
        self.message_user(request, f'{queryset.count()} QR code(s) regenerated.')

    @admin.action(description='Mark as checked in')
    def mark_checked_in(self, request, queryset):
        for r in queryset:
            r.check_in()
        self.message_user(request, f'{queryset.count()} delegate(s) checked in.')

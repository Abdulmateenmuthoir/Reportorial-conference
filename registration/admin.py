from django.contrib import admin
from django.urls import reverse
from django.utils.html import format_html

from .models import AreaCouncil, EventSession, Institution, Registration
from .services import (
    generate_qr_code,
    send_confirmation_email,
    send_pending_email,
)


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


@admin.register(EventSession)
class EventSessionAdmin(admin.ModelAdmin):
    list_display = (
        'name', 'starts_at_label', 'capacity', 'confirmed_count',
        'seats_left', 'is_open',
    )
    list_editable = ('is_open',)
    prepopulated_fields = {'slug': ('name',)}


@admin.register(Registration)
class RegistrationAdmin(admin.ModelAdmin):
    list_display = (
        'reference', 'full_name', 'institution', 'area_council',
        'status', 'email_sent', 'confirmation_sent', 'created_at',
    )
    list_filter = ('status', 'gender', 'institution', 'area_council', 'session')
    search_fields = (
        'reference', 'full_name', 'email', 'phone',
        'institution__name', 'institution_other', 'payment_reference',
    )
    readonly_fields = (
        'reference', 'ticket_uid', 'created_at', 'checked_in_at',
        'verified_at', 'verified_by', 'ticket_link', 'receipt_preview',
    )
    date_hierarchy = 'created_at'
    actions = ('verify_payment', 'resend_pending', 'resend_confirmation',
               'regenerate_qr', 'mark_checked_in')

    @admin.display(description='Ticket')
    def ticket_link(self, obj):
        if not obj.pk:
            return '-'
        url = reverse('registration:ticket', args=[obj.ticket_uid])
        return format_html('<a href="{}" target="_blank">Open ticket</a>', url)

    @admin.display(description='Receipt')
    def receipt_preview(self, obj):
        if not obj.receipt:
            return 'No receipt uploaded'
        return format_html(
            '<a href="{}" target="_blank">'
            '<img src="{}" style="max-height:320px;border:1px solid #ddd"></a>',
            obj.receipt.url, obj.receipt.url,
        )

    @admin.action(description='Verify payment and send confirmed ticket')
    def verify_payment(self, request, queryset):
        sent = 0
        for r in queryset.exclude(status__in=['confirmed', 'checked_in']):
            r.verify(user=request.user)
            if not r.qr_code:
                generate_qr_code(r)
            if send_confirmation_email(r):
                sent += 1
        self.message_user(request, f'{sent} confirmation email(s) sent.')

    @admin.action(description='Resend "registration received" email')
    def resend_pending(self, request, queryset):
        sent = sum(1 for r in queryset if send_pending_email(r))
        self.message_user(request, f'{sent} of {queryset.count()} email(s) sent.')

    @admin.action(description='Resend confirmed ticket email')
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

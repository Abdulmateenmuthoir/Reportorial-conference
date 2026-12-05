"""Organiser dashboard: track delegates, manage content, run check-in."""

import csv

from django.contrib import messages as flash
from django.contrib.auth.decorators import user_passes_test
from django.contrib.auth.views import LoginView, LogoutView
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.forms import modelform_factory
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse_lazy
from django.utils import timezone

from core.models import ContactMessage, GalleryAlbum, GalleryImage, Subscriber
from registration.models import (
    AreaCouncil,
    CentralBranch,
    Institution,
    Registration,
)
from registration.services import generate_qr_code, send_confirmation_email

from .registry import CONTENT, get_content

PAGE_SIZE = 40
UPLOAD_BATCH_LIMIT = 40


def staff_required(view):
    """Gate a dashboard view behind the dashboard's own login page."""
    return user_passes_test(
        lambda u: u.is_active and u.is_staff,
        login_url='dashboard:login',
        redirect_field_name='next',
    )(view)


class DashboardLoginView(LoginView):
    template_name = 'dashboard/login.html'
    redirect_authenticated_user = False

    def dispatch(self, request, *args, **kwargs):
        if request.user.is_authenticated and request.user.is_staff:
            return redirect('dashboard:overview')
        return super().dispatch(request, *args, **kwargs)

    def form_valid(self, form):
        if not form.get_user().is_staff:
            form.add_error(
                None,
                'Those details are correct, but this account does not have '
                'dashboard access. Ask an administrator to grant staff status.',
            )
            return self.form_invalid(form)
        return super().form_valid(form)

    def get_success_url(self):
        return self.get_redirect_url() or str(reverse_lazy('dashboard:overview'))


class DashboardLogoutView(LogoutView):
    next_page = reverse_lazy('dashboard:login')


def _counts():
    """Numbers the team checks at a glance."""
    qs = Registration.objects.exclude(status='cancelled')
    return {
        'total': qs.count(),
        'confirmed': qs.filter(status__in=['confirmed', 'checked_in']).count(),
        'checked_in': qs.filter(status='checked_in').count(),
        'cancelled': Registration.objects.filter(status='cancelled').count(),
        'email_failed': qs.filter(email_sent=False).count(),
        'unhandled_messages': ContactMessage.objects.filter(is_handled=False).count(),
        'subscribers': Subscriber.objects.count(),
    }


@staff_required
def overview(request):
    counts = _counts()
    checked_in_pct = 0
    if counts['confirmed']:
        checked_in_pct = round(counts['checked_in'] / counts['confirmed'] * 100)

    today = timezone.localdate()
    active_regs = Registration.objects.exclude(status='cancelled')
    category_labels = dict(Registration.CATEGORY_CHOICES)
    by_category = [
        (category_labels.get(row['category'], row['category']), row['n'])
        for row in active_regs.values('category').annotate(n=Count('id')).order_by('-n')
    ]

    return render(request, 'dashboard/overview.html', {
        'active': 'overview',
        'counts': counts,
        'checked_in_pct': checked_in_pct,
        'registered_today': Registration.objects.filter(created_at__date=today).count(),
        'recent': Registration.objects.select_related(
            'session', 'institution', 'area_council', 'central_branch'
        )[:8],
        'by_category': by_category,
        'content_counts': [
            (slug, cfg['label'], cfg['model'].objects.count())
            for slug, cfg in CONTENT.items()
        ],
    })


# ── Registrations ──────────────────────────────────────────────────────────

def _filtered_registrations(request):
    qs = Registration.objects.select_related(
        'session', 'institution', 'area_council', 'central_branch'
    )

    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(
            Q(reference__icontains=q)
            | Q(full_name__icontains=q)
            | Q(email__icontains=q)
            | Q(phone__icontains=q)
            | Q(institution__name__icontains=q)
            | Q(institution_other__icontains=q)
            | Q(area_council__name__icontains=q)
            | Q(area_council_other__icontains=q)
            | Q(central_branch__name__icontains=q)
            | Q(central_branch_other__icontains=q)
        )

    category = request.GET.get('category', '')
    if category:
        qs = qs.filter(category=category)

    status = request.GET.get('status', '')
    if status:
        qs = qs.filter(status=status)

    institution = request.GET.get('institution', '')
    if institution:
        qs = qs.filter(institution_id=institution)

    council = request.GET.get('council', '')
    if council:
        qs = qs.filter(area_council_id=council)

    central_branch = request.GET.get('central_branch', '')
    if central_branch:
        qs = qs.filter(central_branch_id=central_branch)

    gender = request.GET.get('gender', '')
    if gender:
        qs = qs.filter(gender=gender)

    if request.GET.get('unsent') == '1':
        qs = qs.filter(email_sent=False)

    return qs, q


@staff_required
def registrations(request):
    qs, q = _filtered_registrations(request)

    if request.GET.get('export') == 'csv':
        return _registrations_csv(qs)

    page = Paginator(qs, PAGE_SIZE).get_page(request.GET.get('page'))
    return render(request, 'dashboard/registrations.html', {
        'active': 'registrations',
        'page_obj': page,
        'total_found': qs.count(),
        'q': q,
        'counts': _counts(),
        'institutions': Institution.objects.filter(is_active=True),
        'councils': AreaCouncil.objects.filter(is_active=True),
        'central_branches': CentralBranch.objects.filter(is_active=True),
        'category_choices': Registration.CATEGORY_CHOICES,
        'status_choices': Registration.STATUS_CHOICES,
        'gender_choices': Registration.GENDER_CHOICES,
        'current': {
            'category': request.GET.get('category', ''),
            'status': request.GET.get('status', ''),
            'institution': request.GET.get('institution', ''),
            'council': request.GET.get('council', ''),
            'central_branch': request.GET.get('central_branch', ''),
            'gender': request.GET.get('gender', ''),
            'unsent': request.GET.get('unsent', ''),
        },
    })


def _registrations_csv(qs):
    response = HttpResponse(content_type='text/csv')
    stamp = timezone.localtime().strftime('%Y%m%d-%H%M')
    response['Content-Disposition'] = (
        f'attachment; filename="uarc-registrations-{stamp}.csv"'
    )
    writer = csv.writer(response)
    writer.writerow([
        'Reference', 'Name', 'Email', 'Phone', 'Gender', 'Office / Role',
        'Category', 'Branch / Institution', 'Department', 'Level',
        'Medical notes', 'Status', 'Ticket email', 'Registered at',
        'Checked in at',
    ])
    for r in qs.iterator():
        writer.writerow([
            r.reference, r.full_name, r.email, r.phone, r.get_gender_display(),
            r.get_office_display() if r.office else '',
            r.get_category_display(), r.branch_name, r.department, r.level,
            r.medical_notes, r.get_status_display(),
            'Yes' if r.email_sent else 'No',
            timezone.localtime(r.created_at).strftime('%Y-%m-%d %H:%M'),
            timezone.localtime(r.checked_in_at).strftime('%Y-%m-%d %H:%M')
            if r.checked_in_at else '',
        ])
    return response


@staff_required
def registration_detail(request, pk):
    reg = get_object_or_404(
        Registration.objects.select_related(
            'session', 'institution', 'area_council', 'central_branch'
        ),
        pk=pk,
    )

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'check_in':
            if reg.status == 'checked_in':
                flash.info(request, f'{reg.full_name} was already checked in.')
            elif reg.status != 'confirmed':
                flash.error(
                    request,
                    f'{reg.full_name} is {reg.get_status_display().lower()}. '
                    f'Reinstate the registration before checking in.',
                )
            else:
                reg.check_in()
                flash.success(request, f'{reg.full_name} checked in.')

        elif action == 'undo_check_in':
            reg.status = 'confirmed'
            reg.checked_in_at = None
            reg.save(update_fields=['status', 'checked_in_at'])
            flash.success(request, f'Check-in reversed for {reg.full_name}.')

        elif action == 'resend':
            if not reg.qr_code:
                try:
                    generate_qr_code(reg)
                except Exception:
                    pass
            if send_confirmation_email(reg):
                flash.success(request, f'Ticket email resent to {reg.email}.')
            else:
                flash.error(
                    request,
                    f'Could not send to {reg.email}. Check the mail settings in .env.',
                )

        elif action == 'cancel':
            reg.status = 'cancelled'
            reg.save(update_fields=['status'])
            flash.success(request, f'{reg.full_name} cancelled.')

        elif action == 'reinstate':
            reg.status = 'confirmed'
            reg.save(update_fields=['status'])
            flash.success(request, f'{reg.full_name} reinstated as confirmed.')

        return redirect('dashboard:registration_detail', pk=reg.pk)

    return render(request, 'dashboard/registration_detail.html', {
        'active': 'registrations',
        'reg': reg,
    })


@staff_required
def resend_failed(request):
    """Bulk retry for everyone whose email never went out."""
    if request.method != 'POST':
        return redirect('dashboard:registrations')

    pending = Registration.objects.exclude(status='cancelled').filter(email_sent=False)
    sent = failed = 0
    for reg in pending[:200]:
        if not reg.qr_code:
            try:
                generate_qr_code(reg)
            except Exception:
                failed += 1
                continue
        if send_confirmation_email(reg):
            sent += 1
        else:
            failed += 1

    if sent:
        flash.success(request, f'Resent {sent} email{"s" if sent != 1 else ""}.')
    if failed:
        flash.error(
            request,
            f'{failed} still failed. Check the mail settings in .env.',
        )
    if not sent and not failed:
        flash.info(request, 'Every registration already has its email.')
    return redirect('dashboard:registrations')


# ── Conference check-in ────────────────────────────────────────────────────

@staff_required
def check_in_station(request):
    """The screen the gate team keeps open on arrival day."""
    q = request.GET.get('q', '').strip()
    results = []
    if q:
        results = list(
            Registration.objects
            .select_related('session', 'institution', 'area_council', 'central_branch')
            .exclude(status='cancelled')
            .filter(
                Q(reference__icontains=q) | Q(full_name__icontains=q)
                | Q(email__icontains=q) | Q(phone__icontains=q)
            )[:25]
        )

    if request.method == 'POST':
        ticket_uid = request.POST.get('ticket_uid')
        if ticket_uid:
            reg = Registration.objects.filter(ticket_uid=ticket_uid).first()
            if reg is None:
                flash.error(request, 'That QR code does not match any ticket.')
                return redirect(request.path)
        else:
            reg = get_object_or_404(Registration, pk=request.POST.get('pk'))

        if reg.status == 'cancelled':
            flash.error(
                request,
                f'{reg.full_name} is cancelled. Do not admit without checking '
                f'with the organisers.',
            )
        elif reg.status == 'checked_in':
            flash.info(
                request,
                f'{reg.full_name} was already checked in at '
                f'{timezone.localtime(reg.checked_in_at).strftime("%H:%M")}.',
            )
        else:
            reg.check_in()
            flash.success(
                request,
                f'{reg.full_name} is in. Welcome. '
                f'({reg.branch_name} · {reg.get_gender_display()})',
            )
        return redirect(f'{request.path}?q={q}' if q else request.path)

    counts = _counts()
    remaining = max(counts['confirmed'] - counts['checked_in'], 0)
    return render(request, 'dashboard/check_in_station.html', {
        'active': 'checkin',
        'q': q,
        'results': results,
        'counts': counts,
        'remaining': remaining,
        'recent': Registration.objects.filter(status='checked_in')
                                      .select_related('institution', 'area_council', 'central_branch')
                                      .order_by('-checked_in_at')[:10],
    })


# ── Content ────────────────────────────────────────────────────────────────

@staff_required
def content_list(request, slug):
    cfg = get_content(slug)
    if not cfg:
        flash.error(request, 'Unknown content type.')
        return redirect('dashboard:overview')

    qs = cfg['model'].objects.all()
    q = request.GET.get('q', '').strip()
    if q and cfg['search']:
        lookup = Q()
        for field in cfg['search']:
            lookup |= Q(**{f'{field}__icontains': q})
        qs = qs.filter(lookup)

    page = Paginator(qs, PAGE_SIZE).get_page(request.GET.get('page'))
    return render(request, 'dashboard/content_list.html', {
        'active': slug,
        'cfg': cfg,
        'slug': slug,
        'page_obj': page,
        'q': q,
        'total': qs.count(),
    })


@staff_required
def content_form(request, slug, pk=None):
    cfg = get_content(slug)
    if not cfg:
        flash.error(request, 'Unknown content type.')
        return redirect('dashboard:overview')

    model = cfg['model']
    instance = get_object_or_404(model, pk=pk) if pk else None
    Form = modelform_factory(model, fields=cfg['fields'])

    if request.method == 'POST':
        form = Form(request.POST, request.FILES, instance=instance)
        if form.is_valid():
            obj = form.save()
            flash.success(
                request,
                f'{"Updated" if pk else "Added"} {cfg["singular"]}: {obj}.',
            )
            return redirect('dashboard:content_list', slug=slug)
        flash.error(request, 'Please correct the highlighted fields.')
    else:
        form = Form(instance=instance)

    return render(request, 'dashboard/content_form.html', {
        'active': slug,
        'cfg': cfg,
        'slug': slug,
        'form': form,
        'instance': instance,
    })


@staff_required
def content_delete(request, slug, pk):
    cfg = get_content(slug)
    if not cfg:
        flash.error(request, 'Unknown content type.')
        return redirect('dashboard:overview')

    obj = get_object_or_404(cfg['model'], pk=pk)
    if request.method == 'POST':
        label = str(obj)
        obj.delete()
        flash.success(request, f'Deleted {cfg["singular"]}: {label}.')
        return redirect('dashboard:content_list', slug=slug)

    return render(request, 'dashboard/confirm_delete.html', {
        'active': slug,
        'cfg': cfg,
        'slug': slug,
        'object': obj,
    })


# ── Gallery upload ─────────────────────────────────────────────────────────

@staff_required
def gallery_upload(request):
    """Add many photos in one go."""
    albums = GalleryAlbum.objects.all()

    if request.method == 'POST':
        files = request.FILES.getlist('images')
        if not files:
            flash.error(request, 'Choose at least one photo to upload.')
            return redirect('dashboard:gallery_upload')

        album = None
        album_pk = request.POST.get('album')
        if album_pk:
            album = get_object_or_404(GalleryAlbum, pk=album_pk)

        Form = modelform_factory(GalleryImage, fields=['image'])
        saved, rejected = 0, []
        for uploaded in files[:UPLOAD_BATCH_LIMIT]:
            form = Form(files={'image': uploaded})
            if form.is_valid():
                photo = form.save(commit=False)
                photo.album = album
                photo.is_published = request.POST.get('publish') == 'on'
                photo.save()
                saved += 1
            else:
                rejected.append(uploaded.name)

        if saved:
            where = f' to {album.name}' if album else ''
            flash.success(
                request,
                f'Uploaded {saved} photo{"s" if saved != 1 else ""}{where}.',
            )
        if rejected:
            flash.error(
                request,
                f'Skipped {len(rejected)} file{"s" if len(rejected) != 1 else ""} '
                f'that are not images: {", ".join(rejected[:5])}'
                + ('…' if len(rejected) > 5 else ''),
            )
        if len(files) > UPLOAD_BATCH_LIMIT:
            flash.warning(
                request,
                f'Only the first {UPLOAD_BATCH_LIMIT} files were taken. '
                f'Upload the rest in another batch.',
            )
        return redirect('dashboard:content_list', slug='gallery')

    return render(request, 'dashboard/gallery_upload.html', {
        'active': 'gallery',
        'albums': albums,
        'limit': UPLOAD_BATCH_LIMIT,
    })


# ── Inbox ──────────────────────────────────────────────────────────────────

@staff_required
def contact_messages(request):
    if request.method == 'POST':
        msg = get_object_or_404(ContactMessage, pk=request.POST.get('pk'))
        msg.is_handled = not msg.is_handled
        msg.save(update_fields=['is_handled'])
        return redirect('dashboard:messages')

    qs = ContactMessage.objects.all()
    if request.GET.get('unhandled') == '1':
        qs = qs.filter(is_handled=False)
    page = Paginator(qs, PAGE_SIZE).get_page(request.GET.get('page'))
    return render(request, 'dashboard/messages.html', {
        'active': 'messages',
        'page_obj': page,
        'unhandled_only': request.GET.get('unhandled') == '1',
        'total': qs.count(),
    })


@staff_required
def subscribers(request):
    qs = Subscriber.objects.all()

    if request.GET.get('export') == 'csv':
        response = HttpResponse(content_type='text/csv')
        stamp = timezone.localtime().strftime('%Y%m%d-%H%M')
        response['Content-Disposition'] = (
            f'attachment; filename="uarc-subscribers-{stamp}.csv"'
        )
        writer = csv.writer(response)
        writer.writerow(['Name', 'Email', 'Subscribed at'])
        for s in qs.iterator():
            writer.writerow([
                s.full_name, s.email,
                timezone.localtime(s.subscribed_at).strftime('%Y-%m-%d %H:%M'),
            ])
        return response

    page = Paginator(qs, PAGE_SIZE).get_page(request.GET.get('page'))
    return render(request, 'dashboard/subscribers.html', {
        'active': 'subscribers',
        'page_obj': page,
        'total': qs.count(),
    })

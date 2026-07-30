"""Organiser dashboard: verify payments, manage content, run camp check-in.

Separate from /admin/ on purpose. The admin is fine for occasional edits, but
the team needs a payment-verification queue that shows the receipt next to the
delegate, a check-in screen that works on a phone, and counts that are true at
a glance.
"""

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
from registration.models import AreaCouncil, EventSession, Institution, Registration
from registration.services import (
    generate_qr_code,
    send_confirmation_email,
    send_pending_email,
    send_rejection_email,
)

from .registry import CONTENT, get_content

PAGE_SIZE = 40

# One upload per request has to finish inside the host's request timeout, and
# every file is decoded by Pillow to check it really is an image. Forty phone
# photos is comfortable; a whole memory card is not.
UPLOAD_BATCH_LIMIT = 40


def staff_required(view):
    """Gate a dashboard view behind the dashboard's own login page.

    Django's `staff_member_required` sends people to the admin login, which is
    the wrong door for the organising team.
    """
    return user_passes_test(
        lambda u: u.is_active and u.is_staff,
        login_url='dashboard:login',
        redirect_field_name='next',
    )(view)


class DashboardLoginView(LoginView):
    template_name = 'dashboard/login.html'
    redirect_authenticated_user = False   # see dispatch; avoids a redirect loop

    def dispatch(self, request, *args, **kwargs):
        # Sending an authenticated non-staff user to the dashboard would bounce
        # them straight back here, forever. Only staff get redirected away.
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
    """Numbers the team asks for constantly, in one query each."""
    qs = Registration.objects.exclude(status__in=['cancelled', 'rejected'])
    return {
        'total': qs.count(),
        'pending': Registration.objects.filter(status='pending').count(),
        'confirmed': qs.filter(status__in=['confirmed', 'checked_in']).count(),
        'checked_in': qs.filter(status='checked_in').count(),
        'rejected': Registration.objects.filter(status='rejected').count(),
        'email_failed': qs.filter(email_sent=False).count(),
        'unhandled_messages': ContactMessage.objects.filter(is_handled=False).count(),
        'subscribers': Subscriber.objects.count(),
    }


@staff_required
def overview(request):
    counts = _counts()
    sessions = EventSession.objects.all()

    checked_in_pct = 0
    if counts['confirmed']:
        checked_in_pct = round(counts['checked_in'] / counts['confirmed'] * 100)

    today = timezone.localdate()
    return render(request, 'dashboard/overview.html', {
        'active': 'overview',
        'counts': counts,
        'sessions': sessions,
        'checked_in_pct': checked_in_pct,
        'registered_today': Registration.objects.filter(created_at__date=today).count(),
        'recent': Registration.objects.select_related(
            'session', 'institution', 'area_council')[:8],
        'by_institution': (
            Registration.objects.exclude(status__in=['cancelled', 'rejected'])
            .values('institution__name')
            .annotate(n=Count('id')).order_by('-n')[:8]
        ),
        'content_counts': [
            (slug, cfg['label'], cfg['model'].objects.count())
            for slug, cfg in CONTENT.items()
        ],
    })


# ── Registrations & payment verification ───────────────────────────────────

def _filtered_registrations(request):
    qs = Registration.objects.select_related('session', 'institution', 'area_council')

    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(
            Q(reference__icontains=q) | Q(full_name__icontains=q)
            | Q(email__icontains=q) | Q(phone__icontains=q)
            | Q(institution__name__icontains=q) | Q(institution_other__icontains=q)
            | Q(payment_reference__icontains=q)
        )

    session = request.GET.get('session', '')
    if session:
        qs = qs.filter(session__slug=session)

    status = request.GET.get('status', '')
    if status:
        qs = qs.filter(status=status)

    institution = request.GET.get('institution', '')
    if institution:
        qs = qs.filter(institution_id=institution)

    council = request.GET.get('council', '')
    if council:
        qs = qs.filter(area_council_id=council)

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
        'sessions': EventSession.objects.all(),
        'institutions': Institution.objects.filter(is_active=True),
        'councils': AreaCouncil.objects.filter(is_active=True),
        'status_choices': Registration.STATUS_CHOICES,
        'gender_choices': Registration.GENDER_CHOICES,
        'current': {
            'session': request.GET.get('session', ''),
            'status': request.GET.get('status', ''),
            'institution': request.GET.get('institution', ''),
            'council': request.GET.get('council', ''),
            'gender': request.GET.get('gender', ''),
            'unsent': request.GET.get('unsent', ''),
        },
    })


def _registrations_csv(qs):
    response = HttpResponse(content_type='text/csv')
    stamp = timezone.localtime().strftime('%Y%m%d-%H%M')
    response['Content-Disposition'] = (
        f'attachment; filename="cohic-registrations-{stamp}.csv"'
    )
    writer = csv.writer(response)
    writer.writerow([
        'Reference', 'Name', 'Email', 'Phone', 'Gender', 'Institution',
        'Area Council', 'Department', 'Level', 'Session', 'Medical notes',
        'Amount', 'Payment reference', 'Status', 'Verified at', 'Verified by',
        'Received email', 'Confirmed email', 'Registered at', 'Checked in at',
    ])
    for r in qs.iterator():
        writer.writerow([
            r.reference, r.full_name, r.email, r.phone, r.get_gender_display(),
            r.institution_name, r.area_council_name, r.department, r.level,
            r.session.name, r.medical_notes, r.amount_paid, r.payment_reference,
            r.get_status_display(),
            timezone.localtime(r.verified_at).strftime('%Y-%m-%d %H:%M')
            if r.verified_at else '',
            r.verified_by.get_username() if r.verified_by else '',
            'Yes' if r.email_sent else 'No',
            'Yes' if r.confirmation_sent else 'No',
            timezone.localtime(r.created_at).strftime('%Y-%m-%d %H:%M'),
            timezone.localtime(r.checked_in_at).strftime('%Y-%m-%d %H:%M')
            if r.checked_in_at else '',
        ])
    return response


@staff_required
def verification_queue(request):
    """Everyone waiting on a payment check, oldest first.

    This is the screen the finance team lives in before the camp: receipt on
    the left, Confirm and Reject on the right, no navigation in between.
    """
    qs = (
        Registration.objects.filter(status='pending')
        .select_related('institution', 'area_council', 'session')
        .order_by('created_at')
    )

    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(
            Q(reference__icontains=q) | Q(full_name__icontains=q)
            | Q(email__icontains=q) | Q(payment_reference__icontains=q)
        )

    page = Paginator(qs, 20).get_page(request.GET.get('page'))
    return render(request, 'dashboard/verify.html', {
        'active': 'verify',
        'page_obj': page,
        'q': q,
        'total': qs.count(),
        'counts': _counts(),
    })


def _confirm(request, reg):
    """Verify a payment and send the confirmed ticket. Returns True if emailed."""
    reg.verify(user=request.user)
    if not reg.qr_code:
        try:
            generate_qr_code(reg)
        except Exception:
            pass
    return send_confirmation_email(reg)


@staff_required
def registration_detail(request, pk):
    reg = get_object_or_404(
        Registration.objects.select_related('session', 'institution', 'area_council'),
        pk=pk,
    )

    if request.method == 'POST':
        action = request.POST.get('action')

        if action == 'confirm':
            if reg.is_verified:
                flash.info(request, f'{reg.full_name} is already confirmed.')
            elif _confirm(request, reg):
                flash.success(
                    request,
                    f'{reg.full_name} confirmed. The ticket has been emailed to '
                    f'{reg.email}.',
                )
            else:
                flash.warning(
                    request,
                    f'{reg.full_name} is confirmed, but the email could not be '
                    f'sent. Check the mail settings in .env, then resend.',
                )

        elif action == 'reject':
            note = request.POST.get('review_note', '').strip()
            reg.reject(note=note, user=request.user)
            if send_rejection_email(reg):
                flash.success(request, f'{reg.full_name} rejected and notified.')
            else:
                flash.warning(
                    request,
                    f'{reg.full_name} rejected, but the email could not be sent.',
                )

        elif action == 'reopen':
            reg.status = 'pending'
            reg.verified_at = None
            reg.review_note = ''
            reg.save(update_fields=['status', 'verified_at', 'review_note'])
            flash.success(request, f'{reg.full_name} is back in the pending queue.')

        elif action == 'check_in':
            if reg.status == 'checked_in':
                flash.info(request, f'{reg.full_name} was already checked in.')
            elif reg.status != 'confirmed':
                flash.error(
                    request,
                    f'{reg.full_name} is not confirmed yet. Verify the payment '
                    f'before admitting them.',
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
            sent = (send_confirmation_email(reg) if reg.is_verified
                    else send_pending_email(reg))
            if sent:
                flash.success(request, f'Email resent to {reg.email}.')
            else:
                flash.error(
                    request,
                    f'Could not send to {reg.email}. Check the mail settings in .env.',
                )

        elif action == 'cancel':
            reg.status = 'cancelled'
            reg.save(update_fields=['status'])
            flash.success(
                request,
                f'{reg.full_name} cancelled. The place is back in the pool.',
            )

        return redirect('dashboard:registration_detail', pk=reg.pk)

    return render(request, 'dashboard/registration_detail.html', {
        'active': 'registrations',
        'reg': reg,
    })


@staff_required
def bulk_confirm(request):
    """Confirm several pending delegates at once from the queue."""
    if request.method != 'POST':
        return redirect('dashboard:verify')

    pks = request.POST.getlist('pk')
    # Bounded, so one click cannot hang the request on a slow SMTP server.
    pending = Registration.objects.filter(pk__in=pks, status='pending')[:50]

    confirmed = failed = 0
    for reg in pending:
        if _confirm(request, reg):
            confirmed += 1
        else:
            failed += 1

    if confirmed:
        flash.success(
            request,
            f'Confirmed {confirmed} delegate{"s" if confirmed != 1 else ""} '
            f'and emailed their tickets.',
        )
    if failed:
        flash.warning(
            request,
            f'{failed} confirmed but not emailed. Check the mail settings, '
            f'then resend from the registrations list.',
        )
    if not confirmed and not failed:
        flash.info(request, 'Nothing was selected.')
    return redirect('dashboard:verify')


@staff_required
def resend_failed(request):
    """Bulk retry for everyone whose email never went out."""
    if request.method != 'POST':
        return redirect('dashboard:registrations')

    pending = (
        Registration.objects
        .exclude(status__in=['cancelled', 'rejected'])
        .filter(email_sent=False)
    )
    sent = failed = 0
    for reg in pending[:200]:      # bounded, so one click cannot hang on SMTP
        if not reg.qr_code:
            try:
                generate_qr_code(reg)
            except Exception:
                failed += 1
                continue
        ok = (send_confirmation_email(reg) if reg.is_verified
              else send_pending_email(reg))
        if ok:
            sent += 1
        else:
            failed += 1

    if sent:
        flash.success(request, f'Resent {sent} email{"s" if sent != 1 else ""}.')
    if failed:
        flash.error(
            request,
            f'{failed} still failed. Check EMAIL_HOST and the app password in .env.',
        )
    if not sent and not failed:
        flash.info(request, 'Every registration already has its email.')
    return redirect('dashboard:registrations')


# ── Camp check-in ──────────────────────────────────────────────────────────

@staff_required
def check_in_station(request):
    """The screen the gate team keeps open on arrival day.

    Scanning a ticket QR with any phone camera opens the ticket check-in URL
    directly, so this page covers the other case: a delegate who has lost the
    email and needs finding by name, reference or phone.
    """
    q = request.GET.get('q', '').strip()
    results = []
    if q:
        results = list(
            Registration.objects
            .select_related('session', 'institution', 'area_council')
            .exclude(status__in=['cancelled', 'rejected'])
            .filter(
                Q(reference__icontains=q) | Q(full_name__icontains=q)
                | Q(email__icontains=q) | Q(phone__icontains=q)
            )[:25]
        )

    if request.method == 'POST':
        # Either a row button (pk) or the in-page QR scanner (ticket_uid).
        ticket_uid = request.POST.get('ticket_uid')
        if ticket_uid:
            reg = Registration.objects.filter(ticket_uid=ticket_uid).first()
            if reg is None:
                flash.error(request, 'That QR code does not match any ticket.')
                return redirect(request.path)
        else:
            reg = get_object_or_404(Registration, pk=request.POST.get('pk'))

        if reg.status in ('cancelled', 'rejected'):
            flash.error(
                request,
                f'{reg.full_name} is {reg.get_status_display().lower()}. Do not '
                f'admit without checking with the organisers.',
            )
        elif reg.status == 'pending':
            flash.warning(
                request,
                f'{reg.full_name} has not been verified yet. Send them to the '
                f'registration desk to confirm payment first.',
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
                f'({reg.institution_name} · {reg.get_gender_display()})',
            )
        return redirect(f'{request.path}?q={q}' if q else request.path)

    return render(request, 'dashboard/check_in_station.html', {
        'active': 'checkin',
        'q': q,
        'results': results,
        'counts': _counts(),
        'sessions': EventSession.objects.annotate(
            present=Count('registrations', filter=Q(registrations__status='checked_in'))
        ),
        'recent': Registration.objects.filter(status='checked_in')
                                      .select_related('institution')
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
    """Add many photos in one go.

    The generic content form takes one file at a time, which is the wrong shape
    for a gallery: the team comes back from an edition with a folder of photos.
    Captions are optional and can be filled in later from the gallery list.
    """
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

        # A ModelForm per file so Pillow rejects anything that is not an image,
        # rather than the gallery filling up with broken thumbnails.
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
            f'attachment; filename="cohic-subscribers-{stamp}.csv"'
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

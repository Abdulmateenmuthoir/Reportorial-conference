from django.contrib import messages
from django.contrib.auth.decorators import user_passes_test
from django.shortcuts import get_object_or_404, redirect, render

from .forms import RegistrationForm
from .models import EventSession, Registration
from .services import generate_qr_code, send_pending_email

staff_required = user_passes_test(
    lambda u: u.is_active and u.is_staff,
    login_url='dashboard:login',
    redirect_field_name='next',
)


def register(request):
    form = RegistrationForm(request.POST or None, request.FILES or None)

    if request.method == 'POST' and form.is_valid():
        registration = form.save()
        try:
            generate_qr_code(registration)
        except Exception:
            messages.warning(
                request,
                'Your registration was received, but we could not generate the '
                'QR code. Please contact us with your reference number.',
            )

        if send_pending_email(registration):
            messages.success(
                request,
                f'Registration received. We have emailed {registration.email} '
                f'with your provisional ticket.',
            )
        else:
            messages.warning(
                request,
                'Registration received, but the email could not be sent. '
                'Save this page. It is your ticket.',
            )
        return redirect('registration:ticket', ticket_uid=registration.ticket_uid)

    if request.method == 'POST':
        messages.error(request, 'Please correct the highlighted fields and try again.')

    return render(request, 'registration/register.html', {
        'form': form,
        'sessions': EventSession.objects.filter(is_open=True),
    })


def ticket(request, ticket_uid):
    registration = get_object_or_404(
        Registration.objects.select_related('institution', 'area_council', 'session'),
        ticket_uid=ticket_uid,
    )
    return render(request, 'registration/ticket.html', {'registration': registration})


def dashboard(request):
    """Superseded by the organiser dashboard at /dashboard/.

    Kept as a redirect so any link already handed to the team still lands
    somewhere useful.
    """
    return redirect('dashboard:overview')


@staff_required
def check_in(request, ticket_uid):
    """Scanning a ticket QR lands here and admits the delegate.

    A pending ticket is deliberately not admitted. The whole point of the
    verification step is that an unverified receipt does not get someone into
    the camp; the gate team is told to send them to the registration desk.
    """
    registration = get_object_or_404(
        Registration.objects.select_related('institution', 'area_council', 'session'),
        ticket_uid=ticket_uid,
    )

    already = registration.status == 'checked_in'
    admitted = already
    if registration.status == 'confirmed':
        registration.check_in()
        admitted = True

    return render(request, 'registration/check_in.html', {
        'registration': registration,
        'already': already,
        'admitted': admitted,
    })

"""QR ticket generation and the two emails a delegate receives.

Registration is a two-stage process because the Unit verifies payment by hand:

  1. `send_pending_email`: we have your registration, here is your ticket,
     it says Pending until the receipt is checked.
  2. `send_confirmation_email`: payment verified, this ticket is now valid.
"""

import io
import logging

import qrcode
from django.conf import settings
from django.core.files.base import ContentFile
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.templatetags.static import static
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.colormasks import SolidFillColorMask
from qrcode.image.styles.moduledrawers.pil import RoundedModuleDrawer

logger = logging.getLogger(__name__)

# MSSN green, matching the site palette (accent-12).
QR_FILL = (0, 110, 59)
QR_BACK = (255, 255, 255)


def build_qr_payload(registration):
    """What a scanner reads at the gate."""
    return f'{settings.SITE_URL}/register/ticket/{registration.ticket_uid}/'


def generate_qr_code(registration, save=True):
    """Render the ticket QR and attach it to the registration."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_H,
        box_size=10,
        border=2,
    )
    qr.add_data(build_qr_payload(registration))
    qr.make(fit=True)

    img = qr.make_image(
        image_factory=StyledPilImage,
        module_drawer=RoundedModuleDrawer(),
        color_mask=SolidFillColorMask(back_color=QR_BACK, front_color=QR_FILL),
    )

    buffer = io.BytesIO()
    img.save(buffer, format='PNG')
    filename = f'{registration.reference}.png'
    registration.qr_code.save(filename, ContentFile(buffer.getvalue()), save=False)
    if save:
        registration.save(update_fields=['qr_code'])
    return registration.qr_code


def _context(registration):
    return {
        'registration': registration,
        'COHIC': settings.COHIC,
        'PAYMENT': settings.PAYMENT,
        'CAMP_DAYS': settings.CAMP_DAYS,
        'ticket_url': f'{settings.SITE_URL}{registration.get_absolute_url()}',
        # Email clients need an absolute URL; many block remote images until
        # the reader allows them, so the logo always carries alt text.
        'logo_url': f'{settings.SITE_URL}{static("img/Logo.png")}',
    }


def _send(registration, subject, txt_template, html_template, attach_qr):
    context = _context(registration)
    message = EmailMultiAlternatives(
        subject=subject,
        body=render_to_string(txt_template, context),
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=[registration.email],
        reply_to=[settings.COHIC['email']],
    )
    message.attach_alternative(render_to_string(html_template, context), 'text/html')

    if attach_qr and registration.qr_code:
        registration.qr_code.open('rb')
        try:
            message.attach(
                f'ticket-{registration.reference}.png',
                registration.qr_code.read(),
                'image/png',
            )
        finally:
            registration.qr_code.close()

    try:
        message.send(fail_silently=False)
    except Exception:
        # Registration itself must not fail because a mail server did, but a
        # bare `return False` loses the reason entirely and leaves the only
        # evidence a "could not be sent" banner the delegate cannot act on.
        logger.exception(
            'Ticket mail failed for %s (%s) via %s',
            registration.reference, registration.email, settings.EMAIL_BACKEND,
        )
        return False
    return True


def send_pending_email(registration):
    """Registration received; the ticket is issued but reads Pending."""
    subject = (
        f'Registration received: {settings.COHIC["short_name"]} '
        f'[{registration.reference}]'
    )
    ok = _send(
        registration,
        subject,
        'registration/email/pending.txt',
        'registration/email/pending.html',
        attach_qr=True,
    )
    if ok:
        registration.email_sent = True
        registration.save(update_fields=['email_sent'])
    return ok


def send_confirmation_email(registration):
    """Payment verified; this ticket admits the delegate."""
    subject = (
        f'Your place is confirmed: {settings.COHIC["short_name"]} '
        f'[{registration.reference}]'
    )
    ok = _send(
        registration,
        subject,
        'registration/email/confirmation.txt',
        'registration/email/confirmation.html',
        attach_qr=True,
    )
    if ok:
        registration.confirmation_sent = True
        registration.save(update_fields=['confirmation_sent'])
    return ok


def send_rejection_email(registration):
    """Payment could not be verified; tell the delegate what to do next."""
    subject = (
        f'Action needed on your {settings.COHIC["short_name"]} registration '
        f'[{registration.reference}]'
    )
    return _send(
        registration,
        subject,
        'registration/email/rejected.txt',
        'registration/email/rejected.html',
        attach_qr=False,
    )

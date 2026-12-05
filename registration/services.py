"""QR ticket generation and ticket confirmation email.

Registration is free: there is no payment step, so delegates receive their
confirmed QR ticket immediately upon registering.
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
        'EVENT': settings.EVENT,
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
        reply_to=[settings.EVENT['email']],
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
        logger.exception(
            'Ticket mail failed for %s (%s) via %s',
            registration.reference, registration.email, settings.EMAIL_BACKEND,
        )
        return False
    return True


def send_confirmation_email(registration):
    """Send the confirmed registration ticket with the QR code attached."""
    subject = (
        f'Your registration ticket: {settings.EVENT["short_name"]} '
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
        registration.email_sent = True
        registration.save(update_fields=['email_sent'])
    return ok

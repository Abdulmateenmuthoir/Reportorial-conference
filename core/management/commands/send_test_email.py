"""Prove that outgoing mail actually works, before an attendee depends on it.

    python manage.py send_test_email you@example.com

Reports the active backend and settings first, so a silent console backend is
obvious rather than looking like a successful send.
"""

from django.conf import settings
from django.core.mail import EmailMultiAlternatives, get_connection
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Send a test email using the current settings and report the result.'

    def add_arguments(self, parser):
        parser.add_argument('to', help='Address to send the test message to.')

    def handle(self, *args, **options):
        to = options['to']
        backend = settings.EMAIL_BACKEND
        is_console = backend.endswith('console.EmailBackend')

        self.stdout.write('Current mail configuration')
        self.stdout.write(f'  backend    {backend}')
        self.stdout.write(f'  host       {getattr(settings, "EMAIL_HOST", "") or "(not set)"}')
        self.stdout.write(f'  port       {getattr(settings, "EMAIL_PORT", "") or "(not set)"}')
        self.stdout.write(f'  TLS        {getattr(settings, "EMAIL_USE_TLS", False)}')
        self.stdout.write(f'  user       {getattr(settings, "EMAIL_HOST_USER", "") or "(not set)"}')
        pw = getattr(settings, 'EMAIL_HOST_PASSWORD', '')
        self.stdout.write(f'  password   {"set (" + str(len(pw)) + " chars)" if pw else "(not set)"}')
        self.stdout.write(f'  from       {settings.DEFAULT_FROM_EMAIL}')
        self.stdout.write('')

        if is_console:
            self.stdout.write(self.style.WARNING(
                'EMAIL_HOST is not set, so Django is using the console backend.\n'
                'The message below is printed here and goes nowhere. This is why\n'
                'no ticket has ever arrived. Fill in the SMTP block in .env.'
            ))
            self.stdout.write('')

        try:
            connection = get_connection(fail_silently=False)
            message = EmailMultiAlternatives(
                subject=f'Test from the {settings.COHIC["short_name"]} site',
                body=(
                    'If you are reading this in a real inbox, outgoing mail works '
                    'and ticket confirmations will be delivered.\n\n'
                    f'Sent from {settings.SITE_URL}\n'
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[to],
                connection=connection,
            )
            sent = message.send()
        except Exception as exc:
            raise CommandError(
                f'Send failed: {type(exc).__name__}: {exc}\n\n'
                'Common causes:\n'
                '  - Gmail needs a 16-character App Password, not the account password\n'
                '  - wrong EMAIL_PORT (587 for TLS, 465 for SSL)\n'
                '  - the host blocks outbound SMTP; use the provider on port 587\n'
                '  - EMAIL_HOST_USER must be the full address, not just the mailbox name'
            )

        if is_console:
            self.stdout.write(self.style.WARNING(
                '\nPrinted to the console only. Nothing was delivered.'
            ))
        elif sent:
            self.stdout.write(self.style.SUCCESS(
                f'Accepted for delivery to {to}.\n'
                'Check the inbox, then the spam folder. If it landed in spam, add\n'
                'SPF and DKIM records for the sending domain before the event.'
            ))
        else:
            raise CommandError('The server accepted the connection but sent nothing.')

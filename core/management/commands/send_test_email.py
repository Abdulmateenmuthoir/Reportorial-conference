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
        if 'anymail' in backend:
            key = getattr(settings, 'ANYMAIL', {}).get('BREVO_API_KEY', '')
            self.stdout.write('  route      Brevo HTTPS API (no SMTP port needed)')
            self.stdout.write(
                f'  api key    {"set (" + str(len(key)) + " chars)" if key else "(not set)"}')
        else:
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
                'Neither BREVO_API_KEY nor EMAIL_HOST is set, so Django is using\n'
                'the console backend. The message below is printed here and goes\n'
                'nowhere. This is why no ticket has ever arrived. Set BREVO_API_KEY\n'
                'in .env; on free PythonAnywhere the SMTP block cannot work.'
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
                '  - Brevo\'s "unrecognised IP address" 401 is not a bad key. It is\n'
                '    the Authorised IPs feature, on by default for new accounts.\n'
                '    Turn it off at app.brevo.com/security/authorised_ips: hosts\n'
                '    send from rotating proxy IPs, so an allow-list will not hold\n'
                '  - the DEFAULT_FROM_EMAIL address is not a verified Brevo sender\n'
                '  - the Brevo API key was revoked, or is an SMTP key rather than\n'
                '    an API key (they are listed separately under SMTP & API)\n'
                '  - on free PythonAnywhere, a host that is not on the proxy\n'
                '    whitelist, which shows up as a timeout or a 403 from the proxy\n'
                '  - on SMTP: Gmail needs a 16-character App Password, and\n'
                '    EMAIL_HOST_USER must be the full address'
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

"""Prove that outgoing mail actually works, before an attendee depends on it.

    python manage.py send_test_email you@example.com

Reports the active backend and settings first, so a silent console backend is
obvious rather than looking like a successful send.

On the Brevo route it also checks DEFAULT_FROM_EMAIL against the account's
verified senders before sending. Brevo accepts a send from an unverified
address with a normal success response and only then rejects it, out of band,
where nothing in Django ever sees it. That failure is invisible from this side,
so it is worth one API call to rule out.
"""

from email.utils import parseaddr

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

        if 'anymail' in backend:
            self._check_brevo_sender()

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
                subject=f'Test from the {settings.EVENT["short_name"]} site',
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
            if 'anymail' in backend:
                self.stdout.write(
                    '\nAccepted is not delivered. Confirm it actually left Brevo at\n'
                    'app.brevo.com > Transactional > Logs, or via the events API.'
                )
        else:
            raise CommandError('The server accepted the connection but sent nothing.')

    def _check_brevo_sender(self):
        """Warn when DEFAULT_FROM_EMAIL is not a sender Brevo has verified.

        Brevo returns an ordinary success for a send from an unverified address
        and rejects it afterwards, so Django records it as sent and the mail
        never exists. Checking first turns a silent non-delivery into a message
        naming the address to verify.
        """
        key = getattr(settings, 'ANYMAIL', {}).get('BREVO_API_KEY', '')
        if not key:
            return

        sender = parseaddr(settings.DEFAULT_FROM_EMAIL)[1].lower()
        try:
            import requests
            response = requests.get(
                'https://api.brevo.com/v3/senders',
                headers={'api-key': key, 'accept': 'application/json'},
                timeout=15,
            )
            response.raise_for_status()
            verified = {s.get('email', '').lower()
                        for s in response.json().get('senders', [])}
        except Exception as exc:
            # Never block the send on this; it is a diagnostic, not a gate.
            self.stdout.write(self.style.WARNING(
                f'  (could not read Brevo senders: {type(exc).__name__}: {exc})'
            ))
            return

        if sender in verified:
            self.stdout.write(f'  sender     {sender} is verified with Brevo')
        else:
            self.stdout.write(self.style.ERROR(
                f'  sender     {sender} is NOT a verified Brevo sender.\n'
                f'             Brevo will accept this send and then drop it.\n'
                f'             Verified: {", ".join(sorted(verified)) or "(none)"}\n'
                f'             Add it under Senders, Domains & Dedicated IPs, or\n'
                f'             set DEFAULT_FROM_EMAIL to one of the above.'
            ))
        self.stdout.write('')

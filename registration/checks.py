"""Deployment checks for the things that fail quietly.

The console email backend is the dangerous one. It does not raise, so
`message.send()` reports success, `email_sent` is set to True, the delegate is
told their ticket has been emailed, and the dashboard's failed-email count
stays at zero. Every signal says the mail went out and none of it left the
server. Better to refuse to pass `manage.py check` than to find out at the gate.
"""

import sys

from django.conf import settings
from django.core.checks import Error, Warning, register

CONSOLE = 'django.core.mail.backends.console.EmailBackend'


@register('mail')
def check_email_delivers(app_configs, **kwargs):
    """With DEBUG off, a non-delivering mail backend is a deployment error."""
    problems = []
    backend = getattr(settings, 'EMAIL_BACKEND', '')

    # Local work runs with DEBUG on and the console backend on purpose, and the
    # test suite has its own locmem backend.
    if settings.DEBUG or 'test' in sys.argv:
        return problems

    if backend == CONSOLE:
        problems.append(Error(
            'Email backend is the console backend, so no ticket will ever be '
            'delivered.',
            hint=(
                'EMAIL_HOST is unset in .env, so settings.py fell back to the '
                'console backend. Fill in the email block in .env, then run '
                '`manage.py send_test_email you@example.com` to prove it. Note '
                'that free PythonAnywhere accounts block outbound SMTP.'
            ),
            id='mail.E001',
        ))
    elif backend.endswith('smtp.EmailBackend') and not settings.EMAIL_HOST_PASSWORD:
        problems.append(Warning(
            'SMTP backend is configured without a password.',
            hint=(
                'Set EMAIL_HOST_PASSWORD in .env. Gmail requires a '
                '16-character App Password, not the account password.'
            ),
            id='mail.W001',
        ))

    return problems

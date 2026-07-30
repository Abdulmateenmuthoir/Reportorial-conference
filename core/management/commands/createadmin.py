"""Create or update the first admin account without an interactive prompt.

`createsuperuser` asks for input at a terminal, which is impossible on a host
where shell access is disabled and commands run through the cPanel UI. This
reads the credentials from .env instead:

    ADMIN_USERNAME=abdulmateen
    ADMIN_EMAIL=you@example.com
    ADMIN_PASSWORD=a-long-password-you-choose

Then run it as `manage.py createadmin` from *Execute python script*.

Running it again updates the password of the existing account, so it doubles as
a password reset. Delete the three lines from .env once you are in: there is no
reason for a live password to sit in a file on the server.
"""

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = 'Create or update a superuser from ADMIN_* values in .env.'

    def add_arguments(self, parser):
        parser.add_argument('--username', default=os.getenv('ADMIN_USERNAME', ''))
        parser.add_argument('--email', default=os.getenv('ADMIN_EMAIL', ''))
        parser.add_argument('--password', default=os.getenv('ADMIN_PASSWORD', ''))

    def handle(self, *args, **options):
        username = (options['username'] or '').strip()
        email = (options['email'] or '').strip()
        password = options['password'] or ''

        if not username or not password:
            raise CommandError(
                'Missing credentials. Add these to .env, then run again:\n'
                '  ADMIN_USERNAME=your-name\n'
                '  ADMIN_EMAIL=you@example.com\n'
                '  ADMIN_PASSWORD=a-long-password-you-choose'
            )
        if len(password) < 10:
            raise CommandError(
                'Use a password of at least 10 characters. This account can '
                'read every delegate\'s name, email and phone number.'
            )

        User = get_user_model()
        user, created = User.objects.get_or_create(
            username=username, defaults={'email': email},
        )
        if email:
            user.email = email
        user.is_staff = True
        user.is_superuser = True
        user.set_password(password)
        user.save()

        self.stdout.write(self.style.SUCCESS(
            f'{"Created" if created else "Updated"} admin "{username}".'
        ))
        self.stdout.write(
            'Sign in at /dashboard/login/ and at /admin/.\n'
            'Now remove ADMIN_USERNAME, ADMIN_EMAIL and ADMIN_PASSWORD from '
            '.env and restart the app.'
        )

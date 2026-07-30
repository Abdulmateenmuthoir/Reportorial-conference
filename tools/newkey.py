"""Print a fresh SECRET_KEY line, ready to paste into .env.

Deliberately plain Python: it imports no Django and reads no settings, so it
works before .env exists. That matters because with DEBUG off the app refuses
to start without a SECRET_KEY, which would otherwise leave you unable to run
any manage.py command to generate one.

Without a shell, run it from cPanel:
    Setup Python App -> your app -> Execute python script
    script: tools/newkey.py

With a shell:
    python tools/newkey.py
"""

import secrets

if __name__ == '__main__':
    # URL-safe base64: letters, digits, - and _ only.
    #
    # Django's own generator includes $ # ( ) and friends, which are punctuation
    # that .env parsers treat specially -- a key containing ${...} gets expanded
    # into something else entirely, and the app then fails to verify its own
    # sessions for reasons that are very hard to see. 64 bytes of entropy here
    # comfortably exceeds Django's 50-character default.
    key = secrets.token_urlsafe(64)
    print()
    print('Copy this whole line into .env:')
    print()
    print(f'SECRET_KEY={key}')
    print()

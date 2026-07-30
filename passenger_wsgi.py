"""Entry point for cPanel / LiteSpeed (Passenger).

cPanel's "Setup Python App" looks for this file at the application root and
imports the name `application` from it. Nothing here needs editing; the
application root and Python version are set in the cPanel UI.

After changing any code or .env value, restart the app either from the cPanel
UI or by running:

    touch tmp/restart.txt
"""

import os
import sys

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

# settings.py calls load_dotenv(BASE_DIR / '.env'), so SECRET_KEY, DEBUG,
# ALLOWED_HOSTS, SITE_URL and the SMTP block come from the .env file sitting
# next to this one. That file is deliberately not in git; upload it separately.
from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()

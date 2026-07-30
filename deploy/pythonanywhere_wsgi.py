"""WSGI entry point for PythonAnywhere.

PythonAnywhere does not read this file from the repository. It serves whatever
sits at `/var/www/<username>_pythonanywhere_com_wsgi.py`, so copy the contents
below into that file through the Web tab's "WSGI configuration file" link and
change PROJECT_DIR to match your username.

The repo's `passenger_wsgi.py` is the cPanel/LiteSpeed equivalent and is left
alone; the two hosts look for different filenames, so both can coexist.

Nothing here loads the environment by hand: `config/settings.py` already calls
`load_dotenv(BASE_DIR / '.env')`, so SECRET_KEY, DEBUG, ALLOWED_HOSTS and
SITE_URL come from the `.env` you upload next to `manage.py`. That file is not
in git, so it has to be created on the server.
"""

import os
import sys

# The directory holding manage.py. Change `abdulmateenmuthoir` to your
# PythonAnywhere username if it differs.
PROJECT_DIR = '/home/abdulmateenmuthoir/Cohic'

if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()

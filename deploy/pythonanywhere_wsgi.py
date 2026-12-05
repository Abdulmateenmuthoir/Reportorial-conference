"""WSGI entry point for PythonAnywhere.

PythonAnywhere does not read this file from the repository. It serves whatever
sits at `/var/www/<username>_pythonanywhere_com_wsgi.py`, so copy the contents
below into that file through the Web tab's "WSGI configuration file" link.

There is nothing to edit: the project directory is derived from the home of
whoever the web app runs as. A hardcoded username here produces only
`ModuleNotFoundError: No module named 'config'`, which says nothing about the
real cause, so it is worth not having to get right.

The repo's `passenger_wsgi.py` is the cPanel/LiteSpeed equivalent and is left
alone; the two hosts look for different filenames, so both can coexist.

Nothing here loads the environment by hand: `config/settings.py` already calls
`load_dotenv(BASE_DIR / '.env')`, so SECRET_KEY, DEBUG, ALLOWED_HOSTS and
SITE_URL come from the `.env` you upload next to `manage.py`. That file is not
in git, so it has to be created on the server.
"""

import os
import sys

# The directory holding manage.py, i.e. where the repo was cloned. Set
# PROJECT_DIR in the Web tab if you cloned it somewhere other than
# ~/Reportorial-conference.
PROJECT_DIR = os.environ.get(
    'PROJECT_DIR',
    os.path.join(os.path.expanduser('~'), 'Reportorial-conference'),
)

if not os.path.isfile(os.path.join(PROJECT_DIR, 'manage.py')):
    # Fail with the actual problem rather than letting the import of `config`
    # be the first thing anyone hears about a wrong path.
    raise RuntimeError(
        f'No manage.py in {PROJECT_DIR}. Clone the repo there, or set '
        f'PROJECT_DIR to wherever it lives.'
    )

if PROJECT_DIR not in sys.path:
    sys.path.insert(0, PROJECT_DIR)

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()

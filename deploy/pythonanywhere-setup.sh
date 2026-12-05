#!/usr/bin/env bash
# First-time setup on PythonAnywhere, run in a Bash console there.
#
#   git clone https://github.com/Abdulmateenmuthoir/Reportorial-conference.git ~/Reportorial-conference
#   bash ~/Reportorial-conference/deploy/pythonanywhere-setup.sh
#
# It clones nothing itself and touches nothing outside ~/Reportorial-conference
# and the virtualenv, so it is safe to re-run after a `git pull`.
set -euo pipefail

PROJECT_DIR="${PROJECT_DIR:-$HOME/Reportorial-conference}"
VENV_NAME="${VENV_NAME:-reportorial}"

cd "$PROJECT_DIR"

# Django 6.0 needs Python 3.12 or newer. Pick the newest the account offers;
# `ls /usr/bin/python3.*` lists them if the version below is missing.
PYTHON_BIN="${PYTHON_BIN:-/usr/bin/python3.13}"
if [ ! -x "$PYTHON_BIN" ]; then
    echo "ERROR: $PYTHON_BIN not found. Available interpreters:"
    ls /usr/bin/python3.* 2>/dev/null || true
    echo "Re-run with: PYTHON_BIN=/usr/bin/python3.NN bash $0"
    exit 1
fi

VENV_DIR="$HOME/.virtualenvs/$VENV_NAME"
if [ ! -d "$VENV_DIR" ]; then
    echo "==> creating virtualenv $VENV_NAME on $($PYTHON_BIN -V)"
    "$PYTHON_BIN" -m venv "$VENV_DIR"
fi

echo "==> installing requirements"
"$VENV_DIR/bin/pip" install --quiet --upgrade pip
"$VENV_DIR/bin/pip" install --quiet -r requirements.txt

# .env is deliberately not in git. Without SECRET_KEY the site refuses to boot
# when DEBUG is off, which is the intended behaviour, so write a testing one.
if [ ! -f .env ]; then
    echo "==> writing a testing .env"
    SECRET=$("$VENV_DIR/bin/python" -c \
        "from django.core.management.utils import get_random_secret_key as k; print(k())")
    HOST="${PA_HOST:-$(whoami).pythonanywhere.com}"
    cat > .env <<ENV
DEBUG=False
SECRET_KEY=$SECRET
ALLOWED_HOSTS=$HOST
CSRF_TRUSTED_ORIGINS=https://$HOST
SITE_URL=https://$HOST
CONTACT_EMAIL=info@mssnoyo.org

# Ticket mail goes over Brevo's HTTPS API, because free PythonAnywhere accounts
# block outbound SMTP. Paste the key from Brevo > SMTP & API > API keys, then
# reload the web app. Until it is filled in, no ticket is delivered and
# \`manage.py check\` fails with mail.E001 saying so.
BREVO_API_KEY=
ENV
else
    echo "==> .env already present, left alone"
fi

echo "==> migrate"
"$VENV_DIR/bin/python" manage.py migrate --noinput

echo "==> collectstatic"
"$VENV_DIR/bin/python" manage.py collectstatic --noinput --clear

echo "==> seed (institutions, Area Councils, Central Branches, schedule, speakers, FAQs)"
"$VENV_DIR/bin/python" manage.py seed

cat <<'DONE'

Done. Remaining steps are in the PythonAnywhere Web tab and cannot be scripted:

  1. Add a new web app -> Manual configuration -> the same Python version.
  2. Source code:  /home/<username>/Reportorial-conference
     Virtualenv:   /home/<username>/.virtualenvs/reportorial
  3. Open the "WSGI configuration file" link and replace its contents with
     deploy/pythonanywhere_wsgi.py from this repo. Paste it as is; it works
     out its own paths.
  4. Reload the web app.

Static files need no Web-tab mapping: WhiteNoise serves /static/ from inside
the app. Then create a login:

    python manage.py createsuperuser

DONE

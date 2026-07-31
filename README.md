# COHIC 2026

Website and delegate-registration system for the **Council of Higher
Institutions' Convention 2026**, a programme of the Muslim Students' Society of
Nigeria, Oyo State Area Unit.

Built by the COHIC Media and Publicity Committee.

| | |
|---|---|
| **Theme** | *Fides Deformata* |
| **Dates** | Thursday 10th – Sunday 13th September 2026 (4-day residential camp) |
| **Venue** | Federal College of Education (Special), Oyo |
| **Open to** | Higher institutions in Oyo State |
| **Delegate fee** | ₦3,000 |
| **Fee account** | 0004152778 · MSSN OYO AREA UNIT · Jaiz Bank |

---

## Run it locally

```bash
cd /Users/mac/cohic

python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt

cp .env.example .env          # then set SECRET_KEY and DEBUG=True
./.venv/bin/python tools/make_placeholders.py   # stand-in logo + venue image
./.venv/bin/python manage.py migrate
./.venv/bin/python manage.py seed               # institutions, councils, schedule
./.venv/bin/python manage.py createadmin        # reads ADMIN_* from .env
./.venv/bin/python manage.py runserver
```

Then: site at `/`, organiser dashboard at `/dashboard/`.

Generate a `SECRET_KEY` with:

```bash
python -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

`manage.py seed` is **not optional**. The registration form's two required
dropdowns are built from database rows, so nobody can register until it has run.

---

## The artwork you need to supply

Two files, both in `static/img/`:

| File | What it is | Where it appears |
|---|---|---|
| `Logo.png` | The Area Unit logo | Header, footer, splash, ticket, meal card, every email |
| `venue.jpg` | Photograph of the venue | Full-width banner under the nav bar on the home page |

`tools/make_placeholders.py` writes obvious stand-ins for both so the site runs
before the real artwork arrives. Replace them, then:

```bash
./.venv/bin/python manage.py build_logo        # cuts the favicons from Logo.png
./.venv/bin/python manage.py collectstatic --noinput
```

The filename is capital-L `Logo.png` throughout. Do not add a lowercase
`logo.png`; on macOS and Windows the two names collide.

---

## How registration works

The Unit does not take payment through the site. Every payment is checked by a
person, and that shapes the whole flow:

1. A delegate transfers **₦3,000** to the Unit account.
2. They complete the form at `/register/` and **upload the receipt** (required).
3. They land on their ticket immediately. It is stamped **PENDING** and they get
   a "registration received" email with the same ticket attached.
4. A member of the team opens `/dashboard/verify/`, sees the receipt beside the
   delegate's details, and clicks **Confirm** (or **Reject**, with a reason).
5. Confirming emails them a **confirmed** ticket. That is the one that admits
   them at the gate.

**A pending ticket does not admit anyone.** The check-in station refuses it and
tells the gate team to send the delegate to the registration desk. This is the
point of the whole verification step, so do not work around it.

Pending delegates **do** count against capacity, because they have already paid, so
their place is held.

### Statuses

| Status | Meaning |
|---|---|
| `pending` | Registered, receipt uploaded, awaiting verification |
| `confirmed` | Payment verified. Ticket is valid |
| `checked_in` | Admitted at the camp |
| `rejected` | Payment could not be verified. Delegate was emailed why |
| `cancelled` | Withdrawn. Place returned to the pool |

### The meal ticket

Every delegate ticket carries a meal card on its **reverse**: 4 camp days ×
3 services (Morning / Afternoon / Night), as empty boxes for the catering team
to tick. It is deliberately not fillable by the delegate.

It prints on page 2, so printing double-sided puts it on the back of the ticket.
The days come from `CAMP_DAYS` and the columns from `MEAL_PERIODS`, both in
`config/settings.py`.

---

## The organiser dashboard

Sign in at `/dashboard/login/`. Staff accounts only; there is a separate
`/admin/` for Django's own interface.

| Screen | What it is for |
|---|---|
| **Overview** | Counts, the pending queue, capacity, where delegates are coming from |
| **Verify payments** | The queue. Receipt on the left, Confirm / Reject on the right. Bulk-confirm too |
| **Registrations** | Everyone, filterable by status, institution, Area Council and gender. CSV export |
| **Check-in station** | QR scanner plus name search, for arrival day |
| **Camp schedule** | The running order, per day |
| **Speakers** | Names, and the **topic assigned** to each |
| **Institutions** | The registration dropdown |
| **Area Councils** | The second registration dropdown |
| **Programmes** | "Beyond COHIC", the Unit's other programmes |
| **Press & news**, **Gallery**, **What people say**, **FAQs** | Site content |
| **Capacity** | How many delegate places exist |
| **Messages**, **Subscribers** | What the public submits |

Content types are declared in `dashboard/registry.py`. One entry there gives you
a list page, a create form, an edit form and a delete confirmation, so adding a
model later is a few lines rather than a new set of views.

---

## Editing the convention's details

Everything factual lives in one place: the `COHIC`, `PAYMENT`, `DONATION`,
`CAMP_DAYS` and `MEAL_PERIODS` blocks at the bottom of `config/settings.py`.
They are exposed to every template by `core.context_processors.site_settings`,
so changing a date or an account number there changes it everywhere: pages,
tickets and emails alike.

The contact email and phone come from `.env` (`CONTACT_EMAIL`, `CONTACT_PHONE`)
because they differ between local and production.

### The institution and Area Council lists

Seeded from the Unit's own registers in `core/management/commands/seed.py`, then
maintained from the dashboard. Two things to know:

- Each list keeps exactly **one row flagged `is_other`**. Selecting it reveals a
  required text box so a delegate from an unlisted branch can name their own.
  Do not delete or duplicate that row.
- Area Councils store the **bare name** ("Eleyele"). The words "Area Council" are
  added on every display, so it reads "Eleyele Area Council" and never "Oyo".

The seeded institution list has **46** entries, not 47: "Iseyin College of
Technology, Iseyin" appeared twice in the source register and is stored once.

Branch and council levies are deliberately **not** in the database. The site
collects one flat ₦3,000 delegate fee; levies are the Unit's internal business.

---

## Email

Nothing works without this. Both the pending and the confirmed ticket depend on
outgoing mail, and a ticket that never arrives is a delegate stuck at the gate.

Mail goes out over **Brevo's HTTPS API**, not SMTP. Free PythonAnywhere
accounts block outbound SMTP entirely, and the API is unaffected by that. Put
the key from Brevo's *SMTP & API > API keys* page into `.env`:

```
BREVO_API_KEY=xkeysib-...
```

Two Brevo settings have to be right or every send fails with a 401:

- **Authorised IPs** (*Security > Authorised IPs*) is enabled on new accounts
  and rejects unknown addresses. Turn it off. Hosting providers send from
  rotating proxy IPs, so an allow-list breaks at random later.
- **`DEFAULT_FROM_EMAIL`** must be an address verified under *Senders*. This
  one is worth understanding: Brevo answers a send from an unverified address
  with an ordinary success, then rejects it out of band. Django records it as
  sent, the delegate is told their ticket is on the way, and the message does
  not exist. `send_test_email` checks the address against the account's
  verified senders before sending, and the rejection is visible after the fact
  under *Transactional > Logs*. `EMAIL_HOST` is still honoured as a fallback for hosts
that do allow outbound 587, but `BREVO_API_KEY` wins when both are set.

With neither set, Django prints mail to the console and **delivers nothing**.
That case reports every send as a success, so with `DEBUG=False` it now fails
`manage.py check` as `mail.E001` rather than going unnoticed. Prove delivery
properly with:

```bash
./.venv/bin/python manage.py send_test_email you@example.com
```

Set **SPF and DKIM** DNS records for the sending domain before the convention.
Without them Gmail increasingly spam-folders bulk mail.

Three templates, each in text and HTML:

| Template | Sent when |
|---|---|
| `pending.*` | On registering |
| `confirmation.*` | On confirming the payment |
| `rejected.*` | On rejecting it, carrying the reason |

---

## Tests

```bash
./.venv/bin/python manage.py test
```

24 tests covering the registration → pending → verify → confirmed → check-in
path, the "Other" dropdown behaviour, the meal card, that a pending ticket is
refused at the gate, and that every public page and dashboard screen renders.

Run them before deploying. They are the only thing standing between a template
typo and a delegate who cannot register.

---

## Deploying

### PythonAnywhere (testing)

For a throwaway test host, in a Bash console on PythonAnywhere:

```bash
git clone https://github.com/Abdulmateenmuthoir/Cohic.git ~/Cohic
bash ~/Cohic/deploy/pythonanywhere-setup.sh
```

That builds the virtualenv, writes a testing `.env` with a fresh `SECRET_KEY`,
migrates, collects static and seeds the dropdowns. The Web tab steps it prints
at the end have to be done by hand; `deploy/pythonanywhere_wsgi.py` is the file
to paste into the WSGI configuration, unedited.

Two things to know about the free tier. Outbound SMTP is blocked, which is why
mail goes over Brevo's API instead; set `BREVO_API_KEY` in `.env` and reload the
web app. And Django 6.0 needs Python 3.12 or newer, so the web app and the
virtualenv must both be on the newest interpreter the account offers.

### cPanel / LiteSpeed (production)

The project is set up for cPanel / LiteSpeed via `passenger_wsgi.py`, the same
way as its sibling site.

```bash
./.venv/bin/python manage.py collectstatic --noinput
./.venv/bin/python manage.py migrate
```

In production `.env`:

```
DEBUG=False
SECRET_KEY=<a fresh one, never from git history>
ALLOWED_HOSTS=yourdomain.ng,www.yourdomain.ng
CSRF_TRUSTED_ORIGINS=https://yourdomain.ng,https://www.yourdomain.ng
SITE_URL=https://www.yourdomain.ng
```

`SECURE_HSTS_SECONDS` stays at `0` until HTTPS is confirmed working on the real
domain. Turning it on early can make the site unreachable, and browsers
remember.

After changing code or `.env`, restart: `touch tmp/restart.txt`.

Note that `SITE_URL` is baked into every QR code at the moment the ticket is
generated. Set it correctly **before** the first real registration, or tickets
issued early will scan to the wrong host.

Two things to fix before launch:

- `CONTACT_EMAIL` currently defaults to a placeholder. Set the Unit's real
  address in `.env`.
- `DONATION` reuses the delegate-fee account. If the Unit opens a separate
  donations account, change it in `config/settings.py`.

---

## Layout

```
config/          settings (all convention details), urls, wsgi
core/            site content: programmes, posts, speakers, schedule,
                 gallery, FAQs, testimonials, subscribers, messages
registration/    Institution, AreaCouncil, EventSession, Registration;
                 the form, the QR builder, the three emails
dashboard/       organiser screens, driven by registry.py
templates/       every page; base.html holds the green palette
static/img/      Logo.png and venue.jpg go here
tools/           make_placeholders.py, newkey.py
```

The green accent is Radix "green", defined once in the Tailwind config inside
`templates/base.html` and mirrored in `templates/dashboard/base.html`. All
templates reference it as `accent-1` … `accent-12`, so re-theming is a matter of
swapping those twelve values.

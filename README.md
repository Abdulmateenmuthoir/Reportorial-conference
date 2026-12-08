# UaRC 2026 — Reportorial Conference & Business Summit

Website, free delegate registration, QR ticketing, and organiser dashboard for
the **2026 Unit Annual Reportorial Conference & Business Summit**, a programme
of the Muslim Students' Society of Nigeria (MSSN), Oyo State Area Unit.

| | |
|---|---|
| **Theme** | *Leadership: A Trust, Not a Prize* |
| **Business Summit** | *IDEATE • BUILD • SCALE — From Ideas to Opportunities, Funding, Growth & Global Markets* |
| **Dates** | Friday 11th – Saturday 12th December 2026 (2-day residential conference) |
| **Venue** | Lead City Conference Centre, Lead City University, Ibadan |
| **Open to** | Higher Institutions, Area Councils & Central Branches in Oyo State |
| **Delegate fee** | Free (no payment required) |
| **Domain** | `https://reportorial.mssnoyo.org/` |

---

## Run it locally

```bash
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt

cp .env.example .env          # then set SECRET_KEY and DEBUG=True
./.venv/bin/python manage.py migrate
./.venv/bin/python manage.py seed               # institutions, councils, central branches, schedule, speakers
./.venv/bin/python manage.py createadmin        # reads ADMIN_* from .env
./.venv/bin/python manage.py runserver
```

Then: site at `/`, organiser dashboard at `/dashboard/`.

`manage.py seed` is **not optional**. The registration form's category dropdowns
(Higher Institutions, Area Councils, Central Branches) are built from database
rows, so nobody can register until it has run.

---

## How registration works

Registration is **free** with no payment collection:

1. A delegate opens `/register/` and picks their **category** (*Higher Institution*, *Area Council*, or *Central Branch*).
2. The matching dropdown of branches appears (each includes an *"Other (please specify)"* option).
3. Submitting the form immediately creates a **Confirmed** registration with an `RC-XXXXXX` reference and a unique QR code, displays the printable ticket, and emails the QR ticket to the delegate.
4. On arrival at Lead City Conference Centre, staff scan the QR code or search by name/reference/phone in `/dashboard/check-in/` to admit the delegate.

---

## Seeded reference lists

- **46 Higher Institutions** + *"Other (please specify)"*
- **16 Area Councils** + *"Other (please specify)"*
- **19 Central Branches** + *"Other (please specify)"*
- **2-day Programme of Events** (Friday 11th – Saturday 12th December 2026)
- **Speakers & Resource Persons** (named speakers published; TBA slots unpublished until confirmed in the dashboard)

---

## Email

Ticket delivery uses **Brevo's HTTPS API** (`BREVO_API_KEY` in `.env`) via
`django-anymail`, falling back to SMTP (`EMAIL_HOST`) or the console backend
(blocked when `DEBUG=False` by `registration/checks.py`).

Prove delivery before launch with:

```bash
./.venv/bin/python manage.py send_test_email you@example.com
```

---

## Tests

```bash
./.venv/bin/python manage.py test
```

---

## Layout

```
config/          settings (all conference & sponsorship details), urls, wsgi
core/            site content: programmes, posts, speakers, schedule,
                 gallery, FAQs, testimonials, subscribers, messages
registration/    Institution, AreaCouncil, CentralBranch, EventSession,
                 Registration; category-driven form, QR builder, ticket email
dashboard/       organiser screens, driven by registry.py
templates/       every page; base.html holds the green palette
static/img/      Logo.png and banner.jpg
tools/           make_placeholders.py, newkey.py
```
# Reportorial-conference

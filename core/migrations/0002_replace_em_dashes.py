"""Rewrite the em dashes left in seeded rows.

The seed data was cleaned in source, but rows created from the old version keep
the old text. Re-running `seed` does not fix all of them: Institution is keyed
on `name` and ScheduleItem on `(day, title)`, so editing those strings makes
`update_or_create` insert a second row rather than update the first.

Each replacement carries its own punctuation because an em dash stands in for
different things in each sentence, and a blanket swap would read wrong in most
of them. Matching on the surrounding words rather than on the dash alone keeps
this idempotent and stops it touching anything the team writes later.
"""

from django.db import migrations

REPLACEMENTS = [
    ('annually too — it is', 'annually too. It is'),
    ('three services — morning', 'three services: morning'),
    ('scan through — settle', 'scan through, so settle'),
    ('Technology Track — Session', 'Technology Track: Session'),
    ('Kontagora — Oke-Ogun', 'Kontagora, Oke-Ogun'),
    ('COHIC 2026 — Full Camp', 'COHIC 2026 Full Camp'),
]

TEXT_FIELDS = ('CharField', 'TextField')


def replace(apps, schema_editor):
    for model in apps.get_models():
        names = [f.name for f in model._meta.fields
                 if f.get_internal_type() in TEXT_FIELDS]
        if not names:
            continue

        for obj in model.objects.all().iterator():
            dirty = []
            for name in names:
                value = getattr(obj, name)
                if not value or '—' not in value:
                    continue
                for old, new in REPLACEMENTS:
                    value = value.replace(old, new)
                if value != getattr(obj, name):
                    setattr(obj, name, value)
                    dirty.append(name)
            if dirty:
                obj.save(update_fields=dirty)


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_initial'),
        ('registration', '0001_initial'),
    ]

    operations = [
        # Text-only, and every replacement is matched on its surrounding words,
        # so there is nothing to undo and nothing that breaks on a re-run.
        migrations.RunPython(replace, migrations.RunPython.noop),
    ]

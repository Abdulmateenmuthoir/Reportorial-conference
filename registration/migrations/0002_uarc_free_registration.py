import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('registration', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='CentralBranch',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=160, unique=True)),
                ('order', models.PositiveIntegerField(default=0)),
                ('is_other', models.BooleanField(default=False, help_text='The "Other" row. Selecting it asks the delegate to type their branch. Keep exactly one of these.')),
                ('is_active', models.BooleanField(default=True)),
            ],
            options={
                'verbose_name': 'Central Branch',
                'verbose_name_plural': 'Central Branches',
                'ordering': ['is_other', 'order', 'name'],
            },
        ),
        migrations.RemoveField(
            model_name='eventsession',
            name='capacity',
        ),
        migrations.RemoveField(
            model_name='registration',
            name='amount_paid',
        ),
        migrations.RemoveField(
            model_name='registration',
            name='confirmation_sent',
        ),
        migrations.RemoveField(
            model_name='registration',
            name='payment_reference',
        ),
        migrations.RemoveField(
            model_name='registration',
            name='receipt',
        ),
        migrations.RemoveField(
            model_name='registration',
            name='review_note',
        ),
        migrations.RemoveField(
            model_name='registration',
            name='verified_at',
        ),
        migrations.RemoveField(
            model_name='registration',
            name='verified_by',
        ),
        migrations.AddField(
            model_name='registration',
            name='category',
            field=models.CharField(
                choices=[
                    ('higher_institution', 'Higher Institution'),
                    ('area_council', 'Area Council'),
                    ('central_branch', 'Central Branch'),
                ],
                default='higher_institution',
                max_length=25,
            ),
        ),
        migrations.AddField(
            model_name='registration',
            name='central_branch',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='registrations',
                to='registration.centralbranch',
            ),
        ),
        migrations.AddField(
            model_name='registration',
            name='central_branch_other',
            field=models.CharField(blank=True, max_length=160),
        ),
        migrations.AddField(
            model_name='registration',
            name='office',
            field=models.CharField(
                blank=True,
                choices=[
                    ('amir_ameerah', 'Amir / Ameerah'),
                    ('secretary', 'Secretary'),
                    ('pro', 'PRO (Public Relations Officer)'),
                    ('executive', 'Executive Member'),
                    ('past_leader', 'Past Leader'),
                    ('member', 'Member'),
                    ('guest', 'Guest / Invited Participant'),
                ],
                help_text='Your office or role in the Society, if applicable.',
                max_length=30,
            ),
        ),
        migrations.AlterField(
            model_name='registration',
            name='area_council',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='registrations',
                to='registration.areacouncil',
            ),
        ),
        migrations.AlterField(
            model_name='registration',
            name='email_sent',
            field=models.BooleanField(default=False, help_text='The confirmation ticket email went out.'),
        ),
        migrations.AlterField(
            model_name='registration',
            name='institution',
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='registrations',
                to='registration.institution',
            ),
        ),
        migrations.AlterField(
            model_name='registration',
            name='status',
            field=models.CharField(
                choices=[
                    ('confirmed', 'Confirmed'),
                    ('checked_in', 'Checked In'),
                    ('cancelled', 'Cancelled'),
                ],
                default='confirmed',
                max_length=20,
            ),
        ),
    ]

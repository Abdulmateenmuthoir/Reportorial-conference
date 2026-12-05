from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0002_replace_em_dashes'),
    ]

    operations = [
        migrations.AlterField(
            model_name='galleryalbum',
            name='name',
            field=models.CharField(help_text='e.g. "UaRC 2026"', max_length=160),
        ),
        migrations.AlterField(
            model_name='post',
            name='author',
            field=models.CharField(
                default='Reportorial Conference & Business Summit Committee',
                max_length=120,
            ),
        ),
        migrations.AlterField(
            model_name='programme',
            name='is_flagship',
            field=models.BooleanField(
                default=False,
                help_text='Flagship conference/summit, pinned to the top.',
            ),
        ),
        migrations.AlterField(
            model_name='scheduleitem',
            name='day',
            field=models.PositiveSmallIntegerField(
                choices=[
                    (1, 'Day 1: Friday, 11 December'),
                    (2, 'Day 2: Saturday, 12 December'),
                    (3, 'Day 3: Sunday, 13 December'),
                ],
                default=1,
            ),
        ),
        migrations.AlterField(
            model_name='testimonial',
            name='role',
            field=models.CharField(
                blank=True,
                help_text='e.g. "Amir, The Polytechnic of Ibadan · UaRC Delegate"',
                max_length=200,
            ),
        ),
    ]

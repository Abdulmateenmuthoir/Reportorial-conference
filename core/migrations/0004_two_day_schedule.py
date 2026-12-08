from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0003_uarc_labels'),
    ]

    operations = [
        migrations.AlterField(
            model_name='scheduleitem',
            name='day',
            field=models.PositiveSmallIntegerField(
                choices=[
                    (1, 'Day 1: Friday, 11 December'),
                    (2, 'Day 2: Saturday, 12 December'),
                ],
                default=1,
            ),
        ),
    ]

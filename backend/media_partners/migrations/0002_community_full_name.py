from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("media_partners", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="community",
            name="full_name",
            field=models.CharField(
                blank=True,
                help_text="Longer name used internally, e.g. Python Milano for PyMI.",
                max_length=200,
                verbose_name="full name",
            ),
        ),
        migrations.AlterField(
            model_name="community",
            name="name",
            field=models.CharField(
                help_text="The name shown on the website.",
                max_length=200,
                verbose_name="name",
            ),
        ),
    ]

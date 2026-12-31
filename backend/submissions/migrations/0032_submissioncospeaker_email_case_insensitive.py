from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("submissions", "0031_submission_co_speakers"),
        ("users", "0009_user_email_case_insensitive"),
    ]

    operations = [
        migrations.AlterField(
            model_name="submissioncospeaker",
            name="email",
            field=models.EmailField(
                db_collation="case_insensitive",
                max_length=254,
                verbose_name="email",
            ),
        ),
    ]

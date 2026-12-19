from django.db import migrations, models

import notifications.models


class Migration(migrations.Migration):
    dependencies = [
        ("notifications", "0025_add_media_partner_invitation_template"),
    ]

    operations = [
        migrations.AddField(
            model_name="sentemail",
            name="body_file",
            field=models.FileField(
                blank=True,
                null=True,
                storage=notifications.models.private_storage_getter,
                upload_to=notifications.models.sent_email_body_upload_to,
                verbose_name="body file",
            ),
        ),
        migrations.AlterField(
            model_name="sentemail",
            name="body",
            field=models.TextField(
                blank=True, db_column="body", null=True, verbose_name="database body"
            ),
        ),
        migrations.RenameField(
            model_name="sentemail",
            old_name="body",
            new_name="db_body",
        ),
        migrations.RemoveField(
            model_name="sentemail",
            name="text_body",
        ),
    ]

from django.db import migrations, models
from django.db.models import Count
from django.db.models.functions import Lower


def check_no_emails_differing_only_by_case(apps, schema_editor):
    User = apps.get_model("users", "User")
    duplicated_emails = (
        User.objects.annotate(lower_email=Lower("email"))
        .values("lower_email")
        .annotate(accounts=Count("id"))
        .filter(accounts__gt=1)
        .count()
    )

    if duplicated_emails:
        raise RuntimeError(
            f"{duplicated_emails} emails belong to more than one account when "
            "ignoring case. Merge those accounts before running this migration."
        )


class Migration(migrations.Migration):
    dependencies = [
        ("users", "0008_user_admin_all_conferences_user_admin_conferences"),
    ]

    operations = [
        migrations.RunSQL(
            "CREATE COLLATION IF NOT EXISTS case_insensitive "
            "(provider = icu, locale = 'und-u-ks-level2', deterministic = false)",
            reverse_sql="DROP COLLATION IF EXISTS case_insensitive",
        ),
        migrations.RunPython(
            check_no_emails_differing_only_by_case, migrations.RunPython.noop
        ),
        # Postgres refuses pattern_ops indexes on a nondeterministic collation.
        migrations.RunSQL(
            "DROP INDEX IF EXISTS users_user_email_243f6e77_like",
            reverse_sql=(
                "CREATE INDEX IF NOT EXISTS users_user_email_243f6e77_like "
                "ON users_user (email varchar_pattern_ops)"
            ),
        ),
        migrations.AlterField(
            model_name="user",
            name="email",
            field=models.EmailField(
                db_collation="case_insensitive",
                max_length=254,
                unique=True,
                verbose_name="email address",
            ),
        ),
    ]

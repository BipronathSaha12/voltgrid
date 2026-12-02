from django.db import migrations


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        ('auth', '0012_alter_user_first_name_max_length'),
    ]

    operations = [
        migrations.RunSQL(
            sql=(
                "CREATE INDEX IF NOT EXISTS auth_user_upper_username_idx "
                "ON auth_user (UPPER(username));"
            ),
            reverse_sql="DROP INDEX IF EXISTS auth_user_upper_username_idx;",
        ),
        migrations.RunSQL(
            sql=(
                "CREATE INDEX IF NOT EXISTS auth_user_upper_email_idx "
                "ON auth_user (UPPER(email));"
            ),
            reverse_sql="DROP INDEX IF EXISTS auth_user_upper_email_idx;",
        ),
    ]

from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("app1", "0007_widen_integer_ids"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            # These columns already exist in the externally managed acc_users
            # table. Update Django's migration state without altering that table.
            database_operations=[],
            state_operations=[
                migrations.AddField(
                    model_name="accusers",
                    name="client_id",
                    field=models.CharField(max_length=100),
                ),
                migrations.AddField(
                    model_name="accusers",
                    name="notification_token",
                    field=models.TextField(blank=True, null=True),
                ),
                migrations.AlterUniqueTogether(
                    name="accusers",
                    unique_together={("id", "client_id")},
                ),
            ],
        ),
    ]

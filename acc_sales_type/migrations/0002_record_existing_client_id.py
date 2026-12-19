from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("acc_sales_type", "0001_initial"),
    ]

    operations = [
        migrations.SeparateDatabaseAndState(
            # acc_sales_types is already populated and the client_id column is
            # already used by the API. Record it without altering the table.
            database_operations=[],
            state_operations=[
                migrations.AddField(
                    model_name="accsalestype",
                    name="client_id",
                    field=models.CharField(max_length=50),
                ),
            ],
        ),
    ]

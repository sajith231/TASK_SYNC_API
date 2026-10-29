from django.db import migrations


class Migration(migrations.Migration):
    initial = True

    operations = [
        migrations.RunSQL(
            sql=[
                "ALTER TABLE stock_report ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE stock_report_id_seq AS bigint",
            ],
            reverse_sql=[
                "ALTER SEQUENCE stock_report_id_seq AS integer",
                "ALTER TABLE stock_report ALTER COLUMN id TYPE integer",
            ],
        ),
    ]

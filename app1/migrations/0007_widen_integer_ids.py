from django.db import migrations


class Migration(migrations.Migration):
    dependencies = [
        ("app1", "0006_accledgers_super_code_accmaster_super_code_and_more"),
    ]

    operations = [
        migrations.RunSQL(
            sql=[
                "ALTER TABLE acc_master ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE acc_master_id_seq AS bigint",
                "ALTER TABLE acc_ledgers ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE acc_ledgers_id_seq AS bigint",
                "ALTER TABLE acc_invmast ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE acc_invmast_id_seq AS bigint",
                "ALTER TABLE cashandbankaccmaster ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE cashandbankaccmaster_id_seq AS bigint",
                "ALTER TABLE acc_tt_servicemaster ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE acc_tt_servicemaster_id_seq AS bigint",
                "ALTER TABLE sales_today ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE sales_today_id_seq AS bigint",
                "ALTER TABLE purchase_today ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE purchase_today_id_seq AS bigint",
                "ALTER TABLE sales_daywise ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE sales_daywise_id_seq AS bigint",
                "ALTER TABLE sales_monthwise ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE sales_monthwise_id_seq AS bigint",
                "ALTER TABLE salesreturn_report ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE salesreturn_report_id_seq AS bigint",
                "ALTER TABLE purchase_daywise ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE purchase_daywise_id_seq AS bigint",
                "ALTER TABLE purchase_monthwise ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE purchase_monthwise_id_seq AS bigint",
                "ALTER TABLE salesreturn_daywise ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE salesreturn_daywise_id_seq AS bigint",
                "ALTER TABLE salesreturn_monthwise ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE salesreturn_monthwise_id_seq AS bigint",
            ],
            reverse_sql=[],
        ),
    ]

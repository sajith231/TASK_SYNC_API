from django.db import migrations


class Migration(migrations.Migration):
    initial = True

    operations = [
        migrations.RunSQL(
            sql=[
                "CREATE SEQUENCE IF NOT EXISTS type_wise_salestoday_id_seq AS bigint",
                """
                CREATE TABLE IF NOT EXISTS type_wise_salestoday (
                    id bigint NOT NULL DEFAULT nextval('type_wise_salestoday_id_seq'),
                    type varchar(30) NOT NULL,
                    nettotal numeric(15, 3) NOT NULL,
                    billcount integer NOT NULL,
                    client_id varchar(100) NOT NULL,
                    CONSTRAINT type_wise_salestoday_pkey PRIMARY KEY (id),
                    CONSTRAINT type_wise_salestoday_type_client_id_key
                        UNIQUE (type, client_id)
                )
                """,
                "ALTER TABLE type_wise_salestoday ALTER COLUMN id TYPE bigint",
                "ALTER SEQUENCE type_wise_salestoday_id_seq AS bigint",
                "ALTER SEQUENCE type_wise_salestoday_id_seq OWNED BY type_wise_salestoday.id",
            ],
            reverse_sql=[
                "ALTER SEQUENCE type_wise_salestoday_id_seq AS integer",
                "ALTER TABLE type_wise_salestoday ALTER COLUMN id TYPE integer",
            ],
        ),
    ]

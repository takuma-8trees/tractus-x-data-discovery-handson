from lab_db import portal_sql

for table in ['companies', 'connectors', 'connector_statuses', 'connector_types']:
    print(table)
    print(portal_sql(f"SELECT column_name,data_type,is_nullable,column_default FROM information_schema.columns WHERE table_schema='portal' AND table_name='{table}' ORDER BY ordinal_position;"))
    print(portal_sql(f'SELECT row_to_json(t) FROM (SELECT * FROM portal.{table} LIMIT 3) t;'))

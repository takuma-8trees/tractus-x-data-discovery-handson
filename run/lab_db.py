"""Scoped SQL helper for the demonstration Portal database only."""
import subprocess
from lab_http import ROOT

def portal_sql(sql, database='postgres'):
    return subprocess.check_output(['kubectl', '--kubeconfig', str(ROOT / '.state/kubeconfig'),
        '-n', 'tractus-discovery', 'exec', '-i', 'umbrella-portal-backend-postgresql-0', '--',
        'sh', '-c', 'export PGPASSWORD="$POSTGRES_PASSWORD"; exec psql -X -v ON_ERROR_STOP=1 -At -U postgres -d "$1"',
        'sh', database], input=sql, text=True)

if __name__ == '__main__':
    print(portal_sql('SELECT datname FROM pg_database;', 'postgres'))
    print(portal_sql("SELECT table_schema, table_name FROM information_schema.tables WHERE table_schema NOT IN ('pg_catalog','information_schema');"))

"""Local, values-free SQLite storage audit. No HTTP endpoint exposes this tool."""
import argparse
import os
from pathlib import Path
from app.storage import Database

FORBIDDEN = {'master_password', 'plaintext_R', 'K_MP', 'K_device', 'K_unlock', 'K_site',
             'K_metadata', 'K_sms_factor', 'website_password', 'recovery_secret', 'plaintext_username', 'plaintext_domain', 'phone', 'mobile_number'}

def inspect(path):
    if not Path(path).exists():
        raise SystemExit('Database does not exist; start backend or pass --database')
    db = Database(path)
    all_columns = set()
    with db.connection() as con:
        for table in ('users', 'credentials', 'accounts', 'sms_factors'):
            columns = [r['name'] for r in con.execute(f'PRAGMA table_info({table})')]
            if not columns:
                print(f'\n{table.upper()} not present (database has not run the additive migration)')
                continue
            all_columns.update(columns)
            count = con.execute(f'SELECT COUNT(*) FROM {table}').fetchone()[0]
            print(f'\n{table.upper()} ({count} records)')
            for field in columns:
                nonnull = con.execute(f'SELECT COUNT(*) FROM {table} WHERE {field} IS NOT NULL').fetchone()[0]
                print(f'  {field:28} SCHEMA PRESENT; {nonnull} populated')
    print('\nFORBIDDEN PLAINTEXT COLUMNS')
    for field in sorted(FORBIDDEN):
        print(f'  {field:28} {"PRESENT — FAIL" if field in all_columns else "NOT PRESENT"}')
    if FORBIDDEN & all_columns: raise SystemExit(1)
    print('\nSchema audit passed. This proves column absence, not ciphertext contents; run persistence tests too.')

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--database', default=os.getenv('V2_DATABASE', str(Path(__file__).resolve().parents[2] / 'data/vault.db')))
    inspect(parser.parse_args().database)

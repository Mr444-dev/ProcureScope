"""Disposable CI database only."""

import os

import psycopg

from procurescope.database import SCHEMA_SQL

with psycopg.connect(os.environ["CI_DATABASE"]) as conn:
    conn.execute(SCHEMA_SQL)
    conn.execute("""
        insert into source_notice_versions
          (notice_key, publication_number, source_hash, source_payload,
           publication_date, deadline, cpv_codes)
        values
          ('valid','1-2026','a','{}',current_date,current_date+1,'["72000000"]'),
          ('missing','2-2026','b','{}',current_date,null,'["72000000"]'),
          ('invalid','3-2026','c','{}',current_date+3,current_date+2,'["72000000"]')
    """)


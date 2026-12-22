"""Exercise the actual upsert and supply three boundary cases for dbt in CI."""

import os
from datetime import timedelta
from uuid import uuid4

import psycopg

from procurescope.database import Database
from procurescope.normalize import normalize_notice

dsn = os.environ["CI_DATABASE"]
db = Database(dsn)
db.ensure_schema()


def load(records, today):
    run = uuid4()
    db.start_run(run, "integration fixture", today, today)
    rows = [normalize_notice(record) for record in records]
    db.upsert_notices(rows, run)
    db.reject_records(run, 1, [("missing id", {"title": "bad record"})])
    db.finish_run(run, "succeeded", 1, len(rows) + 1, len(rows), 1)


def state(conn):
    return conn.execute("""
        select first_seen_at, source_changed_at, source_hash, deadline
        from source_notice_versions where publication_number='1-2026'
    """).fetchone()


with psycopg.connect(dsn, autocommit=True) as conn:
    today = conn.execute("select current_date").fetchone()[0]
    tomorrow = (today + timedelta(days=1)).isoformat()
    common = {
        "classification-cpv": ["72000000"],
        "publication-date": today.isoformat(),
        "buyer-name": {"pol": ["Fixture"]},
        "notice-type": "cn-standard",
    }
    valid = common | {
        "publication-number": "1-2026",
        "deadline-receipt-tender-date-lot": [tomorrow],
    }
    missing = common | {"publication-number": "2-2026"}
    early = common | {
        "publication-number": "3-2026",
        "publication-date": (today + timedelta(days=3)).isoformat(),
        "deadline-receipt-tender-date-lot": [tomorrow],
    }
    load([valid, missing, early], today)
    before = state(conn)
    assert before and before[3].isoformat() == tomorrow
    load([valid, missing, early], today)
    assert state(conn) == before, "Identical replay changed source metadata"
    corrected = (today + timedelta(days=2)).isoformat()
    load([valid | {"deadline-receipt-tender-date-lot": [corrected]}], today)
    after = state(conn)
    assert after[0] == before[0] and after[1] > before[1] and after[2] != before[2]
    assert after[3].isoformat() == corrected
    assert conn.execute("select count(*) from source_notice_versions").fetchone()[0] == 3
    assert (
        conn.execute("select count(*) from ingestion_runs where status='succeeded'").fetchone()[0]
        == 3
    )
    assert conn.execute("select count(*) from rejected_records").fetchone()[0] == 3

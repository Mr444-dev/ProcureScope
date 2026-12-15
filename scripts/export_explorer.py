"""Build the offline notice explorer from one complete TED Search page."""

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from procurescope.normalize import normalize_notice  # noqa: E402

QUERY = (
    "publication-date = (20261001 <> 20261007) AND "
    "classification-cpv = 72* AND place-of-performance IN (POL)"
)
FIELDS = [
    "publication-number",
    "publication-date",
    "buyer-name",
    "notice-title",
    "title-proc",
    "notice-type",
    "deadline",
    "deadline-receipt-tender-date-lot",
    "classification-cpv",
    "form-type",
]


def export(raw: bytes) -> None:
    data = json.loads(raw)
    notices = data["notices"]
    if data.get("timedOut") or not notices or len(notices) != data["totalNoticeCount"]:
        raise ValueError("Incomplete snapshot. Narrow the date range or fetch all pages.")
    rows = {}
    for notice in notices:
        n = normalize_notice(notice)
        number = n["publication_number"]
        if not re.fullmatch(r"[0-9]+-[0-9]{4}", number or "") or number in rows:
            raise ValueError("Missing or repeated publication number")
        day = n["publication_date"]
        if not day or not "2026-10-01" <= day.isoformat() <= "2026-10-07":
            raise ValueError("Publication outside the explorer week")
        rows[number] = dict(
            id=number,
            buyer=n["buyer_name"] or "Unspecified",
            title=n["title"] or "Untitled notice",
            kind=notice.get("notice-type") or "Other",
            date=n["publication_date"].isoformat(),
            deadline=n["deadline"].isoformat() if n["deadline"] else None,
        )
    snapshot = dict(
        query=QUERY,
        sha256=hashlib.sha256(raw).hexdigest(),
        rows=sorted(rows.values(), key=lambda x: (x["date"], x["id"])),
    )
    output = ROOT / "demo" / "snapshot.js"
    output.parent.mkdir(exist_ok=True)
    output.write_text(
        "const snapshot = " + json.dumps(snapshot, ensure_ascii=False, indent=2) + ";\n",
        encoding="utf-8",
    )
    print(f"Exported {len(rows)} notices to {output}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Reuse a response for the documented query")
    options = parser.parse_args()
    if options.archive:
        export(options.archive.read_bytes())
    else:
        import requests

        response = requests.post(
            "https://api.ted.europa.eu/v3/notices/search",
            json=dict(query=QUERY, fields=FIELDS, limit=250, paginationMode="ITERATION"),
            timeout=45,
        )
        response.raise_for_status()
        export(response.content)

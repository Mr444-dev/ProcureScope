"""Publish one complete, bounded TED window. Never replace a good extract on partial results."""

import hashlib
import json
import re
import tempfile
from collections import Counter
from datetime import UTC, date, datetime, timedelta
from decimal import Decimal
from pathlib import Path
from zoneinfo import ZoneInfo

from .ted import TedSearchClient

OUTPUT = Path(__file__).resolve().parents[2] / "demo" / "latest.json"
FIELDS = """publication-number publication-date buyer-name notice-title notice-type
deadline deadline-receipt-tender-date-lot place-of-performance result-value-notice
result-value-cur-notice received-submissions-type-code received-submissions-type-val""".split()
REGIONS = set(
    "PL21 PL22 PL41 PL42 PL43 PL51 PL52 PL61 PL62 PL63 PL71 PL72 PL81 PL82 PL84 PL91 PL92".split()
)


def text(field):
    if isinstance(field, dict):
        return text(field.get("pol") or field.get("eng") or next(iter(field.values()), ""))
    if isinstance(field, list):
        return " · ".join(filter(None, map(text, field)))
    return str(field or "").strip()


def earliest(values):
    days = [date.fromisoformat(v[:10]).isoformat() for v in values or []]
    return min(days, default=None)


def extract(n):
    code = n["publication-number"]
    if not re.fullmatch(r"[0-9]{1,9}-[0-9]{4}", code):
        raise ValueError("Invalid publication number")
    places = {s[:4] for s in n.get("place-of-performance", [])}
    amount = n.get("result-value-notice")
    currency = n.get("result-value-cur-notice")
    if amount is not None:
        value = Decimal(str(amount))
        if not value.is_finite() or abs(value) > 10**20:
            raise ValueError("Out-of-range award")
        amount = format(value, "f")
    if currency is not None and not re.fullmatch("[A-Z]{3}", currency):
        raise ValueError("Invalid currency code")
    codes = n.get("received-submissions-type-code", [])
    values = n.get("received-submissions-type-val", [])
    if len(codes) != len(values):
        raise ValueError("Unpaired submission statistics")
    bids = None
    if codes:
        bids = []
        for key, raw in zip(codes, values, strict=True):
            if key != "tenders":
                continue
            if not re.fullmatch(r"[0-9]+", str(raw)):
                raise ValueError("Expected a nonnegative integer tender count")
            bids.append(int(raw))
    return dict(
        id=code,
        date=date.fromisoformat(n["publication-date"][:10]).isoformat(),
        title=text(n.get("notice-title")) or "Untitled notice",
        buyer=text(n.get("buyer-name")) or "Unspecified",
        kind=n.get("notice-type") or "Other",
        regions=sorted(places & REGIONS),
        deadline=earliest(n.get("deadline-receipt-tender-date-lot")),
        generic=earliest(n.get("deadline")),
        amount=amount,
        currency=currency,
        tenders=bids or None,
    )


def quality(rows):
    return dict(
        notices=len(rows),
        mapped=sum(bool(r["regions"]) for r in rows),
        dated=sum(bool(r["deadline"] or r["generic"]) for r in rows),
        conflicts=sum(
            bool(r["generic"] and r["deadline"] and r["generic"] != r["deadline"]) for r in rows
        ),
        awards=sum(r["amount"] is not None and bool(r["currency"]) for r in rows),
        bids=sum(bool(r["tenders"]) for r in rows),
    )


def collect(client, end):
    start = end - timedelta(days=6)
    days = [(start + timedelta(days=i)).isoformat() for i in range(7)]
    query = f"publication-date = ({start:%Y%m%d} <> {end:%Y%m%d})"
    query += " AND classification-cpv = 72* AND place-of-performance IN (POL)"
    rows, hashes = [], []
    total = None
    for page in client.iter_pages(query, FIELDS):
        current = page.payload["totalNoticeCount"]
        if total is None:
            total = current
        if current != total or page.timed_out or page.page_number > 20:
            raise ValueError("Unstable, incomplete or oversized query")
        hashes.append(hashlib.sha256(page.body).hexdigest())
        rows.extend(map(extract, page.payload["notices"]))
        if len(rows) == total:
            break
    ids = Counter(r["id"] for r in rows)
    if (
        not rows
        or len(rows) != total
        or len(ids) != total
        or any(r["date"] not in days for r in rows)
    ):
        raise ValueError("Window rejected: count, ID or publication date mismatch")
    return dict(
        schema=1,
        days=days,
        query=query,
        hashes=hashes,
        fetched=datetime.now(UTC).isoformat(timespec="seconds"),
        quality=quality(rows),
        rows=sorted(rows, key=lambda x: x["id"]),
    )


def refresh(path=OUTPUT):
    data = collect(
        TedSearchClient("https://api.ted.europa.eu/v3/notices/search", 250),
        datetime.now(ZoneInfo("Europe/Warsaw")).date(),
    )
    history = json.loads(path.read_text(encoding="utf8"))["history"] if path.exists() else []
    entry = dict(at=data["fetched"], **data["quality"])
    data["history"] = [entry, *history[:13]]
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        tmp = Path(handle.name)
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf8")
        tmp.chmod(0o644)
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)
    print(entry)


if __name__ == "__main__":
    refresh()

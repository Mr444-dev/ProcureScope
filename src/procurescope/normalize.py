from __future__ import annotations

import hashlib
import json
import re
from datetime import date, datetime
from typing import Any
from urllib.parse import quote

LANGUAGE_PRIORITY = ("pol", "eng", "pl", "en")


def _normal_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]", "", value.lower())


def _lookup(record: dict[str, Any], *names: str) -> Any:
    # Prefer the declared field, even when the API reorders its JSON keys.
    # Resolve spelling variants consistently after an exact match.
    matches: dict[str, list[str]] = {}
    wanted = {_normal_key(name) for name in names}
    for key, value in record.items():
        if value is None or (isinstance(value, str) and not value.strip()):
            continue
        if isinstance(value, list | dict) and not value:
            continue
        normalized = _normal_key(str(key))
        if normalized in wanted:
            matches.setdefault(normalized, []).append(key)
    for name in names:
        keys = matches.get(_normal_key(name))
        if keys:
            return record[name if name in keys else min(keys, key=str)]
    return None


def _flatten_text(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, str | int | float):
        result = str(value).strip()
        return result or None
    if isinstance(value, list):
        values = dict.fromkeys(_flatten_text(item) for item in value)
        return "; ".join(item for item in values if item) or None
    if isinstance(value, dict):
        for key in ("value", "text", "name", "label", "code", "id"):
            if key in value:
                result = _flatten_text(value[key])
                if result:
                    return result
        normalized = {str(key).lower(): item for key, item in value.items()}
        for language in LANGUAGE_PRIORITY:
            result = _flatten_text(normalized.get(language))
            if result:
                return result
        for key in sorted(value, key=lambda item: str(item).casefold()):
            result = _flatten_text(value[key])
            if result:
                return result
        return None
    return None


def _as_list(value: Any) -> list[Any]:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def _parse_date(value: Any) -> date | None:
    if isinstance(value, list):
        parsed = [candidate for item in value if (candidate := _parse_date(item))]
        return min(parsed) if parsed else None
    text = _flatten_text(value)
    if not text:
        return None
    # TED date fields can carry an XML date offset. Keep the published local day.
    day = r"(\d{4}-\d{2}-\d{2}|\d{8})"
    match = re.fullmatch(day + r"(?:Z|[+-](?:(?:0\d|1[0-3]):[0-5]\d|14:00))?", text)
    try:
        if match:
            return date.fromisoformat(match[1])
        if re.match(day + r"[T ]\d{2}:\d{2}", text):
            return datetime.fromisoformat(text).date()
    except ValueError:
        return None
    return None


def _first_date(record: dict[str, Any], *fields: str) -> date | None:
    for field in fields:
        candidate = _parse_date(_lookup(record, field))
        if candidate is not None:
            return candidate
    return None


def _code_values(value: Any) -> list[str]:
    output: list[str] = []
    for item in _as_list(value):
        if isinstance(item, dict):
            candidate = next(
                (item[key] for key in ("code", "value", "id") if key in item), None
            )
        else:
            candidate = item
        text = _flatten_text(candidate)
        if text:
            output.append(text)
    return list(dict.fromkeys(output))


def _places(value: Any) -> list[dict[str, Any]]:
    places: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in _as_list(value):
        place: dict[str, Any] | None = None
        if isinstance(item, dict):
            place = {
                "country": _flatten_text(
                    _lookup(
                        item,
                        "place-of-performance-country-proc",
                        "place-of-performance-country-lot",
                        "country",
                        "country-code",
                    )
                ),
                "city": _flatten_text(
                    _lookup(
                        item,
                        "place-of-performance-city-proc",
                        "place-of-performance-city-lot",
                        "city",
                        "city-name",
                    )
                ),
                "nuts": _flatten_text(_lookup(item, "nuts", "country-subdivision")),
                "description": _flatten_text(
                    _lookup(item, "description", "region", "other")
                ),
            }
            place = {key: val for key, val in place.items() if val}
        else:
            text = _flatten_text(item)
            if text:
                place = {"code_or_text": text}
        if place:
            signature = json.dumps(place, ensure_ascii=False, sort_keys=True)
            if signature not in seen:
                places.append(place)
                seen.add(signature)
    return places


def normalize_notice(record: dict[str, Any]) -> dict[str, Any]:
    """Convert one TED search result to a stable, explicitly lossy Silver row."""
    publication_number = _flatten_text(
        _lookup(record, "publication-number", "ND")
    )
    notice_identifier = _flatten_text(
        _lookup(record, "notice-identifier", "notice-id")
    )
    publication_date = _first_date(record, "publication-date", "PD")
    version = _flatten_text(_lookup(record, "notice-version", "version"))
    identity = notice_identifier or publication_number
    if not identity:
        raise ValueError("missing both publication-number and notice-identifier")

    # Publication number is retained as a separate source attribute. The key is
    # deterministic for a notice/version so repeated pulls are idempotent.
    version_identity = version or (publication_date.isoformat() if publication_date else "")
    notice_key = hashlib.sha256(
        f"{identity}|{version_identity}".encode()
    ).hexdigest()

    title = _flatten_text(
        _lookup(
            record,
            "notice-title",
            "title-proc",
            "notice-title-proc",
            "title",
        )
    )
    buyer_name = _flatten_text(
        _lookup(
            record,
            "buyer-name",
            "organisation-name-buyer",
            "buyer",
        )
    )
    buyer_country = _flatten_text(
        _lookup(
            record,
            "buyer-country",
            "organisation-country-buyer",
        )
    )
    # Prefer the dates supplied per tender lot, regardless of field order in the response.
    deadline = _first_date(
        record,
        "deadline-receipt-tender-date-lot",
        "deadline",
        "deadline-date-lot",
        "deadline-date-part",
    )
    cpv_codes = _code_values(
        _lookup(record, "classification-cpv", "main-classification-proc")
    )
    locations = _places(
        _lookup(
            record,
            "place-of-performance",
            "place-of-performance-country-proc",
            "place-of-performance-country-lot",
        )
    )
    source_payload = json.dumps(
        record, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    )
    source_hash = hashlib.sha256(source_payload.encode("utf-8")).hexdigest()

    award_fields = {
        name: _lookup(record, name)
        for name in (
            "result-lot-identifier",
            "result-value-lot",
            "result-value-cur-lot",
            "result-value-notice",
            "result-value-cur-notice",
            "winner-name",
            "winner-identifier",
        )
        if _lookup(record, name) is not None
    }
    notice_url = _flatten_text(_lookup(record, "notice-url", "url"))
    if not notice_url and publication_number:
        notice_url = (
            "https://ted.europa.eu/en/notice/-/detail/"
            f"{quote(publication_number, safe='-')}"
        )

    return {
        "notice_key": notice_key,
        "publication_number": publication_number,
        "notice_identifier": notice_identifier,
        "notice_version": version,
        "publication_date": publication_date,
        "title": title,
        "buyer_name": buyer_name,
        "buyer_country": buyer_country,
        "deadline": deadline,
        "cpv_codes": cpv_codes,
        "performance_locations": locations,
        "procedure_identifier": _flatten_text(
            _lookup(record, "procedure-identifier", "internal-identifier-proc")
        ),
        "form_type": _flatten_text(
            _lookup(record, "form-type", "notice-type", "notice-subtype")
        ),
        "notice_url": notice_url,
        "award_fields": award_fields,
        "source_hash": source_hash,
        "source_payload": source_payload,
    }

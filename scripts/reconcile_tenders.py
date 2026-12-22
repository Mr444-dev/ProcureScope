"""Compare TED search arrays with per-group counts in the original eForms XML."""

import argparse
import csv
import json
import re
import time
from pathlib import Path

import requests
from defusedxml import ElementTree

ROOT = Path(__file__).resolve().parents[1]


def counts(body):
    doc = ElementTree.fromstring(body)
    result = []
    for group in doc.iter():
        if group.findtext("{*}StatisticsCode") == "tenders":
            result.append(int(group.findtext("{*}StatisticsNumeric")))
    return sorted(result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "demo/latest.json")
    parser.add_argument("--output", type=Path, required=True)
    opts = parser.parse_args()
    extract = json.loads(opts.input.read_text(encoding="utf-8"))
    issues = 0
    with requests.Session() as session, opts.output.open("x", encoding="utf8", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["extract_utc", "publication", "search_counts", "xml_counts", "status"])
        for row in extract["rows"]:
            if not row["tenders"]:
                continue
            number = row["id"]
            if not re.fullmatch(r"[0-9]{1,9}-[0-9]{4}", number):
                raise ValueError("Invalid publication number")
            expected = sorted(row["tenders"])
            actual = []
            try:
                response = session.get(f"https://ted.europa.eu/en/notice/{number}/xml", timeout=15)
                response.raise_for_status()
                actual = counts(response.content)
                status = "match" if actual == expected else "different"
            except (requests.RequestException, ElementTree.ParseError, ValueError, TypeError):
                status = "unavailable"
            issues += status != "match"
            writer.writerow([extract["fetched"], number, expected, actual, status])
            out.flush()
            time.sleep(0.65)
    if issues:
        raise SystemExit(f"{issues} publications need review")


if __name__ == "__main__":
    main()

from datetime import date
from unittest import TestCase

from fastapi.testclient import TestClient

from procurescope.api import app, snapshot
from procurescope.brief import collect, extract, quality
from procurescope.ted import SearchPage


class Window(TestCase):
    def iter_pages(self, query, fields):
        yield SearchPage(
            1, b"{}", dict(totalNoticeCount=self.count, notices=self.records), "next", False
        )

    def test_quality_gate(self):
        item = {
            "publication-number": "123-2026",
            "publication-date": "2026-12-20",
            "place-of-performance": ["PL911", "PL912", "PLZZZ"],
            "received-submissions-type-code": ["tenders"],
            "received-submissions-type-val": ["0"],
        }
        self.records = [item]
        self.count = 1
        end = date(2026, 12, 22)
        row = collect(self, end)["rows"][0]
        self.assertEqual(row["regions"], ["PL91"])
        self.assertEqual(row["tenders"], [0])
        self.count = 2
        with self.assertRaises(ValueError):
            collect(self, end)
        self.records.append(item)
        with self.assertRaises(ValueError):
            collect(self, end)

    def test_bad_values_and_currency(self):
        item = {"publication-number": "1-2026", "publication-date": "2026-12-22"}
        for value in (True, 1.5, -0.5, None, "1e2"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                extract(
                    item
                    | {
                        "received-submissions-type-code": ["tenders"],
                        "received-submissions-type-val": [value],
                    }
                )
        for bad in [
            {"result-value-notice": "NaN"},
            {"result-value-cur-notice": "PL"},
            {"received-submissions-type-code": ["tenders"]},
            {
                "received-submissions-type-code": ["tenders"],
                "received-submissions-type-val": ["-1"],
            },
        ]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                extract(item | bad)

    def test_snapshot_and_api(self):
        client = TestClient(app)
        rows = snapshot()["rows"]
        self.assertEqual(client.get("/v1/quality").json()["quality"], quality(rows))
        self.assertEqual(client.get("/v1/notices?limit=101").status_code, 422)
        self.assertEqual(client.get("/v1/notices?region=PL00").status_code, 422)
        self.assertEqual(client.get("/v1/notices/invalid").status_code, 404)
        self.assertEqual(client.get("/v1/notices/" + rows[0]["id"]).json(), rows[0])
        self.assertEqual(
            client.get("/v1/notices?region=PL91").json()["total"],
            sum("PL91" in r["regions"] for r in rows),
        )

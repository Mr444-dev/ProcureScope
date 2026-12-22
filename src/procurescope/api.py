"""Read-only API. Each request reads one coherent, atomically replaced file."""

import json
from typing import Annotated

from fastapi import FastAPI, HTTPException, Query

from .brief import OUTPUT, REGIONS

app = FastAPI(
    title="ProcureScope",
    version="1.0",
    description="TED notices for Polish IT services. Dates are candidates for review.",
)


def snapshot():
    return json.loads(OUTPUT.read_text(encoding="utf8"))


@app.get("/v1/snapshot")
def full_extract():
    return snapshot()


@app.get("/v1/quality")
def coverage():
    return {k: v for k, v in snapshot().items() if k != "rows"}


@app.get("/v1/notices")
def notices(
    region: str | None = None,
    q: Annotated[str, Query(max_length=120)] = "",
    limit: Annotated[int, Query(ge=1, le=100)] = 25,
    offset: Annotated[int, Query(ge=0)] = 0,
):
    if region and region not in REGIONS:
        raise HTTPException(422, "Unknown Polish NUTS 2 code")
    data = snapshot()
    matches = [
        r
        for r in data["rows"]
        if (not region or region in r["regions"])
        and q.casefold() in " ".join((r["id"], r["buyer"], r["title"])).casefold()
    ]
    return dict(fetched=data["fetched"], total=len(matches), items=matches[offset : offset + limit])


@app.get("/v1/notices/{number}")
def detail(number: str):
    for row in snapshot()["rows"]:
        if row["id"] == number:
            return row
    raise HTTPException(404, "Publication not in this window")


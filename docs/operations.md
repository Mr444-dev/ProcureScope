# Operating ProcureScope

## Two paths through the same public source

```mermaid
flowchart LR
    TED[(TED Search)] -->|7 calendar days| Gate{Complete window?}
    Gate -->|yes| File[Versioned JSON]
    Gate -->|no| Fail[Failed run, previous file retained]
    File --> Edge[Portfolio Worker]
    File --> Local[FastAPI]
    Edge --> Explorer[Regional explorer]
    Packaged[Bundled copy] -->|API unavailable| Explorer
    TED -->|Airflow correction window| Bronze[MinIO raw pages]
    Bronze --> PG[(PostgreSQL)]
    PG --> DBT[dbt marts]
    DBT --> BI[Metabase]
```

The public explorer needs a portable dataset and reproducible links. It can run without a database account. The separate warehouse keeps the raw response and supports reprocessing and reporting over longer intervals. The public deployment does not operate a hosted Airflow cluster.

## What the numbers mean

| Field | Unit | Failure mode |
| --- | --- | --- |
| Notice | Publication number | Several publications can concern one procedure. The refresh rejects duplicates within the window. |
| Buyer | Distinct display label | Spelling variants or a joint buyer label can distort organization counts. |
| Region | One publication per distinct Polish NUTS 2 code in place of performance | We keep unmapped rows in the national denominator. The 17 tiles follow [Statistics Poland’s regional classification](https://stat.gov.pl/files/gfx/portalinformacyjny/en/defaultaktualnosci/3315/5/19/1/regions_of_poland_2025.pdf#page=7). A notice may belong to several tiles. |
| Result | Sum of reported notice values by currency | Corrections and overlapping procedures can double count. Values are rounded for display. Do not reconcile payments from these totals. |
| Competition | One reported count tagged `tenders` | Counts can repeat within a publication. No supplier identity, market share or unique procedure count is inferred. |
| Deadline | Earliest calendar date among tender lots, with a generic fallback | Earlier lots can close before others. Exact time and timezone still matter. Verify the source. |
| Coverage | Selected rows carrying a field divided by selected rows | A missing bid count on a contract announcement is expected. Coverage is descriptive. |

The map keeps the other regions visible while you filter. The day chart keeps the rest of the week visible. The register, field coverage, tender distribution and CSV use the intersection of selections. Run history always describes full extracts.

## Reproduce the December audit

The [frozen extract](https://github.com/Mr444-dev/ProcureScope/blob/db7b263/demo/latest.json) was fetched at 22:35:45 UTC on 22 December 2026. Save that file as `december.json` or use the following commands in a checkout with the commit available.

```sh
git show db7b263:demo/latest.json > december.json
python -m pip install requests defusedxml
python scripts/reconcile_tenders.py --input december.json --output comparison.csv
```

The script requests one XML document per publication with reported tender counts, then compares sorted counts within each publication. Sorting preserves multiplicity. For example, [871096-2026](https://ted.europa.eu/en/notice/871096-2026/xml) reports two counts, 2 and 3. The check would reject one count of 5. All 43 comparisons matched across 77 observations. See the [row report](tenders-20261222.csv). This check cannot prove which lot a count belongs to. It excludes notices without counts in the search extract. Unavailable documents are recorded separately and fail the command.

## API

Run from the repository root with Python 3.11 or newer. Keep the checkout available. The read service loads the sibling demo directory on each request.

```sh
python -m pip install -e . -r requirements-api.txt
python -m uvicorn procurescope.api:app --host 127.0.0.1 --port 8001
```

[Interactive local docs](http://127.0.0.1:8001/docs) · [OpenAPI](../demo/openapi.json) · [Public example](https://portfolio.michaelrusinek.workers.dev/api/procurescope/v1/notices?region=PL91&limit=3)

| GET path | Result |
| --- | --- |
| `/v1/quality` | Observation time, seven dates, query, raw page hashes, coverage and recent successful runs |
| `/v1/notices?region=PL91&q=bank&limit=25&offset=0` | Filtered total and page. Region is optional. Query matches the ID, buyer or title. Limit 1 to 100. Offset starts at zero. |
| `/v1/notices/{number}` | Single notice or 404 outside the rolling window |
| `/v1/snapshot` | Entire extract with metadata. Use for a consistent download across a scheduled refresh. |

The portfolio exposes the same routes under `/api/procurescope` through a read-only Cloudflare Worker. It retrieves a fixed GitHub URL. Request parameters never choose the upstream host. Invalid bounds return 422 and upstream failure returns 503. Check `fetched` when paging across a refresh. A hash identifies the original page bytes, including transient metadata. It cannot be reconstructed from normalized rows.

## Operations and failure drills

1. **Refresh.** [Scheduled workflow](https://github.com/Mr444-dev/ProcureScope/actions/workflows/refresh.yml) runs at 12:15 UTC on weekdays, with manual dispatch. The query ends on the current Warsaw date, so the final day may be incomplete. For local work run `python -m procurescope.brief`. This replaces the local rolling file after validation.
2. **Investigate.** A partial page, inconsistent total, duplicate ID, unpaired submission arrays, invalid date, or empty window stops publication. Inspect the failed job before rerunning. The dashboard lists up to 14 successful extracts. Failures remain in Actions. Data older than 96 hours gets a warning.
3. **Recover.** On upstream failure the hosted dashboard attempts the packaged copy, then the October archive. Check the displayed timestamp. If a valid but misleading extract passed, restore a reviewed revision with `git restore --source=<good-revision> -- demo/latest.json` on a clean branch, rerun checks and review the diff before publishing. Avoid force pushes.
4. **Warehouse.** The Airflow DAG retries tasks up to three times with increasing delay. Look for `pipeline_failure` and the run ID in task logs, then inspect `ingestion_runs` and rejected rows before clearing a task. A run timeout bounds stalled work. The dbt contract compares eligible keys against the upcoming report in both directions.
5. **Verify.** Run `python -m unittest discover tests`. To exercise Chromium, install Playwright, run `python -m playwright install chromium`, then `python tests/browser_smoke.py`. Pass the deployed URL to check the live service and simulated upstream failure. CI builds dbt against disposable PostgreSQL 16 with a valid, missing and contradictory date. The test loads all three records through the normalizer and PostgreSQL upsert, replays the batch unchanged, then corrects one deadline. It checks row count, first observation, source hash, change timestamp and resulting date before dbt runs. Use a disposable database only.

## Delivery boundary

The scheduled job updates only the rolling dataset. Changes to dashboard code, the bundled fallback and the Worker require a separate portfolio deployment. The October explorer, Tableau workbook and SQL notebook remain pinned to the historical comparison.

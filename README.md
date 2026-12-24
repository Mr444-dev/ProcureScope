# ProcureScope

**Python · PostgreSQL · dbt · Airflow**

**Where did a public buyer receive only one tender?** I compared search results for Polish IT procurement with the original TED notices, preserving each reported count even when several belonged to one publication.

[**Explore the dashboard ↗**](https://portfolio.michaelrusinek.workers.dev/demos/procurescope/) · [**Watch 30 s · Data review**](https://portfolio.michaelrusinek.workers.dev/media/procurescope.mp4) · [Case study](https://portfolio.michaelrusinek.workers.dev/work/procurescope/) · [Architecture](#from-public-records-to-a-report) · [Raw data](docs/tenders-20261222.csv)

[![Regional breakdown of Polish IT awards and the notice register](docs/regions.jpg)](https://portfolio.michaelrusinek.workers.dev/media/procurescope.mp4)

## How it works

<a href="docs/tenders-20261222.csv">
  <picture>
    <source media="(max-width: 700px)" srcset="docs/overview/mobile.svg">
    <img width="100%" src="docs/overview/overview.svg" alt="TED search to eForms XML to Report. Tenders reported. 16 to 22 Dec 2026 · 77 counts. One 44, Other 33.">
  </picture>
</a>

**44 of 77 counts were one.** All 43 source publications with counts matched their XML records. A publication can contain multiple results, so the chart counts observations. It cannot establish why a buyer received one tender. The dashboard refreshes independently of this dated extract.

**Read the code** · [TED client](src/procurescope/ted.py) → [XML reconciliation](scripts/reconcile_tenders.py) → [Quality API contract](demo/openapi.json)

[Regional film](docs/regions.mp4) · [Mobile film](docs/mobile-regions.mp4) · [Quality API](https://portfolio.michaelrusinek.workers.dev/api/procurescope/v1/quality) · [Runbook](docs/operations.md) · [Polski](README.pl.md)

## Audit the December extract

In the [16–22 December 2026 extract](https://github.com/Mr444-dev/ProcureScope/blob/db7b263/demo/latest.json), **44 of 77 reported tender counts were one**. Those observations came from 43 publications. Dividing 44 by all 149 notices would answer the wrong question. Contract announcements often have no results yet, and a single award notice can contain several results.

I checked the search response against the original eForms XML for all 43 publications with tender counts. **43 matched**, including repeated counts within individual notices. [Review the comparisons](docs/tenders-20261222.csv) or [repeat the audit](docs/operations.md#reproduce-the-december-audit).

**Try it.** Open **Regions & bids** and select the Warsaw capital region (PL91). Inspect a publication, then open **Data quality** to see how many selected rows actually report results. Export the selection to CSV. The live window moves every weekday, so your counts may differ.

| Question | Evidence |
| --- | --- |
| Was the extract complete? | [Pagination and integrity checks](src/procurescope/brief.py) · [Refresh runs](https://github.com/Mr444-dev/ProcureScope/actions/workflows/refresh.yml) |
| Can I use the data outside the UI? | [OpenAPI](demo/openapi.json) · [Example response](https://portfolio.michaelrusinek.workers.dev/api/procurescope/v1/notices?region=PL91&limit=3) · [FastAPI source](src/procurescope/api.py) |
| What if TED stops responding? | [Recovery procedure](docs/operations.md#operations-and-failure-drills) · [Browser checks](tests/browser_smoke.py) |
| Which deadlines make it into the report? | [dbt contract](dbt/tests/deadline_contract.sql) · [PostgreSQL CI](.github/workflows/ci.yml) |

<details><summary>Field coverage and extraction history</summary>

![Field coverage for the December extract](docs/quality.jpg)

</details>

## October archive · Why did the generic field miss 87 dates?

Select **October 2026 archive** to reproduce the following analysis. [Desktop walkthrough](docs/explorer.mp4) · [Mobile walkthrough](docs/mobile.mp4)

**Snapshot.** The public Search API returned 142 notices matching CPV 72 and a place of performance including Poland from 1 to 7 October 2026. A notice is a publication. Several publications can concern one procurement. Buyer counts use distinct normalized labels.

**[Inspect the deadline analysis](tableau/)** · [Tableau workbook](tableau/TED%20Deadline%20Coverage.twbx) · [Maven case study](https://mavenshowcase.com/project/58522) · [Run the Streamlit dashboard](https://procurescope-michael-rusinek.streamlit.app/) · [Streamlit source](streamlit/streamlit_app.py) · [Download the rows](tableau/Notices.csv) · [Rebuild the comparison](scripts/tableau_snapshot.py)

**Try it.** Switch between the two extraction rules. Limit the view to dates before publication and open the linked notice. Under the lot rule, 679055-2026 needs review. A recorded date is a candidate for inspection, not proof of an open opportunity.

**What changed.** The generic deadline field yielded four dates. Reading tender deadlines at lot level first increased coverage to 91 notices in this extract. The explorer shows the earliest available date. Award notices may have no tender deadline. Refer to the source before acting on dates.

From the repository root, run `python -m http.server 8000 --bind 127.0.0.1 --directory demo` and open [localhost:8000](http://localhost:8000/). The browser view needs no account or API key.

## Reproduce the decision in SQL

[Databricks and Jupyter notebook](databricks/TED_deadline_review.ipynb) · [Run record and data flow](databricks/)

The same SQL ran on Databricks Serverless and local SQLite. The two fields cover 4 and 91 of 142 publications. Of the 91 candidates, one precedes publication. Four dates disagree across fields. The notebook returns the individual TED links for manual review.

## Inspect a disagreement

Select **Conflicting dates** in the [October explorer](https://portfolio.michaelrusinek.workers.dev/demos/procurescope/) or Streamlit. All four publications with a generic date also have a different tender date. For [686273-2026](https://ted.europa.eu/en/notice/-/detail/686273-2026), the notice appeared on 6 October. The generic field says 10 July and the earliest tender date says 14 October. Switch the rule and enable **Before publication** to see how that changes the review queue. Check the relevant lot in TED before acting.

The 87 additional dates measure coverage. They do not establish that a tender is still accepting bids. The normalizer reads fields in declared priority order, skips unusable dates and keeps the earliest valid day within the first usable field. The dbt fact retains questionable rows with a `deadline_quality` label. The upcoming report requires a known publication day on or before the deadline. The explorer CSV preserves both candidates, the comparison and the review flag.

## From public records to a report

```mermaid
flowchart TD
    TED[TED Search API] --> Archive[Raw response and digest]
    Archive --> Normalize[Normalize fields and keys]
    Normalize --> DB[PostgreSQL]
    DB --> Models[dbt reporting tables]
    Models --> SQL[Metabase queries]
    TED --> Page[Single page extract]
    Page --> Snapshot[Same normalization rules]
    Snapshot --> Browser[Static dashboard]
    Snapshot --> Audit[Compare tender counts]
    XML[Original eForms XML] --> Audit
```


| Stage | Responsibility | Inspect |
| --- | --- | --- |
| Search | Request TED notices with an explicit date range and classification | [Client](src/procurescope/ted.py) |
| Archive | Keep the raw response and digest for later investigation | [Storage](src/procurescope/storage.py) |
| Normalize | Derive deterministic keys and extract selected fields | [Normalizer](src/procurescope/normalize.py) |
| Model | Organize reporting tables in PostgreSQL | [dbt](dbt/) |
| Report | Review buyer activity, coverage and deadlines | [Metabase queries](metabase/questions.sql) |

The static explorer uses the same Python normalizer directly on a single complete API page. The full pipeline adds MinIO, PostgreSQL, Airflow and dbt. Its Metabase questions are supplied as SQL for manual setup.

![ProcureScope data flow](docs/screenshots/procurescope-analytics-showcase.png)

## Streamlit dashboard

See [Streamlit deployment notes](streamlit/README.md) to run or publish the interactive dashboard. The entrypoint is `streamlit/streamlit_app.py`.

## Take the demo offline

Run `python scripts/offline.py ProcureScope.html` in a checkout. The command creates one HTML file with the rolling extract as it exists locally and the October archive. It needs no server, accounts or network for filtering and export. Opening an original TED notice still requires a connection.

## Rebuild the October archive

Use Python 3.11 or newer with `requests` installed. Run `python scripts/export_explorer.py` from the repository root. To work offline, pass `--archive path/to/response.json` with a saved response for the same query. The exporter rejects incomplete pages and duplicate publication numbers. A fresh response may differ from the original capture. The fingerprint identifies the raw response, including API metadata.

## Run the full pipeline

Copy `.env.example` to `.env` and set your own local credentials. Keep the two PostgreSQL connection strings and MinIO secret consistent with their service credentials.

```sh
docker compose up --build -d
docker compose ps
docker compose --profile manual run --rm ingest python -m procurescope.cli ingest --days 7
docker compose --profile manual run --rm dbt
```

Open Airflow on port 8080 to enable `procurescope_daily`. Connect Metabase on port 3000 to the internal PostgreSQL service at `postgres:5432`, database `procurescope`. See the [Polish setup guide](README.pl.md) for all settings and known limitations.

Data from [Tenders Electronic Daily](https://ted.europa.eu/), Publications Office of the European Union. The explorer includes selected fields and derived dates only. See [NOTICE](NOTICE), [TED reuse](https://docs.ted.europa.eu/ODS/latest/reuse/index.html) and [code license](LICENSE).

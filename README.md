# ProcureScope

## Why did 87 deadline dates go missing?

The generic TED field supplied dates for just **4 of 142 notices**. Reading individual lots first raised that figure to **91**. All four original dates disagreed with the lot results. An analyst can now trace each discrepancy back to the publication.

[Desktop walkthrough · 22 s](docs/explorer.mp4) · [Mobile walkthrough · 16 s](docs/mobile.mp4) · [Explorer files](demo/)

Open `demo/index.html` directly in a browser. Select **Inspect conflicting dates**, open a notice, then switch the deadline rule and export the selection. The CSV keeps both dates for review.

![The ProcureScope explorer showing 142 TED notices by publication day and buyer](docs/interactive-preview.jpg)

**[Explore 142 notices](https://portfolio.michaelrusinek.workers.dev/demos/procurescope/)** · [Case study](https://portfolio.michaelrusinek.workers.dev/work/procurescope/) · [Browser source](demo/)

**Snapshot.** The public Search API returned 142 notices matching CPV 72 and a place of performance including Poland from 1 to 7 October 2026. A notice is a publication. Several publications can concern one procurement. Buyer counts use distinct normalized labels.

**[Inspect the deadline analysis](tableau/)** · [Tableau workbook](tableau/TED%20Deadline%20Coverage.twbx) · [Maven case study](https://mavenshowcase.com/project/58522) · [Run the Streamlit dashboard](https://procurescope-michael-rusinek.streamlit.app/) · [Streamlit source](streamlit/streamlit_app.py) · [Download the rows](tableau/Notices.csv) · [Rebuild the comparison](scripts/tableau_snapshot.py)

**Try it.** Switch between the two extraction rules. Limit the view to dates before publication and open the linked notice. Under the lot rule, 679055-2026 needs review. A recorded date is a candidate for inspection, not proof of an open opportunity.

**What changed.** The generic deadline field yielded four dates. Reading tender deadlines at lot level first increased coverage to 91 notices in this extract. The explorer shows the earliest available date. Award notices may have no tender deadline. Refer to the source before acting on dates.

From the repository root, run `python -m http.server 8000 --bind 127.0.0.1 --directory demo` and open [localhost:8000](http://localhost:8000/). The browser view needs no account or API key.

## Reproduce the decision in SQL

[Databricks and Jupyter notebook](databricks/TED_deadline_review.ipynb) · [Run record and data flow](databricks/)

The same SQL ran on Databricks Serverless and local SQLite. The two fields cover 4 and 91 of 142 publications. Of the 91 candidates, one precedes publication. Four dates disagree across fields. The notebook returns the individual TED links for manual review.

## Inspect a disagreement

Select **Conflicting dates** in the [explorer](demo/) or Streamlit. All four publications with a generic date also have a different tender date. For [686273-2026](https://ted.europa.eu/en/notice/-/detail/686273-2026), the notice appeared on 6 October. The generic field says 10 July and the earliest tender date says 14 October. Switch the rule and enable **Before publication** to see how that changes the review queue. Check the relevant lot in TED before acting.

The 87 additional dates measure coverage. They do not establish that a tender is still accepting bids. The normalizer reads fields in declared priority order, skips unusable dates and keeps the earliest valid day within the first usable field. The dbt fact retains questionable rows with a `deadline_quality` label. The upcoming report requires a known publication day on or before the deadline. The explorer CSV preserves both candidates, the comparison and the review flag.

## From public records to a report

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

## Rebuild the explorer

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

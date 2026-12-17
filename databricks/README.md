# Deadline review in Spark SQL

[Open the executed notebook](TED_deadline_review.ipynb) · [Explore the notices](https://portfolio.michaelrusinek.workers.dev/demos/procurescope/) · [Inspect all 13 source columns](../tableau/Notices.csv)

Import the notebook into a Python notebook session in Databricks and choose **Run all**. With Spark available it creates a session view called `ps_ted_142`. A regular Jupyter kernel runs the same queries in SQLite. The five input fields are embedded, so the example does not need network access, credentials or a permanent catalog. Rerunning replaces the session view.

```mermaid
flowchart LR
  A[142 distinct TED publications] --> B[Validate dates and IDs]
  B --> C[Compare the two deadline fields]
  C --> D[51 missing dates]
  C --> E[1 before publication]
  C --> F[90 candidates]
  C -. independent review flag .-> G[4 disagreements]
```

On 17 December 2026 I ran the four code cells in Databricks Free Edition on serverless compute. The Spark SQL result and the local SQLite run both counted 142 distinct notices, 4 generic dates, 91 tender dates, 87 newly covered IDs, zero lost IDs and four conflicting pairs. The committed output is the local execution. The notebook starts at the frozen extract and does not exercise the upstream Airflow or dbt jobs.

The four disagreements overlap the candidate group. Adding them to the three date groups would double count records. One reviewer can use the [underlying TED notice](https://ted.europa.eu/en/notice/-/detail/686273-2026) to investigate why the two dates disagree. The sample alone cannot establish that the opportunity was still open.

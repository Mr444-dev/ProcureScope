# ProcureScope on Streamlit

**[Open the live dashboard](https://procurescope-michael-rusinek.streamlit.app/)** · [Portfolio case study](https://portfolio.michaelrusinek.workers.dev/work/procurescope/)

An interactive view of the same versioned, fixed 142-publication TED extract used by the browser and Tableau demos.

## Run locally

From the repository root:

```bash
python -m pip install -r streamlit/requirements.txt
streamlit run streamlit/streamlit_app.py
```

## Publish on Streamlit Community Cloud

1. Sign in at [share.streamlit.io](https://share.streamlit.io/) with the GitHub account that owns this repository.
2. Connect the public repository `Mr444-dev/ProcureScope`.
3. Create an app with branch `main` and entrypoint `streamlit/streamlit_app.py`.
4. The app URL can be renamed in its settings after the first deployment.

The Community Cloud app reads its pinned dependencies from `streamlit/requirements.txt` and loads the checked-in extract at `tableau/Notices.csv`. No keys or private data are required.

## What this dashboard shows

The same 142 publication numbers are compared under a generic-date rule and a lot-first rule. The dashboard adds date, type and buyer filters, flags candidate dates before publication, offers linked TED records and downloads the filtered rows.

The public sample is fixed to 1–7 October 2026, CPV prefix 72 and a place of performance including Poland. Date coverage rose from 4 to 91 publications in that extract. Candidate dates require manual review and do not establish that a procurement is currently open.

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
DATA_PATH = ROOT / "tableau" / "Notices.csv"
EXPECTED_ROWS = 142
PUBLISHED_WINDOW = "1–7 October 2026"
BLUE = "#2557F6"
INK = "#101820"

st.set_page_config(
    page_title="ProcureScope | TED deadline review",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    :root { --ink:#101820; --blue:#2557f6; }
    .block-container { max-width: 1440px; padding-top: 2rem; padding-bottom: 4rem; }
    [data-testid="stMetric"] {
      background:#f4f3ef; border:1px solid #d5d4ce; padding:16px 18px;
      border-radius:4px;
    }
    [data-testid="stMetricLabel"] p { color:#485363; font-size:0.87rem; }
    h1 { letter-spacing:-.045em; }
    .eyebrow {
      text-transform:uppercase; letter-spacing:.12em; font-size:.76rem;
      color:#2557f6; font-weight:700;
    }
    .scope {
      background:#f4f3ef; border-left:3px solid #2557f6;
      padding:12px 16px; color:#344054;
    }
    footer { visibility:hidden; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(show_spinner=False)
def load_data() -> pd.DataFrame:
    frame = pd.read_csv(DATA_PATH, parse_dates=["Published", "GenericDate", "TenderDate"])
    required = {
        "Publication", "Published", "Type", "Buyer",
        "GenericDate", "TenderDate", "Status", "Source",
    }
    missing = required.difference(frame.columns)
    if missing:
        raise ValueError(f"Dataset is missing required columns: {', '.join(sorted(missing))}")
    if frame["Publication"].duplicated().any():
        raise ValueError("The snapshot contains duplicate publication numbers.")
    if len(frame) != EXPECTED_ROWS:
        raise ValueError(f"Expected {EXPECTED_ROWS} archived publications, found {len(frame)}.")
    frame["Selected deadline"] = frame["TenderDate"].combine_first(frame["GenericDate"])
    frame["Days to deadline"] = (frame["Selected deadline"] - frame["Published"]).dt.days
    frame["Review before publication"] = frame["Days to deadline"] < 0
    return frame


try:
    records = load_data()
except (OSError, ValueError, pd.errors.ParserError) as error:
    st.error(f"Could not load the archived snapshot. {error}")
    st.stop()

st.markdown('<p class="eyebrow">DATA ENGINEERING · TED SNAPSHOT</p>', unsafe_allow_html=True)
st.title("A deadline field can hide 87 dates.")
st.markdown(
    f'<p class="scope"><strong>Scope</strong> {EXPECTED_ROWS} published TED notices · '
    f'{PUBLISHED_WINDOW} · CPV 72 · place of performance includes Poland · '
    'fixed historical extract</p>',
    unsafe_allow_html=True,
)
st.write(
    "A generic deadline field covered only four publications. I compared it with the "
    "earliest date reported on an individual tender lot, falling back to the generic "
    "field when needed. This is a review aid, not a live list of open tenders."
)

with st.sidebar:
    st.markdown("### Explore this snapshot")
    rule = st.radio(
        "Deadline extraction rule",
        ["Earliest lot date, then generic", "Generic field only"],
        help="Both views use the same 142 publication numbers.",
    )
    date_field = "Selected deadline" if rule.startswith("Earliest") else "GenericDate"
    filtered = records.copy()
    start, end = filtered["Published"].min().date(), filtered["Published"].max().date()
    publication_range = st.date_input(
        "Publication dates",
        value=(start, end),
        min_value=start,
        max_value=end,
    )
    if isinstance(publication_range, tuple) and len(publication_range) == 2:
        left, right = publication_range
        filtered = filtered[
            filtered["Published"].dt.date.between(left, right)
        ]
    notice_types = sorted(records["Type"].dropna().unique())
    selected_types = st.multiselect("Notice type", notice_types, default=notice_types)
    filtered = filtered[filtered["Type"].isin(selected_types)]
    buyer_query = st.text_input("Buyer contains", placeholder="Search a buyer name")
    if buyer_query.strip():
        filtered = filtered[
            filtered["Buyer"].str.contains(buyer_query.strip(), case=False, na=False)
        ]
    review_only = st.checkbox("Dates before publication", value=False)
    comparison = st.selectbox("Compare date fields", [
        "All publications", "Conflicting dates", "Date recovered from lots", "Both dates missing",
    ])
    generic = filtered["GenericDate"]
    lot_first = filtered["Selected deadline"]
    if comparison == "Conflicting dates":
        filtered = filtered[generic.notna() & lot_first.notna() & (generic != lot_first)]
    elif comparison == "Date recovered from lots":
        filtered = filtered[generic.isna() & lot_first.notna()]
    elif comparison == "Both dates missing":
        filtered = filtered[lot_first.isna()]
    if review_only:
        filtered = filtered[filtered[date_field] < filtered["Published"]]
    st.caption("Dates and counts describe the archived extract. TED may have changed since retrieval.")

generic_count = int(records["GenericDate"].notna().sum())
lot_count = int(records["Selected deadline"].notna().sum())
generic_share = generic_count / len(records)
lot_share = lot_count / len(records)
change = int((records["GenericDate"].notna() & records["Selected deadline"].notna() &
              (records["GenericDate"] != records["Selected deadline"])).sum())

st.subheader("Full extract before filters")
left, right = st.columns(2)
with left:
    st.metric("Publications with a generic date", f"{generic_count} / {len(records)}", f"{generic_share:.1%}")
with right:
    st.metric("With lot-first extraction", f"{lot_count} / {len(records)}", f"+{lot_count - generic_count} dates · {lot_share:.1%}")
st.caption(
    f"The selected date changes on {change} of the {generic_count} overlapping publications. "
    "The extract also contains dates that precede publication, which need manual review."
)

st.divider()
daily = (
    filtered.assign(
        **{"Has candidate date": filtered[date_field].notna().map({True: "Date found", False: "No date"})}
    )
    .groupby([filtered["Published"].dt.strftime("%d %b").rename("Publication day"),
              "Has candidate date"], observed=True)
    .size().reset_index(name="Publications")
)
buyer_counts = filtered.groupby("Buyer", dropna=False).size().nlargest(12).sort_values()

chart_col, buyer_col = st.columns([1.25, 1])
with chart_col:
    st.subheader("Date coverage by publication day")
    if not daily.empty:
        fig = px.bar(
            daily, x="Publication day", y="Publications", color="Has candidate date",
            barmode="stack", color_discrete_map={"Date found": BLUE, "No date": "#c8c9cd"},
        )
        fig.update_layout(
            height=390, margin=dict(l=4, r=4, t=16, b=4),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            legend_title_text="", xaxis_title=None, yaxis_title="Publications",
            font=dict(color=INK), hovermode="x unified",
        )
        fig.update_yaxes(gridcolor="#e8e7e2", rangemode="tozero")
        st.plotly_chart(fig, width="stretch", config={"displaylogo": False})
    else:
        st.info("No publications match these filters.")
with buyer_col:
    st.subheader("Most frequent normalized buyers")
    if not buyer_counts.empty:
        buyer_fig = px.bar(
            x=buyer_counts.values, y=buyer_counts.index, orientation="h",
            labels={"x": "Publications", "y": ""},
        )
        buyer_fig.update_traces(marker_color=BLUE)
        buyer_fig.update_layout(
            height=390, margin=dict(l=4, r=4, t=16, b=4),
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            font=dict(color=INK), xaxis_title="Publications",
        )
        buyer_fig.update_xaxes(gridcolor="#e8e7e2", rangemode="tozero")
        buyer_fig.update_yaxes(tickfont=dict(size=11))
        st.plotly_chart(buyer_fig, width="stretch", config={"displaylogo": False})

selected = filtered.copy()
selected["Candidate deadline"] = selected[date_field]
selected["Days from publication"] = (
    selected["Candidate deadline"] - selected["Published"]
).dt.days
selected = selected.sort_values(
    ["Candidate deadline", "Published", "Publication"], na_position="last"
)
exception_count = int((selected["Days from publication"] < 0).sum())

st.divider()
st.subheader("Publication-level evidence")
st.caption(
    f"{len(filtered)} of {len(records)} publications shown. "
    f"{exception_count} selected candidate date(s) in this view precede publication."
)
display_columns = [
    "Publication", "Published", "Type", "Buyer", "GenericDate", "TenderDate",
    "Candidate deadline", "Days from publication", "Source",
]
st.dataframe(
    selected[display_columns],
    hide_index=True,
    use_container_width=True,
    column_config={
        "Published": st.column_config.DateColumn("Published", format="DD MMM YYYY"),
        "GenericDate": st.column_config.DateColumn("Generic date", format="DD MMM YYYY"),
        "TenderDate": st.column_config.DateColumn("Earliest lot date", format="DD MMM YYYY"),
        "Candidate deadline": st.column_config.DateColumn("Selected candidate", format="DD MMM YYYY"),
        "Source": st.column_config.LinkColumn("TED source", display_text="Open notice ↗"),
        "Days from publication": st.column_config.NumberColumn("Days after publication", format="%d"),
    },
)
csv_data = selected[display_columns].to_csv(index=False).encode("utf-8")
st.download_button(
    "Download filtered rows as CSV",
    data=csv_data,
    file_name="procurescope-filtered-notices.csv",
    mime="text/csv",
)

with st.expander("Definitions, source and limitations"):
    st.markdown(
        """
        **Publication** means one TED notice, not one unique procurement. Several publications
        can refer to the same procurement. Buyer counts use normalized labels in this extract.

        **Candidate deadline** is the earliest supplied date at lot level with the generic
        field as fallback. It is not proof that a bidder can still submit an offer. Check the
        notice and each lot directly. A date before publication is surfaced for review.

        **Source** Tenders Electronic Daily, Publications Office of the European Union.
        This fixed extract contains 142 records for the week shown. It does not refresh
        automatically and does not provide legal or procurement advice.

        [Inspect the method and source files on GitHub](https://github.com/Mr444-dev/ProcureScope)
        · [Read the case study](https://portfolio.michaelrusinek.workers.dev/work/procurescope/)
        · [Open the Tableau workbook](https://github.com/Mr444-dev/ProcureScope/blob/main/tableau/TED%20Deadline%20Coverage.twbx)
        """
    )
st.caption("Michael Rusinek · Data engineering and analytics · Reproducible historical snapshot")

# Tender deadline coverage

[Download the Tableau workbook](TED%20Deadline%20Coverage.twbx) · [Read the Maven case study](https://mavenshowcase.com/project/58522)

Open the packaged workbook in Tableau Public Desktop. It includes a Hyper extract, so it works offline. Compare both rules on the same vertical scale and use the review indicator to isolate the one date that predates publication.

[Explore the publications](https://portfolio.michaelrusinek.workers.dev/demos/procurescope/) · [Data for the workbook](Notices.csv) · [Rebuild the CSV](../scripts/tableau_snapshot.py)

**Question.** How many publications can supply a candidate date for review? This is a fixed comparison of two TED responses with the same 142 publication numbers. The search covers 1 to 7 October 2026, CPV prefix 72 and a place of performance that includes Poland. No refresh is scheduled.

| Rule | Dated publications | Share of 142 |
| --- | ---: | ---: |
| Generic deadline only | 4 | 2.8% |
| Earliest deadline across tender lots, with a generic fallback | 91 | 64.1% |

The second rule added dates on 87 publications. On all four overlapping rows it also changed the selected date. For instance, [674672-2026](https://ted.europa.eu/en/notice/-/detail/674672-2026) moves from 25 November to 3 December. These fields answer different questions. Check the original notice before interpreting a change as a correction.

Of the 91 dates, one precedes the publication date. [679055-2026](https://ted.europa.eu/en/notice/-/detail/679055-2026) was published on 2 October with an extracted date of 4 September. Keep this row for review. The other 90 candidates still require a check of the relevant lot. The 51 undated publications include 40 award notices.

## Read the data

Each row represents one publication. Several publications may refer to a single procurement. Buyer counts use exact normalized labels. `Generic`, `WithDate` and `Review` are integer indicators. Sum each over the same publications as the denominator. Blank dates have no usable value under that rule. `Day` groups by publication date in this one week. Days without publications have no source rows.

From the repository root, run `python scripts/tableau_snapshot.py` to recreate the CSV. The generic values were transcribed from the first response (SHA-256 `2d2eece88f6bcf38e07e356cbac6dd8e8da5ae8b31e5d1a9812b9f93af66e407`). The second response fingerprint is embedded in [the explorer snapshot](../demo/snapshot.js). Recompute both sides for a new window before comparing them.

Source: Tenders Electronic Daily, Publications Office of the European Union. See [NOTICE](../NOTICE). Dates and indicators are derived. This data does not represent a list of currently open opportunities.

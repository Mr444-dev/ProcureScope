"use strict";
const $ = (id) => document.getElementById(id);

// Generic dates recorded in a separate TED response for these same 142 publication IDs.
const genericDates = {
  "674672-2026": "2026-11-25",
  "684659-2026": "2026-10-14",
  "686273-2026": "2026-07-10",
  "687343-2026": "2026-10-14",
};
const labels = {
  "cn-standard": "Standard contract",
  "can-standard": "Standard award",
  "pin-rtl": "Prior information",
  veat: "Voluntary transparency",
  "cn-social": "Social services",
  "can-modif": "Contract modification",
};
let selectedBuyer = null;
let day = 0,
  page = 0,
  rows = [];
const size = 8;
const date = (i) => (data.days ? data.days[i - 1] : "2026-10-0" + i);
const tidy = (t) =>
  t
    .toLocaleLowerCase("pl")
    .normalize("NFD")
    .replace(/\p{M}/gu, "")
    .replaceAll("ł", "l");
function node(tag, text) {
  const n = document.createElement(tag);
  n.textContent = text;
  return n;
}
let data = snapshot;
function bind() {
  $("type").length = 1;
  for (const type of new Set(data.rows.map((r) => r.kind)))
    $("type").add(new Option(labels[type] || type, type));
  $("origin").textContent =
    data.query + " · SHA256 " + (data.hashes || [data.sha256]).join(", ");
  $("period").textContent = date(1) + " to " + date(7) + " · " + sourceLabel;
  $("reset").click();
}
function show() {
  $("results").replaceChildren();
  if (!rows.length)
    $("results").append(
      node("p", "No matches. Try a different phrase or clear your filters."),
    );
  for (const r of rows.slice(page * size, (page + 1) * size)) {
    const article = node("article", "");
    const link = node("a", r.id + " ↗");
    link.href =
      "https://ted.europa.eu/en/notice/-/detail/" + encodeURIComponent(r.id);
    const left = node("div", "");
    left.append(link, node("small", r.date));
    const text = node("div", "");
    text.append(node("strong", r.buyer), node("p", r.title));
    const right = node("div", labels[r.kind] || r.kind);
    if (r.deadline) {
      const field = node(
        "small",
        (r.deadline < r.date ? "Review · " : "Candidate ") + r.deadline,
      );
      if (r.deadline < r.date) field.className = "warning";
      right.append(field);
    }
    if (r.comparison === "changed") {
      const other =
        $("rule").value === "generic"
          ? "Lot " + r.lotFirst
          : "Generic " + r.generic;
      const difference = node("small", other);
      difference.className = "warning";
      right.append(difference);
    }
    const inspect = node("button", "Inspect →");
    inspect.setAttribute("aria-label", "Inspect " + r.id);
    inspect.onclick = () => {
      $("reference").textContent = r.id + " · " + (labels[r.kind] || r.kind);
      for (const field of ["title", "buyer"]) $(field).textContent = r[field];
      $("fields").textContent = [
        "Published: " + r.date,
        "Generic field: " + (r.generic || "Missing"),
        "Lots with fallback: " + (r.lotFirst || "Missing"),
        "Selected date: " + (r.deadline || "Missing"),
        ...(data.days
          ? [
              "Regions: " + (r.regions.join(", ") || "Unmapped"),
              "Result: " +
                (r.amount != null
                  ? r.amount + " " + (r.currency || "")
                  : "Not reported"),
              "Tender counts: " + (r.tenders?.join(", ") || "Not reported"),
            ]
          : []),
      ].join("\n");
      $("reason").textContent =
        (r.review ? "Selected date precedes publication. " : "") +
        {
          changed: "The two sources disagree. Check the original lot terms.",
          added: "Only the lot rule recovered a date.",
          matched: "Both rules return the same date.",
          missing:
            "Neither rule returned a date. Check the notice type on TED.",
        }[r.comparison];
      $("source").href = link.href;
      $("detail").showModal();
      $("detail").scrollTop = 0;
    };
    article.append(left, text, right, inspect);
    $("results").append(article);
  }
  $("page").textContent = rows.length
    ? 1 +
      page * size +
      "–" +
      Math.min(rows.length, (page + 1) * size) +
      " of " +
      rows.length
    : "0 results";
  $("back").disabled = page === 0;
  $("next").disabled = (page + 1) * size >= rows.length;
  $("export").disabled = !rows.length;
}
function render() {
  const q = tidy($("search").value.trim());
  const candidates = data.rows.map((r) => {
    const generic = data === snapshot ? genericDates[r.id] || null : r.generic;
    const lotFirst = r.deadline || generic;
    const comparison = !lotFirst
      ? "missing"
      : !generic
        ? "added"
        : generic !== lotFirst
          ? "changed"
          : "matched";
    const deadline = $("rule").value === "generic" ? generic : lotFirst;
    return {
      ...r,
      generic,
      lotFirst,
      comparison,
      deadline,
      review: Boolean(deadline && deadline < r.date),
    };
  });
  const all = candidates.filter(
    (r) =>
      (!$("review").checked || r.review) &&
      (!$("comparison").value || $("comparison").value === r.comparison) &&
      (!$("type").value || r.kind === $("type").value) &&
      (selectedBuyer !== null
        ? r.buyer === selectedBuyer
        : tidy([r.id, r.buyer, r.title].join(" ")).includes(q)),
  );
  const weekly = all.filter((r) => !region || r.regions?.includes(region));
  rows = weekly.filter((r) => !day || r.date === date(day));
  rows.sort((a, b) => {
    if ($("order").value === "buyer")
      return a.buyer.localeCompare(b.buyer, "pl");
    if ($("order").value === "deadline")
      return (a.deadline || "9999").localeCompare(b.deadline || "9999");
    return b.date.localeCompare(a.date);
  });
  const dated = rows.filter((r) => r.deadline).length;
  const pct = rows.length ? Math.round((100 * dated) / rows.length) : 0;
  $("ring").replaceChildren(node("span", rows.length ? pct + "%" : "N/A"));
  $("ring").style.setProperty("--coverage", pct + "%");
  $("range").textContent = day
    ? date(day) + " · Tap again to clear"
    : "Select a day to filter";
  $("conflicts").disabled = !rows.some((r) => r.comparison === "changed");
  $("delta").textContent =
    "Generic " +
    rows.filter((r) => r.generic).length +
    "\nLot first " +
    rows.filter((r) => r.lotFirst).length +
    "\nConflicts " +
    rows.filter((r) => r.comparison === "changed").length;
  const buyers = new Map();
  for (const r of rows) buyers.set(r.buyer, (buyers.get(r.buyer) || 0) + 1);
  $("total").textContent = rows.length;
  $("buyers").textContent = buyers.size;
  $("dates").textContent = rows.filter((r) => r.deadline).length;
  $("contracts").textContent = rows.filter(
    (r) => r.kind === "cn-standard",
  ).length;
  const counts = Array.from(
    { length: 7 },
    (_, i) => weekly.filter((r) => r.date === date(i + 1)).length,
  );
  $("week").replaceChildren();
  counts.forEach((v, i) => {
    const b = node("button", "");
    b.setAttribute("aria-pressed", String(day === i + 1));
    b.setAttribute("aria-label", date(i + 1) + ", " + v + " notices");
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
    const rect = document.createElementNS(svg.namespaceURI, "rect");
    const h = (100 * v) / Math.max(...counts, 1);
    rect.setAttribute("x", "12%");
    rect.setAttribute("y", 100 - h + "%");
    rect.setAttribute("width", "76%");
    rect.setAttribute("height", h + "%");
    rect.setAttribute("rx", "4");
    svg.append(rect);
    b.append(
      node("b", v),
      svg,
      node(
        "span",
        new Date(date(i + 1))
          .toLocaleDateString("en-GB", {
            weekday: "short",
            day: "numeric",
            timeZone: "UTC",
          })
          .replace(",", ""),
      ),
    );
    b.onclick = () => {
      day = day === i + 1 ? 0 : i + 1;
      render();
      $("week").children[i].focus();
    };
    $("week").append(b);
  });
  $("top").replaceChildren();
  if (!buyers.size) $("top").append(node("p", "No matching buyers"));
  for (const [name, count] of [...buyers]
    .sort((a, b) => b[1] - a[1])
    .slice(0, 4)) {
    const b = node("button", "");
    b.title = name;
    b.style.setProperty(
      "--share",
      (100 * count) / Math.max(...buyers.values()) + "%",
    );
    b.append(node("span", name), node("b", count));
    b.onclick = () => {
      selectedBuyer = name;
      $("search").value = name;
      render();
      $("search").focus();
    };
    $("top").append(b);
  }
  insights(
    all.filter((r) => !day || r.date === date(day)),
    rows,
    data,
  );
  page = 0;
  show();
}
$("conflicts").onclick = () => {
  $("comparison").value = "changed";
  render();
  $("records").scrollIntoView();
  $("comparison").focus({ preventScroll: true });
};
for (let i = 0; i < 50; i++) {
  const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
  path.setAttribute(
    "d",
    `M 0 260 C 240 ${260 - i * 5} 280 ${-160 + i * 9} 465 ${80 + i * 3} S 640 ${-20 + i * 6} 700 ${-60 + i * 4}`,
  );
  path.setAttribute("fill", "none");
  path.setAttribute("stroke", i % 8 ? "#66d8ae" : "#dcff9a");
  path.setAttribute("stroke-width", i % 8 ? ".7" : "1.4");
  $("mesh").append(path);
}
for (const id of ["order", "rule", "comparison", "review", "type"])
  $(id).onchange = render;
$("search").oninput = () => {
  selectedBuyer = null;
  render();
};
$("reset").onclick = () => {
  region = "";
  selectedBuyer = null;
  $("search").value = $("type").value = "";
  $("review").checked = false;
  $("comparison").value = "";
  $("rule").value = "lot";
  $("order").value = "date";
  day = 0;
  render();
};
$("next").onclick = () => {
  page++;
  show();
};
$("back").onclick = () => {
  page--;
  show();
};
$("export").onclick = () => {
  const keys = [
    "id",
    "buyer",
    "title",
    "kind",
    "date",
    "generic",
    "lotFirst",
    "deadline",
    "comparison",
    "review",
    "regions",
    "amount",
    "currency",
    "tenders",
  ];
  const quote = (x) =>
    '"' +
    String(x ?? "")
      .replace(/^(?=\s*[=+@-])/, "'")
      .replaceAll('"', '""') +
    '"';
  const csv = [
    keys.join(","),
    ...rows.map((r) => keys.map((k) => quote(r[k])).join(",")),
  ].join("\r\n");
  const a = node("a", "");
  a.href = URL.createObjectURL(
    new Blob(["\uFEFF", csv], { type: "text/csv;charset=utf-8" }),
  );
  a.download = "procurescope-" + date(7) + ".csv";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
start();

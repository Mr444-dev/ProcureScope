"use strict";
const feed =
  location.hostname === "portfolio.michaelrusinek.workers.dev"
    ? "/api/procurescope/v1/snapshot"
    : "https://raw.githubusercontent.com/Mr444-dev/ProcureScope/main/demo/latest.json";
const tiles = [
  ["42", "Zachodniopomorskie", 1, 2],
  ["63", "Pomorskie", 2, 1],
  ["62", "Warmińsko-mazurskie", 4, 1],
  ["84", "Podlaskie", 5, 2],
  ["43", "Lubuskie", 1, 3],
  ["41", "Wielkopolskie", 2, 3],
  ["61", "Kujawsko-pomorskie", 3, 2],
  ["92", "Mazowiecki regionalny", 4, 2],
  ["91", "Warszawski stołeczny", 4, 3],
  ["71", "Łódzkie", 3, 3],
  ["81", "Lubelskie", 5, 3],
  ["51", "Dolnośląskie", 1, 4],
  ["52", "Opolskie", 2, 4],
  ["22", "Śląskie", 3, 4],
  ["72", "Świętokrzyskie", 4, 4],
  ["21", "Małopolskie", 4, 5],
  ["82", "Podkarpackie", 5, 5],
];
let region = "",
  sourceLabel = "",
  latest = null;

function panel(id) {
  document.querySelectorAll("[data-panel]").forEach((b) => {
    $(b.dataset.panel).hidden = b.dataset.panel !== id;
    b.setAttribute("aria-pressed", String(b.dataset.panel === id));
  });
}
async function start() {
  document
    .querySelectorAll("[data-panel]")
    .forEach((b) => (b.onclick = () => panel(b.dataset.panel)));
  $("clearRegion").onclick = () => {
    region = "";
    render();
  };
  $("dataset").onchange = () => {
    data = $("dataset").value === "archive" ? snapshot : latest;
    sourceLabel = data === snapshot ? "Historical archive" : statusText;
    document.querySelector('[data-panel="market"]').disabled =
      data === snapshot;
    panel("overview");
    bind();
  };
  let statusText = "";
  $("dataset").disabled = true;
  const sources =
    location.protocol === "file:" ? [feed] : [feed, "latest.json"];
  for (const url of sources) {
    try {
      const response = await fetch(url, {
        signal: AbortSignal.timeout(5500),
        credentials: "omit",
        cache: "no-cache",
      });
      if (!response.ok) continue;
      const value = await response.json();
      if (
        value.schema !== 1 ||
        value.days?.length !== 7 ||
        !value.rows?.length ||
        value.rows.length !== value.quality.notices ||
        !value.rows.every(
          (r) =>
            Array.isArray(r.regions) &&
            typeof r.buyer === "string" &&
            typeof r.title === "string",
        )
      )
        continue;
      latest = value;
      $("raw").href = url;
      statusText =
        (url === feed ? "TED extract" : "Bundled copy") +
        " · " +
        value.fetched.slice(0, 16).replace("T", " ") +
        " UTC";
      if (Date.now() - Date.parse(value.fetched) > 96 * 3600000)
        statusText += " · Over four days old";
      break;
    } catch {
      continue;
    }
  }
  if (!latest) {
    $("dataset").value = "archive";
    $("dataset").options[0].disabled = true;
  }
  $("dataset").disabled = false;
  $("dataset").onchange();
  if (!latest) $("period").textContent += " · Latest extract unavailable";
}
function meter(target, label, n, total) {
  const line = node("div", "");
  const track = node("progress", "");
  track.max = total || 1;
  track.value = n;
  track.setAttribute("aria-label", label);
  line.append(node("span", label), node("b", n + " / " + total), track);
  $(target).append(line);
}
function insights(base, rows, data) {
  const name = tiles.find((t) => "PL" + t[0] === region)?.[1];
  $("scope").textContent = region
    ? name + " · " + region + " · Clear with Reset"
    : "";
  $("regionNote").textContent = name || "Select a tile to filter the register";
  for (const id of ["map", "money", "distribution", "meters", "runs"])
    $(id).replaceChildren();
  const counts = tiles.map(
    ([id]) => base.filter((r) => r.regions?.includes("PL" + id)).length,
  );
  tiles.forEach(([id, label, x, y], i) => {
    const key = "PL" + id;
    const b = node("button", "");
    b.append(node("strong", counts[i]), node("span", label));
    b.append(node("em", key));
    b.setAttribute("aria-label", label + " · " + counts[i] + " notices");
    b.title = key + " · " + label;
    b.style.gridArea = y + " / " + x;
    b.className = "level" + Math.ceil((4 * counts[i]) / Math.max(...counts, 1));
    b.setAttribute("aria-pressed", String(region === key));
    b.onclick = () => {
      region = region === key ? "" : key;
      render();
      $("map").children[i].focus({ preventScroll: true });
    };
    $("map").append(b);
  });
  const totals = new Map();
  for (const r of rows) {
    if (r.amount == null || !r.currency) continue;
    const group = totals.get(r.currency) || { sum: 0, n: 0 };
    group.sum += Number(r.amount);
    group.n++;
    totals.set(r.currency, group);
  }
  for (const [currency, g] of totals) {
    $("money").append(
      node(
        "strong",
        currency +
          " " +
          g.sum.toLocaleString("en-GB", { maximumFractionDigits: 2 }),
      ),
      node("small", g.n + " notices · rounded sum, not unique spend"),
    );
  }
  if (!totals.size) $("money").textContent = "No reported values";
  const bids = rows.flatMap((r) => r.tenders || []);
  $("sample").textContent =
    bids.length +
    " observations across " +
    rows.filter((r) => r.tenders).length +
    " notices";
  for (const [label, lo, hi] of [
    ["Zero", 0, 0],
    ["One", 1, 1],
    ["Two to four", 2, 4],
    ["Five or more", 5, Infinity],
  ])
    meter(
      "distribution",
      label,
      bids.filter((v) => v >= lo && v <= hi).length,
      bids.length,
    );
  $("denominator").textContent = rows.length + " selected publications";
  const fields = [
    ["Buyer", (r) => r.buyer !== "Unspecified"],
    ["Generic deadline", (r) => r.generic],
    ["Deadline with lot rule", (r) => r.lotFirst],
  ];
  if (data.days)
    fields.push(
      ["Region", (r) => r.regions.length],
      ["Reported value", (r) => r.amount != null && r.currency],
      ["Tender count", (r) => r.tenders],
    );
  for (const [label, test] of fields)
    meter("meters", label, rows.filter(test).length, rows.length);
  $("fresh").textContent = data.days
    ? "Latest 14 successes · UTC · all notices"
    : "Historical archive · no run history";
  for (const entry of data.history || [])
    $("runs").append(
      node(
        "p",
        entry.at.slice(0, 16).replace("T", " ") +
          " · " +
          entry.notices +
          " notices · " +
          entry.mapped +
          " mapped",
      ),
    );
}

import { measurements } from "./decision-data.js";

const signed = (n, d = 4) => (n > 0 ? "+" : n < 0 ? "−" : "") + Math.abs(n).toFixed(d);
const month = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(" ");
const day = (x) => month[Number(x.slice(5, 7)) - 1] + " " + Number(x.slice(8));
function node(tag, attr = {}, value = "") {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(attr)) e.setAttribute(k, v);
  e.textContent = value;
  return e;
}
const source =
  "https://github.com/limingrui679-design/treasury-liability-matching/tree/5ef8c12aa92bdbbfa7c4d1adc1350d61c75baa12/comparisons/auction_history";
const months = month.slice(0, 11).map((label, i) => [i + 1, label + " 2026"]);
const study = {
  name: "auctions",
  tab: "calendar",
  tabs: ["calendar", "holdings", "allocate"],
  title: "Does a correction that helped through September survive the next two months?",
  cta: "Compare auctions",
  icon: '<path d="M1 18L11 15L18 7L24 11L33 4L45 8"/><path d="M1 20L11 12L18 17L24 7L33 14L45 19" stroke-dasharray="2 4"/>',
  fields: [
    ["from", "First month", months, 1],
    ["to", "Last month", months, 11],
    [
      "term",
      "Original maturity",
      [
        ["all", "All maturities"],
        ["short", "2–7 years"],
        ["long", "10–30 years"],
        ...[2, 3, 5, 7, 10, 20, 30].map((x) => [x, x + " years"]),
      ],
      "all",
    ],
    [
      "method",
      "Correction",
      [
        ["frozen", "Frozen at 2025"],
        ["rolling", "Rolling history"],
      ],
      "frozen",
    ],
  ],
  update({ from, to }, changed) {
    if (+from.value > +to.value) {
      if (changed === "from") to.value = from.value;
      else from.value = to.value;
    }
  },
  inspect({ from, to, term, method }) {
    const rows = measurements.filter(([d, , t]) => {
      const m = Number(d.slice(5, 7));
      return (
        m >= +from &&
        m <= +to &&
        (term === "all" || (term === "short" && t <= 7) || (term === "long" && t >= 10) || t === +term)
      );
    });
    const legend = "Mean absolute error per $100 face";
    const caption =
      "Lower is better. The auction-day curve is a later reference. All marks use the final coupon and historical yields.";
    if (!rows.length)
      return {
        legend,
        bars: [],
        caption,
        headline: "No issues in this window",
        note: "Only new nominal issues are included. Expand the dates or choose a different maturity.",
        csv: [],
      };
    // Store signed errors in ten-millionths of a dollar until presentation.
    const col = method === "frozen" ? 4 : 5;
    const mae = (k) => rows.reduce((s, r) => s + Math.abs(r[k]), 0) / rows.length / 1e7;
    const diff = (r) => Math.abs(r[3]) - Math.abs(r[col]);
    const hits = rows.filter((r) => diff(r) > 0).length;
    const effect = mae(3) - mae(col);
    const periods = [...new Set(rows.map((r) => r[0].slice(0, 7)))];
    const tests =
      periods.length > 1
        ? periods.map((m) => {
            const keep = rows.filter((r) => !r[0].startsWith(m));
            return keep.reduce((s, r) => s + diff(r), 0) / keep.length / 1e7;
          })
        : [];
    const variation = tests.length
      ? " Dropping one month at a time gives a reduction of " +
        signed(Math.min(...tests), 4) +
        " to " +
        signed(Math.max(...tests), 4) +
        "."
      : " Only one month has issues here.";
    const title = method === "frozen" ? "Frozen" : "Rolling";
    return {
      legend,
      series: rows.map((r) => diff(r)),
      explain:
        "Error reduction by auction date · " +
        day(rows[0][0]) +
        " to " +
        day(rows.at(-1)[0]) +
        ". Below zero means a larger error.",
      bars: [
        ["Prior curve", 3],
        [title, col],
        ["Same day", 6],
      ].map(([key, k]) => [key, mae(k), "$" + mae(k).toFixed(4)]),
      caption,
      headline: effect
        ? title +
          " correction " +
          (effect > 0 ? "cuts" : "adds") +
          " $" +
          Math.abs(effect).toFixed(4) +
          " in error."
        : "No change in average error.",
      note:
        "Closer on " +
        hits +
        " of " +
        rows.length +
        " issues. The adjustment uses four earlier auctions of the same maturity" +
        (method === "frozen" ? " through 2025." : ".") +
        variation,
      csv: [
        [
          "auction",
          "cusip",
          "years",
          "prior_error",
          "corrected_error",
          "auction_day_error",
          "reduction_in_absolute_error",
          "method",
        ],
        ...rows.map((r) => [
          ...r.slice(0, 3),
          ...[r[3], r[col], r[6], diff(r)].map((x) => (x / 1e7).toFixed(7)),
          method,
        ]),
      ],
    };
  },
};

function populate(box, card) {
  const q = new URLSearchParams(location.search);
  const linked = q.get("view") === study.name;
  const form = node("form", { "aria-label": study.title });
  form.addEventListener("submit", (e) => e.preventDefault());
  const plot = node("div", { class: "decision-plot" });
  const result = node("div", { class: "decision-result" });
  const text = node("div", { role: "status", "aria-atomic": "true" });
  const headline = node("strong");
  const note = node("p");
  const links = node("div", { class: "decision-links" });
  const more = node("details", { class: "decision-table" });
  const label = node("summary", {}, "View rows");
  const inner = node("div", {
    class: "decision-scroller",
    role: "region",
    tabindex: "0",
    "aria-label": "Table of results",
  });
  more.append(label, inner);
  const download = node("a", {}, "Export CSV");
  const link = node(
    "a",
    { target: "_blank", rel: "noopener", "aria-label": "Share view in a new tab" },
    "Share view ↗",
  );
  const files = node(
    "a",
    {
      href: source,
      target: "_blank",
      rel: "noopener",
      "aria-label": "Study files on GitHub in a new tab",
    },
    "Study files ↗",
  );
  links.append(download, link, files);
  text.append(headline, note);
  result.append(text, links);
  const fields = {};
  const values = () => Object.fromEntries(new FormData(form));
  for (const [key, label, choices, initial] of study.fields) {
    const wrap = node("label", {}, label);
    const select = node("select", { name: key });
    const options = typeof choices === "function" ? choices(values()) : choices;
    for (const [v, title] of options) select.add(new Option(title, String(v)));
    const value = linked ? q.get(key) : null;
    select.value =
      value != null && [...select.options].some((o) => o.value === value) ? value : String(initial);
    fields[key] = select;
    wrap.append(select);
    form.append(wrap);
  }
  function draw(event) {
    if (study.update) study.update(fields, event?.target?.name);
    const selection = values();
    const v = study.inspect(selection);
    const chart = node("div", { class: "decision-bars" });
    const scale = Math.max(...v.bars.map((row) => Math.abs(row[1]))) || 1;
    for (const [name, x, label] of v.bars) {
      const row = node("div", { class: "decision-row" });
      const track = node("span", {
        "aria-hidden": "true",
        class: "decision-track" + (v.symmetric ? " split" : ""),
      });
      const bar = node("i", { class: x < 0 ? "loss" : "" });
      bar.style.width = (Math.abs(x) / scale) * (v.symmetric ? 50 : 100) + "%";
      track.append(bar);
      row.append(node("span", {}, name), track, node("b", {}, label));
      chart.append(row);
    }
    plot.replaceChildren(node("strong", {}, v.legend), chart, node("small", {}, v.caption));
    if (v.series?.length) {
      const trace = node("div", { class: "decision-trace", "aria-hidden": "true" });
      const largest = Math.max(...v.series.map((x) => Math.abs(x))) || 1;
      for (const [i, value] of v.series.entries()) {
        const bar = node("i", {
          class: (value < 0 ? "loss " : value === 0 ? "tie " : "") + (i === v.active ? "active" : ""),
        });
        bar.style.height = Math.max(1, (Math.abs(value) * 25) / largest) + "px";
        trace.append(bar);
      }
      plot.append(trace, node("small", {}, v.explain));
    }
    more.hidden = !v.csv?.length;
    inner.replaceChildren();
    function fill() {
      if (!more.open || !v.csv?.length || inner.childElementCount) return;
      const table = node("table");
      const header = table.createTHead().insertRow();
      for (const text of v.csv[0])
        header.append(node("th", { scope: "col" }, text.replaceAll("_", " ")));
      const body = table.createTBody();
      for (const row of v.csv.slice(1)) {
        const tr = body.insertRow();
        for (const value of row) tr.insertCell().textContent = String(value);
      }
      inner.append(table);
    }
    more.ontoggle = fill;
    fill();
    headline.textContent = v.headline;
    note.textContent = v.note;
    const dest = new URL(location.pathname, location.origin);
    dest.search = new URLSearchParams({ view: study.name, ...selection });
    dest.hash = study.tab;
    link.href = dest.href;
    // All CSV fields come from the checked ledger or a closed list of choices.
    download.hidden = !v.csv?.length;
    if (v.csv?.length) {
      download.download = [study.name, ...Object.values(selection)].join("-") + ".csv";
      download.href =
        "data:text/csv;charset=utf-8," +
        encodeURIComponent(v.csv.map((r) => r.join(",")).join("\r\n") + "\r\n");
    } else {
      download.removeAttribute("href");
      download.removeAttribute("download");
    }
  }
  form.addEventListener("change", draw);
  box.append(form, plot, result, more);
  draw();
  if (linked) card.open = true;
}
export function showDecision(tab) {
  const host = document.getElementById("decision");
  const related = document.getElementById("follow-up");
  if (!host || !related) return;
  // Preserve the chosen settings while exploring other tabs.
  const active = study.tabs.includes(tab);
  const position = active ? document.getElementById("work") : host;
  if (related.previousElementSibling !== position) position.after(related);
  host.hidden = !active;
  if (!active || host.childElementCount) return;
  const card = node("details", { class: "decision-card" });
  const summary = node("summary");
  const glyph = node("span", { class: "decision-glyph", "aria-hidden": "true" });
  glyph.innerHTML =
    '<svg viewBox="0 0 46 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round" stroke-linecap="round">' +
    study.icon +
    "</svg>";
  summary.append(
    glyph,
    node("span", { class: "decision-question" }, study.title),
    node("span", { class: "decision-open" }, study.cta),
    node("span", { class: "decision-close" }, "Close"),
  );
  const box = node("div", { class: "decision-body" });
  card.append(summary, box);
  host.append(card);
  populate(box, card);
}

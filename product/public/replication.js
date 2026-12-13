import nextTest from "./extension.js";
// Read-only study. A link encodes only a slice and a reference row.
// Public study data is independent of any notes or live workspace inputs.
const spec = {
  title: "How much of the funding gap comes from the search?",
  answer:
    "At the largest early-payment gap, broader search recovered $47.84 of $84.67. Lot sizes and cash rounding explain the remaining $36.83. Local search cost more on all 16 early schedules.",
  metric: "Local cost above integer optimum (USD)",
  unit: "",
  digits: 2,
  method:
    "Solve five payment constraints at each of 16 starts, on time and 30 days early, with $1,000 lots and a 2.5 bp markup. Compare the original local search to all eligible Treasury issues. Audit each basket against dated payments and require a solver gap below $0.001. The first view shows the six widest early gaps to the continuous bound.",
  boundary:
    "Issue terms and historical curves are observed. Prices use fitted curves with an assumed markup. These hypothetical funding costs assume zero carry and no ticket fees.",
  source: "US Treasury auction terms and Federal Reserve nominal curves",
  sourceUrl: "https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/",
  tag: "16 start dates",
  teaser: "How much of the extra funding cost can an exact allocation recover?",
  action: "Inspect dates",
  filter: "Payment timing",
  accent: "#164b46",
  tint: "#e6eee4",
  reading:
    "Larger values mean more cost was avoidable within the model. The remaining gap reflects whole lots and rounding at the assumed prices.",
  key: "treasury",
  code: "https://github.com/limingrui679-design/treasury-liability-matching/tree/main/product/validation/replication",
  views: [
    {
      name: "Early · widest six gaps",
      rows: [
        ["2018-09-28", 47.8405, "Gap $84.67 · lot constraint $36.83"],
        ["2018-03-30", 53.1495, "Gap $72.02 · lot constraint $18.87"],
        ["2017-09-29", 32.9016, "Gap $64.71 · lot constraint $31.81"],
        ["2017-12-29", 35.9408, "Gap $61.76 · lot constraint $25.82"],
        ["2018-06-29", 24.0432, "Gap $60.38 · lot constraint $36.34"],
        ["2019-12-31", 32.0814, "Gap $53.97 · lot constraint $21.89"],
      ],
      note: "",
    },
    {
      name: "Early · 2017–2018",
      rows: [
        ["2017-03-31", 22.3597, "Gap $44.87 · lots $22.51 · 212 issues"],
        ["2017-06-30", 14.6306, "Gap $34.43 · lots $19.80 · 215 issues"],
        ["2017-09-29", 32.9016, "Gap $64.71 · lots $31.81 · 215 issues"],
        ["2017-12-29", 35.9408, "Gap $61.76 · lots $25.82 · 214 issues"],
        ["2018-03-30", 53.1495, "Gap $72.02 · lots $18.87 · 213 issues"],
        ["2018-06-29", 24.0432, "Gap $60.38 · lots $36.34 · 214 issues"],
        ["2018-09-28", 47.8405, "Gap $84.67 · lots $36.83 · 215 issues"],
        ["2018-12-31", 21.8186, "Gap $49.77 · lots $27.95 · 214 issues"],
      ],
      note: "",
    },
    {
      name: "Early · 2019–2020",
      rows: [
        ["2019-03-29", 22.6841, "Gap $43.34 · lots $20.66 · 216 issues"],
        ["2019-06-28", 13.2854, "Gap $39.47 · lots $26.18 · 212 issues"],
        ["2019-09-30", 34.8808, "Gap $50.45 · lots $15.56 · 215 issues"],
        ["2019-12-31", 32.0814, "Gap $53.97 · lots $21.89 · 211 issues"],
        ["2020-03-31", 5.0051, "Gap $11.00 · lots $5.99 · 212 issues"],
        ["2020-06-30", 4.3334, "Gap $9.32 · lots $4.98 · 215 issues"],
        ["2020-09-30", 7.1132, "Gap $10.25 · lots $3.13 · 215 issues"],
        ["2020-12-31", 5.2072, "Gap $10.74 · lots $5.53 · 213 issues"],
      ],
      note: "",
    },
    {
      name: "On time · 2017–2018",
      rows: [
        ["2017-03-31", 26.9503, "Gap $64.37 · lots $37.42 · 212 issues"],
        ["2017-06-30", 24.1392, "Gap $44.10 · lots $19.96 · 215 issues"],
        ["2017-09-29", 0.9979, "Gap $25.91 · lots $24.92 · 215 issues"],
        ["2017-12-29", 18.6913, "Gap $62.58 · lots $43.89 · 214 issues"],
        ["2018-03-30", 30.9912, "Gap $46.52 · lots $15.53 · 213 issues"],
        ["2018-06-29", 30.248, "Gap $79.67 · lots $49.43 · 214 issues"],
        ["2018-09-28", 64.311, "Gap $92.36 · lots $28.05 · 215 issues"],
        ["2018-12-31", 28.758, "Gap $59.07 · lots $30.31 · 214 issues"],
      ],
      note: "",
    },
    {
      name: "On time · 2019–2020",
      rows: [
        ["2019-03-29", 29.317, "Gap $58.21 · lots $28.89 · 216 issues"],
        ["2019-06-28", 32.1081, "Gap $58.80 · lots $26.69 · 212 issues"],
        ["2019-09-30", 33.0649, "Gap $50.07 · lots $17.01 · 215 issues"],
        ["2019-12-31", 15.7565, "Gap $38.44 · lots $22.68 · 211 issues"],
        ["2020-03-31", 7.049, "Gap $10.99 · lots $3.94 · 212 issues"],
        ["2020-06-30", 2.1107, "Gap $4.19 · lots $2.08 · 215 issues"],
        ["2020-09-30", 3.7654, "Gap $6.41 · lots $2.64 · 215 issues"],
        ["2020-12-31", 0.0, "Gap $3.18 · lots $3.18 · 213 issues"],
      ],
      note: "",
    },
  ],
};

function explorer(spec, guide, route) {
  let digits = spec.digits;
  const enc = (s) =>
    String(s).replace(
      /[&<>"']/g,
      (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c],
    );
  const num = (v, d = digits) =>
    v
      .toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d })
      .replace(/^-/, "−");
  const signed = (x) => (x > 0 ? "+" : "") + num(x) + (unit === "%" ? " pp" : unit);
  let unit = spec.unit,
    metric = spec.metric;
  const value = (v) => num(v) + unit;
  const dom = (root, q) => root.querySelector(q);
  const viewUrl = (a, b) => {
    const u = new URL(location.pathname, location.origin);
    u.searchParams.set(route, a + "." + b);
    return u;
  };
  function chart(rows, reference, width, standalone = false, slice = "") {
    const narrow = width < 600,
      left = narrow ? 9 : Math.max(182, Math.min(245, width * 0.26));
    const right = narrow ? width - 10 : width - 108;
    const W = right - left;
    const spans = rows.some((r) => r[3]);
    const values = rows.flatMap((r) => [r[1], ...(r[3] || [])]);
    const lo = Math.min(0, ...values),
      hi = Math.max(0, ...values);
    const x = (v) => left + (W * (v - lo)) / (hi - lo || 1);
    const zero = x(0);
    const stack =
      narrow && rows.some(([label, n]) => (label.length + value(n).length) * 7.7 + 25 > width);
    const step = stack ? 95 : narrow ? 78 : 59,
      header = standalone ? 115 : 0;
    const H = header + step * rows.length + 29 + (standalone ? 70 : 0);
    const ink = "#122635",
      accent = spec.accent;
    const text = (x, y, s, sz, weight = 500, anchor = "start", color = ink) =>
      `<text x="${x}" y="${y}" font-size="${sz}" font-weight="${weight}" text-anchor="${anchor}" fill="${color}">${enc(s)}</text>`;
    const line = (a, b, c, d, color, stroke = 1, dash = "") =>
      `<line x1="${a}" y1="${b}" x2="${c}" y2="${d}" stroke="${color}" stroke-width="${stroke}" stroke-dasharray="${dash}"/>`;
    const pieces = [
      `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${width} ${H}" width="${width}" height="${H}" role="img" aria-label="${enc(metric + ". " + slice + ". " + rows.map((r) => r[0] + " " + value(r[1]) + (r[3] ? " interval " + r[3].map((v) => num(v)).join(" to ") : "")).join(". "))}" font-family="Arial, sans-serif"><rect width="100%" height="100%" fill="white"/>`,
    ];
    if (standalone)
      pieces.push(
        text(12, 32, spec.title, 23, 700),
        text(12, 63, metric + "   /   " + slice, 17, 600),
        text(
          12,
          90,
          (spans ? "Whiskers show 95% intervals. " : "") +
            "Diamond marks the reference. Bars start at zero.",
          15,
        ),
      );
    rows.forEach((row, i) => {
      const [name, v, , ci] = row;
      const top = header + i * step,
        y = top + (stack ? 64 : narrow ? 47 : 29),
        at = x(v);
      const col = i === reference ? ink : accent;
      if (i === reference)
        pieces.push(
          `<rect x="0" y="${top + 2}" width="100%" height="${step - 4}" rx="6" fill="#edf3f6"/>`,
        );
      const ty = narrow ? top + 23 : y + 5;
      pieces.push(
        text(9, ty, name, narrow ? 13 : 14, i === reference ? 700 : 500),
        text(width - 9, stack ? ty + 18 : ty, value(v), narrow ? 13 : 15, 700, "end", col),
        line(left, y, right, y, "#ced9dd", 2),
        line(zero, y - 15, zero, y + 15, "#5d6c76", 1.1),
        line(zero, y, at, y, col, ci ? 7 : 11),
      );
      if (ci)
        pieces.push(
          line(x(ci[0]), y, x(ci[1]), y, ink, 1.7),
          ...ci.map((v) => line(x(v), y - 7, x(v), y + 7, ink, 1.8)),
        );
      pieces.push(
        i === reference
          ? `<path d="M${at} ${y - 8} l8 8 -8 8 -8 -8Z" stroke="white" stroke-width="1.5" fill="${col}"/>`
          : `<circle cx="${at}" cy="${y}" r="5.8" stroke="white" stroke-width="1.6" fill="${col}"/>`,
      );
    });
    const lowEnd = H - (standalone ? 70 : 0);
    const ticks = [
      [lo, left, "start"],
      [hi, right, "end"],
    ];
    if (lo < 0 && hi > 0 && Math.min(zero - left, right - zero) > 80)
      ticks.push([0, zero, "middle"]);
    for (const [v, at, a] of ticks)
      pieces.push(text(at, lowEnd - 8, num(v, v === 0 ? 0 : digits), 12, 600, a, "#485866"));
    if (standalone)
      pieces.push(text(12, lowEnd + 24, spec.source, 15), text(12, lowEnd + 49, spec.code, 14));
    return pieces.join("") + "</svg>";
  }
  function download(name, type, data) {
    const u = URL.createObjectURL(new Blob([data], { type })),
      a = document.createElement("a");
    a.href = u;
    a.download = spec.key + (route === "test" ? "-test-" : "-") + name;
    a.click();
    setTimeout(() => URL.revokeObjectURL(u), 2000);
  }
  function mount(origin, idx = 0, ref = 0) {
    if (document.querySelector("dialog[open]")) return;
    const d = document.createElement("dialog");
    d.id = "replica";
    d.dataset.studyRoute = route;
    d.setAttribute("aria-labelledby", "replica-title");
    d.style.setProperty("--rp", spec.accent);
    document.body.append(d);
    const options = (labels) =>
      labels.map((v, i) => `<option value="${i}">${enc(v)}</option>`).join("");
    const viewOptions = guide.groups.length
      ? guide.groups
          .map(
            ([label, from, to]) =>
              `<optgroup label="${enc(label)}">${spec.views
                .slice(from, to)
                .map((v, n) => `<option value="${n + from}">${enc(v.name)}</option>`)
                .join("")}</optgroup>`,
          )
          .join("")
      : options(spec.views.map((v) => v.name));
    d.innerHTML = `<div class="rp-head"><span>${enc(spec.tag)}</span><button type="button" data-rp="close" autofocus>Close <span aria-hidden="true">×</span></button></div>
 <div class="rp-body">
 <h2 id="replica-title">${enc(spec.title)}</h2><p class="rp-find">${enc(spec.answer)}</p>
 <div class="rp-jumps" role="group" aria-label="${enc(guide.label)}">
 <strong>${enc(guide.label)}</strong>
 ${guide.actions.map(([, , name], i) => `<button type="button" data-jump="${i}">${enc(name)}</button>`).join("")}</div>
 <div class="rp-tools">
 <label ${spec.views.length < 2 ? "hidden" : ""}>${enc(spec.filter)}<select data-rp="slice">${viewOptions}</select></label>
 <label>Compare against<select data-rp="ref"></select></label>
 <button data-rp="reset" type="button">Reset comparison</button>
 </div>
 <div class="rp-cue" role="status" aria-atomic="true"><strong></strong><span></span></div>
 <div class="rp-results">
 <section aria-labelledby="rp-caption"><h3 id="rp-caption">${enc(spec.metric)}</h3>
 <p class="rp-key"></p>
 <div data-rp="plot"></div><p class="rp-reading"></p><div class="rp-filings rp-links"></div></section>
 <section aria-labelledby="rp-caption2"><h3 id="rp-caption2">Difference from <span data-rp="base"></span></h3>
 <div data-rp="list"></div></section></div>
 <div class="rp-controls">
 <button type="button" data-rp="share">Copy comparison link</button>
 <button type="button" data-rp="image">Save chart (SVG)</button>
 <button type="button" data-rp="csv">Download CSV</button></div>
 <p role="status" class="rp-msg"></p>
 <div class="rp-context"><div><h3>How we tested it</h3><p>${enc(spec.method)}</p></div>
 <div><h3>Reading the result</h3><p>${enc(spec.boundary)}</p></div></div>
 <div class="rp-links"><a target="_blank" rel="noopener noreferrer" href="${enc(spec.sourceUrl)}">${enc(spec.source)} ↗</a>
 <a target="_blank" rel="noopener noreferrer" href="${enc(spec.code)}">Reproduce on GitHub ↗</a>
 <a href="${enc(new URL(route === "test" ? "extension.json" : "replication.json", import.meta.url).href)}" download="${spec.key}-results.json">Full results (JSON)</a></div></div>`;
    if (!guide.actions.length) {
      dom(d, ".rp-jumps").hidden = true;
      dom(d, ".rp-cue").hidden = true;
    }
    const el = (n) => dom(d, '[data-rp="' + n + '"]');
    const select = el("slice"),
      pick = el("ref"),
      plot = el("plot"),
      note = dom(d, ".rp-msg");
    let cur, rows;
    const draw = () => {
      if (plot.clientWidth > 0)
        plot.innerHTML = chart(rows, ref, plot.clientWidth, false, cur.name);
    };
    function describePair() {
      return [cur.name, cur.note || spec.reading];
    }
    const jumps = [...d.querySelectorAll("[data-jump]")];
    jumps.forEach(
      (b, i) =>
        (b.onclick = () => {
          const [slice, base] = guide.actions[i];
          update(slice, base);
        }),
    );
    function update(index, choice) {
      idx = index;
      cur = spec.views[idx];
      digits = cur.digits ?? spec.digits;
      rows = cur.rows;
      metric = cur.metric || spec.metric;
      unit = cur.unit ?? spec.unit;
      dom(d, "#rp-caption").textContent = metric;
      dom(d, ".rp-filings").innerHTML = (cur.filings || [])
        .map(
          ([name, url]) =>
            `<a href="${enc(url)}" target="_blank" rel="noopener noreferrer">${enc(name)} ↗</a>`,
        )
        .join(" ");

      ref = choice >= 0 && choice < rows.length ? choice : 0;
      select.value = String(idx);
      pick.innerHTML = options(rows.map((r) => r[0]));
      pick.value = String(ref);
      const [label, base] = rows[ref];
      const [headline, reading] = describePair();
      dom(d, ".rp-cue strong").textContent = headline;
      dom(d, ".rp-cue span").textContent = reading;
      jumps.forEach((b, i) => {
        const [slice, base] = guide.actions[i];
        b.setAttribute("aria-pressed", String(idx === slice && ref === base));
      });
      el("base").textContent = label;
      el("list").innerHTML = rows
        .map(
          ([name, v, hint], i) =>
            `<div class="rp-pair"><div><strong>${enc(name)}</strong><b>${i === ref ? "Reference" : enc(signed(v - base))}</b></div><span>${enc(hint)}</span></div>`,
        )
        .join("");
      dom(d, ".rp-key").textContent =
        cur.name +
        " · ◆ Reference" +
        (rows.some((r) => r[3]) ? " · Whiskers show 95% intervals" : "");
      dom(d, ".rp-reading").textContent = cur.note || spec.reading;
      note.textContent = "";
      draw();
      const u = new URL(location.href);
      u.searchParams.set(route, idx + "." + ref);
      history.replaceState(history.state, "", u);
      if (idx || ref) note.textContent = "Showing " + cur.name + " compared with " + label + ".";
    }
    function exportRows() {
      const csv = [
        [
          "Slice",
          "Measure",
          "Group",
          "Value",
          "Low 95%",
          "High 95%",
          "Reference",
          "Difference",
          "Difference unit",
          "Details",
          "Source",
        ],
        ...rows.map(([name, v, detail, ci]) => [
          cur.name,
          metric,
          name,
          v,
          ci?.[0],
          ci?.[1],
          rows[ref][0],
          +(v - rows[ref][1]).toFixed(9),
          unit === "%" ? "pp" : unit.trim(),
          detail,
          spec.sourceUrl,
        ]),
      ];
      return (
        csv
          .map((row) => row.map((v) => '"' + String(v ?? "").replaceAll('"', '""') + '"').join(","))
          .join("\r\n") + "\r\n"
      );
    }
    const prior = document.body.style.overflow;
    document.body.style.overflow = "hidden";
    d.showModal();
    update(idx, ref);
    const observer = new ResizeObserver(draw);
    observer.observe(plot);
    select.onchange = () => update(Number(select.value), ref);
    pick.onchange = () => update(idx, Number(pick.value));
    el("reset").onclick = () => {
      update(0, 0);
      note.textContent = "Original comparison restored.";
    };
    el("close").onclick = () => d.close();
    d.onclose = () => {
      observer.disconnect();
      d.remove();
      document.body.style.overflow = prior;
      const u = new URL(location.href);
      u.searchParams.delete(route);
      history.replaceState(history.state, "", u);
      if (origin?.isConnected) origin.focus({ preventScroll: true });
    };
    el("share").onclick = async () => {
      const link = viewUrl(idx, ref).href;
      try {
        await navigator.clipboard.writeText(link);
        note.textContent = "Comparison link copied. Includes only this slice and reference.";
      } catch {
        note.textContent = "Copy this link · " + link;
      }
    };
    el("csv").onclick = () => {
      download("comparison.csv", "text/csv;charset=utf-8", exportRows());
      note.textContent = "Saved the comparison and its source.";
    };
    el("image").onclick = () => {
      download(
        "comparison.svg",
        "image/svg+xml;charset=utf-8",
        chart(rows, ref, 1160, true, cur.name),
      );
      note.textContent = "Saved the chart with labels and source.";
    };
  }

  return mount;
}
const emptyGuide = { groups: [], actions: [], label: "" };
function start() {
  const host = document.querySelector("#follow-up");
  if (!host || host.childElementCount) return;
  const latest = { ...nextTest, accent: spec.accent };
  host.style.setProperty("--rp", spec.accent);
  host.style.setProperty("--rp-bg", spec.tint);
  const group = document.createElement("div");
  group.className = "checks";
  group.setAttribute("role", "region");
  group.setAttribute("aria-label", "Explore the evidence");
  const tagline = document.createElement("span");
  tagline.className = "rp-tag";
  tagline.textContent = latest.tag;
  const claim = document.createElement("span");
  claim.className = "rp-topic";
  claim.textContent = latest.teaser;
  group.append(tagline, claim);
  const actions = document.createElement("div");
  actions.className = "check-actions";
  group.append(actions);
  host.append(group);
  function link(key, route, description, config) {
    const open = explorer(description, config, route);
    const button = document.createElement("button");
    button.type = "button";
    button.dataset[key] = "open";
    button.setAttribute("aria-haspopup", "dialog");
    button.textContent = description.action;
    button.title = description.title;
    button.onclick = () => open(button);
    actions.append(button);
    return () => {
      const m = new URL(location.href).searchParams.get(route)?.match(/^(\d{1,3})\.(\d{1,3})$/);
      if (!m || !description.views[Number(m[1])]?.rows[Number(m[2])]) return false;
      open(button, Number(m[1]), Number(m[2]));
      return true;
    };
  }
  const current = link("new", "test", latest, emptyGuide);
  const earlier = link("rp", "replica", spec, emptyGuide);
  function enter() {
    if (new URL(location.href).searchParams.has("study")) return;
    if (!current()) earlier();
  }
  if (document.readyState === "complete") enter();
  else window.addEventListener("load", enter, { once: true });
}
start();

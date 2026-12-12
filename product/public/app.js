import {
  start,
  $,
  all,
  e,
  f,
  pct,
  delta,
  sum,
  clamp,
  valid,
  num,
  b,
  sel,
  inp,
  seg,
  stats,
  table,
  bar,
  svg,
  chart,
  intro,
  get,
  toast,
  download,
} from "./studio.js";

import { quote, starts, advances, amounts, source } from "./treasury.js";
const usd = (v, d = 2) => (v < 0 ? "−$" : "$") + f(Math.abs(v), d),
  bp = (v) => f(v, 5) + " bp",
  dials = (s) =>
    `<div class="dates"><div class="apart"><h2>Advance payments</h2><small>Calendar days earlier</small></div>${s.shifts.map((a, i) => seg("Year " + (i + 1) + " · " + usd(amounts[i], 0), "y" + i, a, advances)).join("")}<div class="row">${b("Original dates", "all", 0) + b("All 30 days", "all", 30)}</div></div>`;
function timeline(q) {
  const max = Math.max(
      ...q.payments.map((x) => Math.max(x.amount, x.principal + x.coupon + x.opening)),
    ),
    y = (x) => 191 - (146 * x) / max;
  return svg(
    650,
    264,
    '<path d="M12 191H640" stroke="#becac7"/>' +
      q.payments
        .map((p, i) => {
          const x = 28 + i * 126,
            total = p.principal + p.coupon + p.opening,
            a = p.principal + p.opening;
          return `<g transform="translate(${x} 0)"><title>${p.date} · due ${usd(p.amount)} · cash ${usd(total)}</title><rect x="0" y="${y(a)}" width="90" height="${Math.max(0, 191 - y(a))}" fill="#154945"/><rect x="0" y="${y(total)}" width="90" height="${Math.max(0, y(a) - y(total))}" fill="#d3a355"/><path d="M-8 ${y(p.amount)}h106" stroke="#793b2e" stroke-width="2.5"/><text y="${y(total) - 12}" x="45" text-anchor="middle">${usd(p.amount / 1000, 0)}k</text><text x="45" y="218" text-anchor="middle">${p.date.slice(0, 4)}</text><text x="45" y="246" text-anchor="middle">${new Date(p.date + "T00:00:00Z").toLocaleDateString("en-GB", { month: "short", day: "numeric", timeZone: "UTC" })}</text></g>`;
        })
        .join(""),
    "Five cash deadlines with fitted portfolio, coupons and principal",
  );
}
function book(s, q) {
  const p = q.payments[s.year - 1];
  return `<div class="layout">${dials(s)}<div class="stack"><section class="paper"><span class="eyebrow">Incremental cost · all payments</span><div class="apart"><div class="big">${usd(q.extra)}</div><strong>${bp(q.jointBp)} of liability PV</strong></div><p>The original holdings would leave a peak shortfall of <b>${usd(q.originalGap)}</b> on the revised calendar. The optimized ladder leaves <b>${usd(q.gap)}</b> unfunded.</p></section>
 <section class="panel stack"><h2>Cash available by deadline</h2>${timeline(q)}<div class="row small"><span>Green · principal and carry</span><span>Gold · coupons</span><span>Line · amount due</span></div>
 ${table(
   ["Year", "Original", "Revised", "Old shortfall", "New balance"],
   q.payments.map((x) => [
     b("Y" + x.year, "year", x.year, s.year === x.year ? "chosen" : ""),
     x.original,
     x.date,
     usd(x.originalGap),
     usd(x.balance),
   ]),
 )}
 <p>Year ${p.year} opens with ${usd(p.opening)}. Coupons of ${usd(p.coupon)} and principal of ${usd(p.principal)} fund the ${usd(p.amount, 0)} payment.</p><div class="row">${b("View holdings", "_tab", "holdings") + b("Allocate premium", "_tab", "allocate", "primary")}</div></section></div></div>
 <section class="panel stack"><h2>Timing sensitivity for year ${s.year}</h2><p>Keep the other four dates fixed. Each row prices the full portfolio at inception.</p>${table(
   ["Advance", "Deadline", "Minimum cost", "Premium", "Original shortfall"],
   advances.map((v) => {
     let a = s.shifts.slice();
     a[s.year - 1] = v;
     let r = quote(s.start, a);
     return [
       v + " days",
       r.payments[s.year - 1].date,
       usd(r.cost),
       bp(r.jointBp),
       usd(r.originalGap),
     ];
   }),
 )}</section>`;
}
function holdings(s, q) {
  const x = s.leg === "old" ? q.baseline : q,
    rows = x.receipts.filter((y) => s.year === y.year);
  return `<div class="stack"><section class="panel stack"><div class="apart"><h2>Purchased securities</h2>${seg(
    "Funding schedule",
    "leg",
    s.leg,
    [
      ["new", "Revised"],
      ["old", "Original"],
    ],
  )}</div>
 ${stats([
   ["Initial outlay", usd(x.cost)],
   ["Cash reserve", usd(x.reserve)],
   ["Treasuries", x.holdings.length, q.eligible + " eligible"],
   ["Dual gap", usd(Math.abs(x.dual - x.cost), 6)],
 ])}
 ${table(
   ["CUSIP", "Maturity", "Coupon", "Ask / $100", "Face", "Cost"],
   x.holdings.map((y) => [
     "<code>" + e(y.cusip) + "</code>",
     y.maturity,
     f(y.rate, 3) + "%",
     f(y.ask, 5),
     usd(y.face),
     usd(y.cost),
   ]),
 )}
 <small>Prices use the ${q.curveDate} fitted curve plus a 2.5 bp spread. Fractional positions are allowed. No secondary sales or reinvestment.</small></section>
 <section class="panel stack"><h2>Payments received by the fund</h2>${seg("Annual interval", "year", s.year, [1, 2, 3, 4, 5])}
 <p>${usd(sum(rows.map((x) => x.total)))} in the selected interval. Both sets of holdings use the revised deadlines for this comparison.</p>
 ${table(
   ["Receipt date", "CUSIP", "Coupon", "Principal", "Total"],
   rows.map((a) => [a.date, a.cusip, usd(a.coupon), usd(a.principal), usd(a.total)]),
 )}
 <small>Receipts on non-business days are shifted to the next business day. Each cutoff is exact even if it falls on a weekend.</small></section></div>`;
}
function allocation(s, q) {
  const p = q.payments[s.year - 1],
    m = p.marginals;
  return `<div class="stack"><div class="paper"><span class="eyebrow">Shapley decomposition · ${q.coalitions} portfolios</span><div class="big">${bp(q.jointBp)}</div><p>Moving dates separately adds up to ${bp(q.separateBp)}. Pricing all changes together changes the cost by ${usd(q.extra - q.separate)} relative to those separate quotes.</p></div>
 <section class="panel stack"><h2>Who bears the cost?</h2><p>For each payment, average the extra funding it requires over ${q.orders} possible orders of moving the selected deadlines. The shares sum to the joint premium before rounding.</p>
 ${table(
   ["Payment", "Earlier", "Alone (bp)", "Assigned (bp)", "Assigned USD"],
   q.payments.map((a) => [
     b("Y" + a.year, "year", a.year, s.year === a.year ? "chosen" : ""),
     a.days + " days",
     f(a.standaloneBp, 5),
     f(a.shareBp, 5),
     usd(a.displayShare),
   ]),
 )}
 <p>One basis point equals ${usd(q.pv / 10000)} of the original liability present value. Dollar shares are balanced to cents.</p></section>
 <section class="panel stack"><h2>Inside year ${s.year}</h2>${
   m.length
     ? `<p>Depending on which dates have already moved, this year adds between ${bp(p.minBp)} and ${bp(p.maxBp)}. Weighting each row by its number of orders gives <b>${bp(p.shareBp)}</b>.</p>
 ${table(
   ["Prior years", "Orders", "Before", "After", "Added bp"],
   m.map((z) => [z.prior.join(", ") || "None", z.orders, usd(z.before), usd(z.after), f(z.bp, 5)]),
 )}`
     : "<p>This payment was left unchanged, so it receives no share of the premium.</p>"
 }
 ${b("Change payment dates", "_tab", "calendar")}</section></div>`;
}
// Validate the complete public scenario before restoring a link.
function canRestore(s, int, object) {
  return (
    starts.includes(s.start) &&
    Array.isArray(s.shifts) &&
    s.shifts.length === 5 &&
    s.shifts.every((x) => advances.includes(x)) &&
    int(s.year, 1, 5) &&
    ["new", "old"].includes(s.leg)
  );
}
start({
  canRestore,
  brand: "Treasury Matching",
  icon: svg(
    34,
    34,
    '<path d="M2 28H32 M6 23V15 M13 23V11 M20 23V7 M27 23V3" stroke="#174943" stroke-width="3"/>',
    "Ladder",
  ),
  tabs: [
    ["calendar", "Funding calendar"],
    ["holdings", "Holdings"],
    ["allocate", "Cost allocation"],
  ],
  defaults: {
    tab: "calendar",
    start: "2018-09-28",
    shifts: [30, 30, 30, 30, 30],
    year: 3,
    leg: "new",
  },
  sources:
    '<p>Historical <a href="' +
    source.auctions +
    '">Treasury issue terms</a> and <a href="' +
    source.curves +
    '">Federal Reserve fitted curves</a> for 16 inception dates. The browser solves a long-only cash matching problem by dual simplex, checking cumulative receipts and the dual objective. The liabilities and prices are modeled. One basis point refers to the original discounted liabilities.</p><div class="row"><a href="treasury-source.json">Model inputs and checksums</a><a href="treasury-license.txt">License</a></div>',
  method:
    "Historical reconstruction with modeled liabilities. Original date and liability PV kept fixed across joint and separate quotes. Report contains full-precision and cent-balanced shares.",
  render(s) {
    let q = quote(s.start, s.shifts),
      h = s.tab === "holdings",
      a = s.tab === "allocate";
    return {
      html:
        `<div class="heading">${intro("Treasury ladder · $1 million in liabilities", h ? "Trace every coupon and maturity" : a ? "Divide the cost of earlier payments" : "What does earlier payment cost?", !h && !a ? "Move any of five payments forward. The portfolio is repriced from eligible bonds at the original purchase date." : "")}${sel("Portfolio inception", "start", s.start, starts)}</div>` +
        (h ? holdings(s, q) : a ? allocation(s, q) : book(s, q)),
      label: s.start + " · " + s.shifts.join("/"),
      metrics: {
        Inception: q.start,
        Advances: s.shifts.join(" / "),
        Year: s.year,
        "Original cost": usd(q.baseCost),
        "Revised cost": usd(q.cost),
        Premium: bp(q.jointBp),
        "Year share": bp(q.payments[s.year - 1].shareBp),
        "Shortfall avoided": usd(q.originalGap - q.gap),
      },
      report: q,
    };
  },
  act(s, k, v) {
    if (k === "all") s.shifts = Array(5).fill(+v);
    else if (/^y[0-4]$/.test(k)) {
      s.shifts[+k[1]] = +v;
      s.year = +k[1] + 1;
    } else s[k] = k === "year" ? +v : v;
  },
});

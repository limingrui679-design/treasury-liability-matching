// Inception-only dedication of nominal semiannual US Treasuries.
// The browser prices the original and all changed coalitions from their cash flows.
import data from "./treasury-data.js";

export const starts = Object.freeze(Object.keys(data.cohorts));
export const advances = Object.freeze([0, 7, 14, 30]);
export const amounts = Object.freeze([...data.amounts]);
export const source = Object.freeze({
  commit: data.pin,
  sha256: data.hashes,
  uniqueSecurities: Object.keys(data.terms).length,
  repository: "https://github.com/limingrui679-design/treasury-liability-matching/tree/" + data.pin,
  auctions: "https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/",
  curves: "https://www.federalreserve.gov/data/nominal-yield-curve.htm",
  spreadBp: 2.5,
  note: "Historical Treasury issue terms, fitted Federal Reserve yield curves and modeled semiannual receipts. Fractional long-only holdings, zero cash carry, no forced sales. Simulated liabilities and modeled prices.",
});
const dateMs = 86400000;
const day = (s) => Date.parse(s + "T00:00:00Z") / dateMs;
const shifted = (s, n) => new Date((day(s) - n) * dateMs).toISOString().slice(0, 10);
const total = (values) => values.reduce((a, b) => a + b, 0);
const required = amounts.map((_, i) => total(amounts.slice(0, i + 1)));
const clean = (x) => (Math.abs(x) < 1e-7 ? 0 : x);
const pop = (m) => m.toString(2).replaceAll("0", "").length;
const cache = new Map();
function prepare(start) {
  if (cache.has(start)) return cache.get(start);
  const { dates, keys, params, curveDate } = data.cohorts[start];
  const [a, b, c, d, s, u] = params;
  const discount = (date) => {
    const t = (day(date) - day(start)) / 365.25,
      x = t / s,
      y = t / u;
    const first = -Math.expm1(-x) / x,
      second = -Math.expm1(-y) / y;
    const zero = (a + b * first + c * (first - Math.exp(-x)) + d * (second - Math.exp(-y))) / 100;
    return Math.exp(-zero * t);
  };
  const pv = total(dates.map((v, i) => discount(v) * amounts[i]));
  const bonds = keys.map((cusip) => {
    const [rate, maturity, issue, auction, coupons] = data.terms[cusip];
    const payments = coupons
      .filter((date) => date > start)
      .map((date) => ({
        date,
        coupon: rate / 200,
        principal: date === coupons.at(-1) ? 1 : 0,
      }));
    const ask = 1.00025 * total(payments.map((p) => (p.coupon + p.principal) * discount(p.date)));
    return { cusip, rate, maturity, issue, auction, ask, payments };
  });
  const deadlines = dates.map((date) => advances.map((d) => shifted(date, d)));
  const flows = deadlines.map((list) =>
    list.map((date) =>
      bonds.map((bond) =>
        total(bond.payments.map((p) => (p.date <= date ? p.coupon + p.principal : 0))),
      ),
    ),
  );
  const market = { dates, curveDate, pv, bonds, deadlines, flows, prices: new Map() };
  cache.set(start, market);
  return market;
}

// Dual simplex. Initially -A x + slack = -cumulative obligations is dual feasible.
// The reserve costs $1 per $1 and is available at every deadline.
function solve(market, shifts) {
  const key = shifts.join(",");
  if (market.prices.has(key)) return market.prices.get(key);
  const { bonds, flows } = market,
    n = bonds.length,
    rhs = n + 6;
  const rows = shifts.map((days, i) => {
    const a = flows[i][advances.indexOf(days)],
      row = new Float64Array(rhs + 1);
    for (let j = 0; j < n; ++j) row[j] = -a[j];
    row[n] = -1;
    row[n + 1 + i] = 1;
    row[rhs] = -required[i];
    return row;
  });
  const basis = [n + 1, n + 2, n + 3, n + 4, n + 5];
  const reduced = new Float64Array(rhs + 1);
  for (let i = 0; i < n; ++i) reduced[i] = bonds[i].ask;
  reduced[n] = 1;
  let pivots = 0;
  const eliminate = (row, pivot, col) => {
    const weight = row[col];
    if (weight === 0) return;
    for (let j = 0; j <= rhs; ++j) row[j] -= weight * pivot[j];
    row[col] = 0;
  };
  while (true) {
    let i = -1;
    for (let k = 0; k < 5; ++k) {
      if (rows[k][rhs] < -1e-7 && (i < 0 || rows[k][rhs] < rows[i][rhs])) i = k;
    }
    if (i < 0) break;
    const pivot = rows[i];
    let col = -1,
      ratio = Infinity;
    for (let j = 0; j < rhs; ++j) {
      if (pivot[j] >= -1e-12) continue;
      const test = Math.max(0, reduced[j]) / -pivot[j];
      if (test < ratio) {
        ratio = test;
        col = j;
      }
    }
    if (col < 0 || ++pivots > 1000) throw new Error("Cannot certify a feasible portfolio.");
    const entry = pivot[col];
    for (let j = 0; j <= rhs; ++j) pivot[j] /= entry;
    pivot[col] = 1;
    basis[i] = col;
    for (let k = 0; k < 5; ++k) if (k !== i) eliminate(rows[k], pivot, col);
    eliminate(reduced, pivot, col);
  }
  const lots = [];
  let reserve = 0;
  for (let k = 0; k < 5; k++) {
    const j = basis[k],
      value = clean(rows[k][rhs]);
    if (j < n && value > 0) lots.push([j, value]);
    if (j === n) reserve = value;
  }
  lots.sort(([j], [k]) => j - k);
  const cost = reserve + total(lots.map(([j, face]) => bonds[j].ask * face));
  const shadow = Array.from(reduced.slice(n + 1, rhs));
  const dual = total(required.map((v, i) => shadow[i] * v));
  if (Math.abs(cost - dual) > 1e-5 || Math.min(...reduced.slice(0, rhs)) < -1e-10)
    throw new Error("Portfolio failed the dual bound.");
  for (let i = 0; i < 5; i++) {
    const a = flows[i][advances.indexOf(shifts[i])];
    if (reserve + total(lots.map(([j, face]) => a[j] * face)) < required[i] - 1e-5)
      throw new Error("Coverage check failed.");
  }
  const result = { cost, lots, reserve, dual, pivots };
  market.prices.set(key, result);
  return result;
}

function ledger(market, positions, dates) {
  const { bonds } = market;
  const { cost, reserve, lots, dual, pivots } = positions;
  const holdings = lots.map(([j, face]) => {
    const { cusip, rate, maturity, issue, auction, ask, payments } = bonds[j];
    const receipts = payments.map((p) => {
      const coupon = face * p.coupon,
        principal = face * p.principal;
      const i = dates.findIndex((d) => d >= p.date);
      return {
        cusip,
        date: p.date,
        coupon,
        principal,
        total: coupon + principal,
        year: i < 0 ? null : i + 1,
      };
    });
    return {
      cusip,
      rate,
      maturity,
      issue,
      auction,
      face,
      ask: ask * 100,
      cost: ask * face,
      receipts,
    };
  });
  const receipts = holdings
    .flatMap((v) => v.receipts)
    .sort((p, q) => p.date.localeCompare(q.date) || p.cusip.localeCompare(q.cusip));
  let available = reserve;
  const payments = dates.map((date, i) => {
    const year = i + 1,
      amount = amounts[i],
      original = market.dates[i];
    const paid = receipts.filter((r) => r.year === year);
    const coupon = total(paid.map((r) => r.coupon)),
      principal = total(paid.map((r) => r.principal));
    const opening = available;
    available = clean(available + coupon + principal - amount);
    return {
      year,
      original,
      date,
      days: day(original) - day(date),
      amount,
      opening,
      coupon,
      principal,
      balance: available,
      gap: Math.max(0, -available),
      coverage: 1 + available / required[i],
      receipts: paid,
    };
  });
  const gap = Math.max(...payments.map((p) => p.gap));
  return { cost, reserve, holdings, receipts, payments, gap, dual, pivots };
}

// Exact finite Shapley weights over the subsets preceding the changed payment.
// Separate integer display allocations preserve totals after rounding to cents or 1e-5 bp.
function balanced(values, target, factor) {
  const units = values.map((v) => Math.floor(v * factor));
  const order = values
    .map((v, i) => ({ i, f: v * factor - units[i] }))
    .sort((a, b) => b.f - a.f || a.i - b.i);
  const left = Math.round(target * factor) - total(units);
  for (let i = 0; i < left; i++) units[order[i].i]++;
  return units;
}
const factorial = [1, 1, 2, 6, 24, 120];
export function quote(start = "2018-09-28", shifts = [30, 30, 30, 30, 30]) {
  if (typeof start !== "string" || !Object.hasOwn(data.cohorts, start))
    throw new RangeError("Unknown start.");
  if (
    !Array.isArray(shifts) ||
    shifts.length !== 5 ||
    !Array.from(shifts).every((d) => advances.includes(d))
  )
    throw new RangeError("Use five advances of 0, 7, 14 or 30 calendar days.");
  const market = prepare(start),
    { pv, curveDate, deadlines, bonds } = market;
  const dates = shifts.map((d, i) => deadlines[i][advances.indexOf(d)]);
  const mask = shifts.reduce((m, d, i) => (d ? m | (1 << i) : m), 0),
    count = pop(mask),
    scale = 10000 / pv;
  const priced = [];
  for (let m = 0; m < 32; ++m) {
    if (m & ~mask) continue;
    priced[m] = solve(
      market,
      shifts.map((d, i) => (m & (1 << i) ? d : 0)),
    );
  }
  const baseline = ledger(market, priced[0], dates);
  const revised = ledger(market, priced[mask], dates);
  const baseCost = baseline.cost,
    extra = clean(revised.cost - baseCost),
    jointBp = extra * scale;
  const payments = revised.payments.map((p, i) => {
    const flag = 1 << i,
      marginals = [];
    if (mask & flag) {
      for (let m = 0; m < 32; m++) {
        if (m & flag || m & ~mask) continue;
        const k = pop(m),
          orders = factorial[k] * factorial[count - 1 - k];
        const value = clean(priced[m | flag].cost - priced[m].cost);
        const prior = [1, 2, 3, 4, 5].filter((y) => m & (1 << (y - 1)));
        marginals.push({
          mask: m,
          prior,
          orders,
          weight: orders / factorial[count],
          before: priced[m].cost,
          after: priced[m | flag].cost,
          extra: value,
          bp: value * scale,
        });
      }
    }
    const standalone = marginals[0]?.extra ?? 0;
    const share = total(marginals.map((m) => m.extra * m.weight));
    const bps = marginals.map((m) => m.bp);
    return {
      ...p,
      originalGap: baseline.payments[i].gap,
      originalBalance: baseline.payments[i].balance,
      standalone,
      standaloneBp: standalone * scale,
      share,
      shareBp: share * scale,
      minBp: bps.length ? Math.min(...bps) : 0,
      maxBp: bps.length ? Math.max(...bps) : 0,
      marginals,
    };
  });
  const separate = total(payments.map((p) => p.standalone)),
    separateBp = separate * scale;
  const allocated = total(payments.map((p) => p.share)),
    allocatedBp = total(payments.map((p) => p.shareBp));
  if (Math.abs(allocated - extra) > 1e-5 || Math.abs(allocatedBp - jointBp) > 1e-8)
    throw new Error("Shapley allocation failed to reconcile.");
  const cents = balanced(
    payments.map((p) => p.share),
    extra,
    100,
  );
  const units = balanced(
    payments.map((p) => p.shareBp),
    jointBp,
    100000,
  );
  payments.forEach((p, i) => {
    p.shareCents = cents[i];
    p.shareBpUnits = units[i];
    p.displayShare = cents[i] / 100;
    p.displayShareBp = units[i] / 100000;
  });
  return {
    start,
    shifts: [...shifts],
    pv,
    baseCost,
    curveDate,
    eligible: bonds.length,
    extra,
    jointBp,
    separate,
    separateBp,
    savings: separate - extra,
    savingsBp: separateBp - jointBp,
    allocated,
    allocatedBp,
    extraCents: Math.round(extra * 100),
    jointBpUnits: Math.round(jointBp * 100000),
    coalitions: 1 << count,
    orders: factorial[count],
    originalGap: baseline.gap,
    baseline,
    ...revised,
    payments,
  };
}

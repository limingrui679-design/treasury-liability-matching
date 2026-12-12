import "./check-comparison.mjs";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { gunzipSync } from "node:zlib";
import { amounts, quote, starts, advances, source } from "./public/treasury.js";
import data from "./public/treasury-data.js";
const root = new URL("../", import.meta.url);
const oracle = JSON.parse(
  gunzipSync(readFileSync(new URL("./scipy-reference.json.gz", import.meta.url))),
);
const csv = (p) => {
  const [head, ...rows] = readFileSync(new URL(p, root), "utf8").trim().split(/\r?\n/);
  const fields = head.split(",");
  return rows.map((row) => Object.fromEntries(row.split(",").map((v, i) => [fields[i], v])));
};
const near = (n, v, eps = 1e-6) =>
  assert.ok(Math.abs(n - v) < eps, `${n} differs from ${v} by ${Math.abs(n - v)}`);
const sum = (v) => v.reduce((s, n) => s + n, 0);
let scenarios = 0,
  receipts = 0,
  shares = 0,
  largestError = 0,
  largestGapError = 0,
  maxDifference = 0,
  positiveReserve = 0;
const cusips = new Set();
for (const start of starts) {
  const c = oracle[start];
  for (let code = 0; code < 1024; code++) {
    const shifts = [4, 3, 2, 1, 0].map((k) => advances[(code >> (2 * k)) & 3]);
    const r = quote(start, shifts),
      [cost, gap] = c.prices[code];
    near(r.pv, c.pv);
    near(r.cost, cost, 1e-5);
    near(r.dual, cost, 1e-5);
    near(r.originalGap, gap, 1e-5);
    near(r.gap, 0);
    near(r.allocated, r.extra);
    near(r.allocatedBp, r.jointBp, 1e-8);
    near(r.cost, r.reserve + sum(r.holdings.map((h) => h.cost)));
    assert.equal(r.extraCents, sum(r.payments.map((p) => p.shareCents)));
    assert.equal(r.jointBpUnits, sum(r.payments.map((p) => p.shareBpUnits)));
    assert.ok(r.reserve >= 0);
    if (r.reserve > 1e-6) positiveReserve++;
    largestError = Math.max(largestError, Math.abs(r.cost - cost));
    largestGapError = Math.max(largestGapError, Math.abs(r.originalGap - gap));
    maxDifference = Math.max(maxDifference, Math.abs(r.allocatedBp - r.jointBp));
    for (const h of r.holdings) {
      const j = data.cohorts[start].keys.indexOf(h.cusip);
      assert.ok(j >= 0 && h.face > 0 && h.issue <= start && h.auction <= start);
      cusips.add(h.cusip);
      near(h.ask, c.ask[j] * 100, 1e-10);
      near(h.cost, h.face * c.ask[j]);
      near(sum(h.receipts.map((v) => v.principal)), h.face);
      for (const v of h.receipts) {
        assert.equal(v.cusip, h.cusip);
        assert.ok(v.date > start);
        near(v.coupon, (h.face * h.rate) / 200);
        assert.equal(v.principal, v === h.receipts.at(-1) ? h.face : 0);
        near(v.total, v.coupon + v.principal);
        receipts++;
      }
    }
    for (const [i, p] of r.payments.entries()) {
      assert.equal(p.amount, amounts[i]);
      assert.equal(p.days, shifts[i]);
      assert.equal((Date.parse(p.original) - Date.parse(p.date)) / 86400000, shifts[i]);
      assert.ok(p.balance >= -1e-6 && p.gap === 0 && p.coverage >= 0.999999999);
      near(p.balance, p.opening + p.coupon + p.principal - p.amount);
      near(
        p.balance,
        r.reserve +
          sum(r.receipts.filter((x) => x.date <= p.date).map((x) => x.total)) -
          sum(amounts.slice(0, i + 1)),
      );
      near(
        p.originalBalance,
        r.baseline.reserve +
          sum(r.baseline.receipts.filter((x) => x.date <= p.date).map((x) => x.total)) -
          sum(amounts.slice(0, i + 1)),
      );
      if (p.days) {
        near(sum(p.marginals.map((m) => m.weight)), 1, 1e-12);
        near(
          p.standalone,
          c.prices[advances.indexOf(shifts[i]) * 4 ** (4 - i)][0] - c.prices[0][0],
        );
        assert.ok(p.minBp >= -1e-8 && p.shareBp >= p.minBp - 1e-8 && p.shareBp <= p.maxBp + 1e-8);
        // Check against a second implementation using *permutations* of active deadlines and SciPy prices.
        const k = shifts.map((d, j) => (d ? j : -1)).filter((j) => j >= 0);
        let count = 0,
          value = 0;
        function walk(list, idx) {
          for (const j of list) {
            const next = idx + advances.indexOf(shifts[j]) * 4 ** (4 - j);
            if (j === i) {
              const perms = [1, 1, 2, 6, 24][list.length - 1];
              value += (c.prices[next][0] - c.prices[idx][0]) * perms;
              count += perms;
            } else
              walk(
                list.filter((a) => a !== j),
                next,
              );
          }
        }
        walk(k, 0);
        assert.equal(r.orders, count);
        near(p.share, value / count, 1e-5);
      } else {
        assert.equal(p.marginals.length, 0);
        near(p.share, 0);
        near(p.standalone, 0);
      }
      shares++;
    }
    scenarios++;
  }
}
assert.equal(scenarios, 16384);
console.log({
  scenarios,
  shares,
  receipts,
  positiveReserve,
  uniqueSelected: cusips.size,
  eligibleSecurities: source.uniqueSecurities,
  largestError,
  largestGapError,
  maxDifference,
});
const paymentRows = csv("comparisons/payment-dates.csv"),
  separateRows = csv("comparisons/separate-dates.csv"),
  allocationRows = csv("showcase/decision-audit.csv");
for (const x of paymentRows) {
  const r = quote(x.inception, Array(5).fill(+x.advance_calendar_days));
  near(r.baseCost, +x.original_minimum_usd, 0.00500001);
  near(r.cost, +x.protected_minimum_usd, 0.00500001);
  near(r.originalGap, +x.original_max_cumulative_gap_usd, 0.00500001);
  near(r.jointBp, +x.extra_bp_original_liability_pv, 0.000050001);
}
for (const x of separateRows) {
  const r = quote(x.inception, Array(5).fill(+x.advance_days));
  near(r.separateBp, +x.sum_separate_bp, 0.00000501);
  near(r.jointBp, +x.jointly_funded_bp, 0.00000501);
  near(-r.savingsBp, +x.joint_minus_sum_bp, 0.00000501);
  for (const p of r.payments) near(p.standaloneBp, +x["year_" + p.year + "_bp"], 0.00000501);
}
for (const x of allocationRows) {
  const [start, step, year] = x.scenario.split(" / ");
  const r = quote(start, Array(5).fill(parseInt(step))),
    p = r.payments[parseInt(year.split(" ")[1]) - 1];
  near(r.jointBp, +x.joint_bp, 0.00000501);
  near(p.shareBp, +x.attributed_bp, 0.00000501);
  near(p.standaloneBp, +x.standalone_bp, 0.00000501);
  near(p.minBp, +x.least_marginal_bp, 0.00000501);
  near(p.maxBp, +x.greatest_marginal_bp, 0.00000501);
}
for (const bad of [[1, 0, 0, 0, 0], [30], ["7", 0, 0, 0, 0], null, [30, , , , 0]]) {
  assert.throws(() => quote(starts[0], bad), RangeError);
}
assert.throws(() => quote("2026-01-01"), RangeError);
console.log({
  matchedPortfolioRows: paymentRows.length,
  matchedSeparateRows: separateRows.length,
  matchedAllocationRows: allocationRows.length,
});

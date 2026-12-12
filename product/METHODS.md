# Treasury dedication engine

Serve only `public/` and keep the MIT license file alongside the two ES modules. No network access or server solver is required during use.

```js
import {quote, starts, advances, amounts, source} from './treasury.js'
const one = quote('2018-09-28', [0,0,30,0,0])
const mixed = quote('2018-09-28', [7,14,30,0,0])
const all = quote('2018-09-28', [30,30,30,30,30])
```

## Scenario and units

`starts` lists 16 historical inception dates. The five simulated annual liabilities total $1 million. Each may be moved earlier by 0, 7, 14 or 30 calendar days. These exact cutoffs can fall on weekends. Original dates use the final business day of the anniversary month. US federal holidays and weekends shift contractual bond receipts to the following business day under the repository convention. This historical exercise uses fitted curve prices, fractional holdings, a 2.5 bp purchase spread, zero cash carry and no sales or reinvestment.

- `pv` is the original liability present value. `baseCost` and `cost` are minimum initial dollars for the original and revised portfolios. `extra` is the difference. `separate` adds individual quotes. `savings` subtracts the joint premium from that sum and may be negative. Their basis-point measures use original PV, never the portfolio price or undiscounted liabilities. One basis point equals PV divided by 10,000.
- `baseline` replays original holdings against the changed deadlines. `originalGap` is the largest cumulative deficit in that replay. `gap` is the corresponding deficit after reoptimization. `receipts` lists cash receipts by security and adjusted date. Each `holdings` entry includes its CUSIP, issue date, auction date, nominal maturity, annual percentage coupon rate, modeled dirty purchase price per $100 face, fractional face value, cost and receipt list.
- `payments` shows original and revised dates, annual amount, interval coupons and principal, opening balance, post-payment balance, cumulative deficit and cumulative coverage ratio. The old portfolio's deficit and balance are also included. A receipt with null year falls beyond the final revised deadline and cannot fund it.
- Each changed payment has `standalone`, `share`, `standaloneBp`, `shareBp`, `minBp`, `maxBp` and `marginals`. Each marginal identifies the preceding years and the number of permutations with exactly that preceding set. `share` averages the difference in optimized cost over all orders of changing the selected dates. Unchanged payments have zero allocations.
- `allocatedBp` sums unrounded shares. Reconciliation is checked inside every call. Displaying each independently rounded share can leave a rounding difference. Integer `shareCents` adds to `extraCents` and `shareBpUnits` adds to `jointBpUnits` at 0.00001 bp resolution. `displayShare` and `displayShareBp` use these largest-remainder allocations. Use `shareBp` for direct comparisons to the published payment-level table.
- `eligible` counts available securities at inception. `curveDate` is the last available curve date. `dual` is the dual optimum in dollars and `pivots` counts optimization steps for the revised portfolio.

## Computation and verification

The payload contains historical issue terms, coupon dates, eligibility lists and six Svensson coefficients per inception. In the browser, the module discounts future cash flows, builds cumulative receipt constraints and solves the long-only cost minimization by dual simplex. Every coalition is checked for funding and duality. A cache holds previously solved scenarios during the page session.

Rebuild with `python3 build.py` using NumPy 2.1.3, SciPy 1.15.3 and pandas 2.2.3. Run `node test.mjs` using Node 22. The builder uses the pinned source at `.inputs/treasury-liability-matching`. It prices all 16,384 portfolios separately with SciPy HiGHS and stores the results outside the public directory. The browser test checks all 81,920 allocations using an independent permutation calculation, both ledgers, both rounding totals, 64 funding rows, 48 joint-versus-separate comparisons and 240 allocation rows. Mixed date advances extend the published common-shift examples and were independently checked in this build. Run `npm test` for the comparison report.

[Source revision acb46a2](https://github.com/limingrui679-design/treasury-liability-matching/tree/acb46a23abdd2cbb713f244334348dd9f317ad0f) · [Treasury terms](https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/) · [Fed curves](https://www.federalreserve.gov/data/nominal-yield-curve.htm)

# Five-year payment mandate

**Decision.** For this $1 million nominal schedule, use a dedicated coupon-and-principal portfolio and size the initial liquidity reserve using the securities and executable spread available on the purchase date. The reserve is a funding decision. A low interest-rate sensitivity alone does not establish that cash will arrive before a liability.

| At 100% of liability present value, 16 evaluation starts | Dedication | Equal-dollar ladder | Duration match |
|---|---:|---:|---:|
| Average unscheduled sale proceeds over five years | $664 | $196,206 | $444,625 |
| Average missed payments | $130 | $2,322 | $16,951 |
| Starts with any missed payment above one cent | 7 | 10 | 13 |
| Average terminal surplus | $273 | $3,375 | $2,351 |

All strategies use identical inception capital and the same sales order. A terminal surplus in one cohort cannot make another cohort's earlier payment. The equal-dollar ladder has simple holdings, while the two-bond duration match ties up more capital beyond individual due dates. At the base spread, the worst dedication shortfall was $535 on 30 June 2023 for the June 2018 start.

**How much reserve?** The minimum purchase cost required to cover every contractual payment without interest on cash or secondary sales exceeded liability present value by 2.97–19.03 basis points across the 16 historical starts. A fixed 20 bp reserve covered all 16 at a 2.5 bp half-spread. At a 25 bp half-spread, the minimum rose to 23.85–41.57 bp and the same 20 bp reserve covered none. Both ranges use information available at inception. The 20 bp choice was examined after seeing the original comparison. [Per-cohort capital test](results/reserve.csv)

**When assumptions change.** At 100% funding, increasing yields in parallel by 100 bp increased average duration-match shortfalls from $16,951 to $24,419. Taking away overnight carry raised them to $25,364. At 98% funding, dedication still missed about $20,759 on average; the funding deficit dominates the choice of portfolio. At 102% funding dedication met all payments without emergency sales in the historical scenario. [Scenario comparisons](results/summary.json)

**Price cross-check.** Across 333 actual auctions, the median absolute difference between the curve mark and observed dirty price was $0.080 per $100 face, with a 90th percentile of $0.415. For a live mandate, replace historical curve marks with current dealer quotes, actual security settlement conventions and the client's executable overnight investment before setting the reserve. [Auction reconciliation](results/auction-check.csv)

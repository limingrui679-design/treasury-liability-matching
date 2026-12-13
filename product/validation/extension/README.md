# Do different spreads reverse the early-payment premium?

The sign held in **48 of 48 paired problems**. Moving the same five payments 30 days earlier cost more at each of the 16 quarter-ends under every spread rule. When tiering kept the cross-security average ask markup at 2.5 basis points, eight premiums rose and eight fell.

| Ask assumption | Median premium | Median change vs flat, paired by date | Largest early local-to-continuous gap |
| --- | ---: | ---: | ---: |
| Uniform 2.5 bp | 14.508 bp | 0.000 bp | $84.67 |
| Tiered, 2.5 bp mean | 14.582 bp | +0.001 bp | $84.64 |
| Tiered, 10 bp mean | 15.171 bp | +0.073 bp | $89.05 |

The two median columns answer different questions. The first compares distributions, while the second keeps dates paired. September 28, 2018 retained the largest gap to the continuous lower bound. The largest **avoidable search cost** occurred on March 30, 2018 under all three assumptions. Reoptimizing instead of repricing the flat basket saved over one cent on 20 of 32 schedules under the matched mean and 28 under wider spreads.

## Quote construction and numerical audit

On each start, take the known auction terms and outstanding securities. Rank original issues within original tenor by issue date, newest first. The latest gets weight 1, the next two 1.3 and the rest 1.9. Multiply by remaining-maturity weights of 1 up to two years, 1.5 through five years and 2 thereafter. Normalize the weights over the common eligible universe to a simple mean of 2.5 bp, then multiply by four in the wide case. The implied bid and ask sit symmetrically around the curve mark. Only the ask enters a buy-and-hold funding schedule. Ranking issue recency is a proxy for liquidity. The relative weights and average spreads are hypothetical. They do not measure real dealer spreads.

Every scenario separately solves both schedules, giving **96 integer optimization problems**. Costs include $1,000 face increments, nonnegative positions, cent-rounded reserves and no ticket fee or cash yield. For each scenario the local candidate search and LP bound use the same issue-specific asks as the full solver. The premium divides the optimized cost difference by the original liability present value and scales by 10,000. The denominator stays constant across quote scenarios on a given date.

The checker reproduces all prior flat-quote costs. It requires each solver's absolute incumbent–dual gap below $0.001 and audits every saved and newly solved basket against dated payments. It also verifies that no optimized basket costs more than repricing a feasible uniform basket, and that widening every tier never reduces the optimum. [orders.csv](orders.csv) records lots and reserve cents. [results.json](results.json) separates integer constraints, avoidable search loss and the impact of reallocating under a new ask.

## Reproduce

From `product/validation/extension` in [treasury-liability-matching](https://github.com/limingrui679-design/treasury-liability-matching), install the parent requirements (tested with NumPy 2.1.3, SciPy 1.15.3 and pandas 2.2.3). Run

```sh
python3 -B experiment.py --root ../../.. --check
```

The script pins the prior integer solver by SHA-256, checks all three parent data digests, resolves every problem and compares the complete results and archived baskets. Omit `--check` to regenerate. Inputs are [US Treasury terms](https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/) and [Federal Reserve fitted nominal curves](https://www.federalreserve.gov/data/nominal-yield-curve.htm). The exercise concerns hypothetical funding requirements. It provides no investment advice.

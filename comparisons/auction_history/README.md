# Does correcting the last four auctions improve the next mark?

**The answer changes with the end date.** Through September 2026 a fixed correction reduced mean absolute error by $0.024 per $100 face. Across the next eleven issues it raised the error by $0.113. The apparent improvement disappeared when October and November were included.

| Original nominal issues | Prior curve | Frozen correction | Rolling correction | Auction-day reference |
| --- | ---: | ---: | ---: | ---: |
| January–September · 44 | 0.289 | 0.266 | 0.282 | 0.193 |
| October–November · 11 | 0.298 | 0.411 | 0.410 | 0.138 |
| January–November · 55 | **0.291** | 0.295 | 0.307 | 0.182 |

Each cell reports mean absolute error in dollars per $100 face. The first three columns use the previous observation's curve. The last column uses a later curve to diagnose the effect of pricing date.

The rolling rule won six of the last eleven comparisons. Yet its 90th percentile error reached $1.022, against $0.645 without correction. For the 43 two- through seven-year issues, closest to the funding desk's horizon, its mean penalty was $0.018 and remained positive after dropping any single month. For the full panel the sign can flip under a month deletion. The shorter maturities give the clearest reason to retain the original mark as a benchmark.

[Every CUSIP and dated correction](marks.csv) · [Errors by period and original maturity](comparison.csv) · [Independent yield calculation](quotes.csv) · [Source queries and checksums](manifest.json)

## What information enters a correction?

Start with the [238 original issues in 2022–2025](../auction_transfer/). Use the same coupon cash flows, settlement dates and fitted curve method. For each new issue, compute the signed error as model price less observed dirty price per $100. Subtract the median signed error of the previous four original issues of the same tenor.

- **Frozen** uses the last four available by year-end 2025 throughout the exercise.
- **Rolling** admits earlier 2026 auctions, excluding all awards on or after the evaluation date. Four issues represent different spans for monthly and quarterly tenors.
- **Month deletion** drops one calendar month at a time from scoring, keeping the dated corrections fixed. The ranges in the CSV measure sensitivity to which months are scored.

This is a retrospective check on mark accuracy. The final coupon is known, and historically dated curve observations may be revised. Neither the curve date nor the correction establishes an executable price before an auction. The new issues stay out of the historical liability portfolios.

## Two official feeds and a separate price calculation

1. [TreasuryDirect](https://treasurydirect.gov/auctions/auction-query/) returned 55 note and 22 bond entries. Removing 22 reopenings left 55 original issues through November. All have normal semiannual coupons. Reconstruct first coupons from contractual maturity and original term, preserving month ends.
2. [Fiscal Data](https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/) supplied 81 records for the first nine months. Apply the original exclusions and reconcile the entire 44-issue overlap across 11 fields, including price and accrual units. The feeds share a publisher. Only the first nine months have this second check.
3. Check the [Federal Reserve curve history](https://www.federalreserve.gov/data/nominal-yield-curve.htm) against all 2,499 archived rows before appending 228 observations. Use the preceding available observation and skip unavailable parameters.
4. Independently reconstruct each award from its high yield following [Treasury's pricing formulas, Appendix B](https://www.treasurydirect.gov/files/laws-and-regulations/auction-regulations-uoc/31-cfr-part-356.pdf#page=31). Discount the first coupon period using its actual remaining fraction. Deduct accrued interest quoted per $1,000 after conversion to $100 face. **All 55 clean prices match to six decimal places**, including 25 settlements with elapsed interest. Award yields enter this arithmetic check only.

## Reproduction

```sh
python -m pip install -r comparisons/requirements.txt
python -m unittest discover -s tests -p test_auction_history.py
python -m comparisons.auction_history.quotes
python -m comparisons.auction_history.audit
python -m comparisons.auction_history.sources
```

Only the final command needs a network connection. It checks the four public downloads against the normalized snapshots. A change in the historical observations stops the replay.

# How sensitive are Treasury marks to the curve date?

We checked the frozen valuation function against **238 additional nominal auctions in 2022–2025**. On the 190 two- through seven-year issues, moving from the previous observation to the auction-date curve lowered the median absolute error from $0.127 to $0.075 per $100 face value. The same change raised the median from $1.185 to $2.063 on the 16 thirty-year bonds.

| Issue term | Auctions | Prior date median | Auction date median | Auction date 90th percentile | Closer on auction date |
| --- | ---: | ---: | ---: | ---: | ---: |
| All | 238 | 0.153 | 0.103 | 0.731 | 148 |
| 2–7 years | 190 | 0.127 | 0.075 | 0.220 | 122 |
| 10–30 years | 48 | 0.715 | 0.736 | 2.374 | 26 |

Each price column measures absolute error per $100. Across all issues, the median of the **paired reductions** was $0.043. The two headline medians pool different rankings. The shorter original terms are closest to the desk's investment horizon. Longer issues serve as a stress comparison.

## Reconciliation

The [Treasury auction archive](https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/) returned 433 note and bond rows. The original screen excluded 159 reopenings, 20 inflation-linked and 16 floating-rate issues in that order. Reconcile the standard semiannual coupon, reconstruct contractual cash flows and add accrued interest per $1,000 divided by ten to the quoted price per $100. Keep settlement date and payments identical when changing the curve date. A regression test also reprices all 333 earlier auctions to within $0.0000000001 of their recorded differences.

The [Federal Reserve's historical fitted curves](https://www.federalreserve.gov/data/nominal-yield-curve.htm) exclude on-the-run and first-off-the-run notes and bonds. The final coupon is already known in both calculations. These archived estimates may be revised. A previous observation date does not establish when those parameters were published. This study isolates mark sensitivity to dating and instrument type. It cannot measure a tradable pre-auction return or dealer spread.

[Issue terms](terms.csv) · [Selection and source](manifest.json) · [Issue errors](errors.csv) · [All years and terms](cohorts.csv)

```sh
python -m pip install -r comparisons/requirements.txt
python -m unittest discover -s tests -p test_auction_transfer.py
python -m comparisons.auction_transfer.audit
python -m comparisons.auction_transfer.audit --fetch
```

The final command checks the live API against the normalized snapshot and verifies both error tables. It leaves the original investment and liability ledgers unchanged.

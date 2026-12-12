# How much does an executable lot size change the funding premium?

For a hypothetical $1 million schedule, advancing all five payments by 30 calendar days costs a median **14.371 basis points** of original liability present value with $1,000 face increments and a 2.5 bp purchase markup. The local search improves on rounding all positions down and adding cash in 15 of 16 starts. The median saving is $53.18. Under the three quote scenarios, the same base order remains cheapest among tested candidates at 12 starts.

| Face increment | Median premium at base quote | Median saving over floor plus cash | Largest excess above continuous lower bound |
| --- | ---: | ---: | ---: |
| $100 | 14.5336 bp | $8.21 | $7.28 |
| $1,000 | 14.3710 bp | $53.18 | $84.67 |
| $10,000 | 15.0298 bp | $548.73 | $705.74 |

The premium subtracts two separately optimized costs. A smaller increment can improve the original and advanced schedules by different amounts. The quoted premium can therefore move in either direction.

## Reproduce

Use Python with the repository's `requirements.txt` installed. From the directory containing this file, run the following.

```sh
python study.py --root /path/to/treasury-liability-matching --check
```

Omit `--check` to rebuild [results.json](results.json). The script verifies the uncompressed input digests in `data/coverage.json`. It uses the project's historical [Treasury auction terms](https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/), [Federal Reserve fitted yield curves](https://www.federalreserve.gov/data/nominal-yield-curve.htm), calendar and portfolio eligibility filters. These retrospective curve marks can be revised. The study uses zero carry and no emergency sales. Realized overnight rates never enter the optimization.

## How to interpret the bounds

Use quarter-end starts from 2017 through 2020. Compare the original dates with moving all five dates 30 calendar days earlier. Each scenario uses one purchase markup and a fee for each distinct bond purchased. The three pairs are 2.5 bp and $0, 10 bp and $15, and 25 bp and $25, in that order throughout the JSON. Fees, lot sizes and markups are illustrative. The quoted amounts are modeled inception costs and omit live liquidity and settlement uncertainty.

For each schedule, solve the full continuous market with each markup, excluding fixed fees. This gives a lower bound on the feasible integer cost. For the active bonds of each solution, search every combination from one lot below the floor to two lots above it, clipped at zero. Pool the three neighborhoods and include cash alone. For every order, reserve the largest positive cumulative payment gap, rounded up to a cent. Every tested order must fund all five dates.

Report the cheapest candidate under each quote, its excess over the lower bound and its saving against flooring the matching continuous order and filling the gap with cash. A stable order is within half a cent of the best candidate under every quote. The compromise order minimizes the largest dollar premium over the quote-specific candidate minima. The reported holdings and reserve are for that single order at the advanced dates. Quote regret and stability refer to the shared candidate set.

The dollar gap bounds excess cost for a single advanced schedule. It cannot certify global integer optimality or the exact difference between two integer optima. These portfolio scenarios measure implementation sensitivity and provide no investment recommendation.

### Inspect the published figures

[Open the interactive study](https://treasury-matching.limingrui2.chatgpt.site/?study=base-quote). The target control changes the decision threshold on a fixed comparison. The values in the table and downloaded chart use the same rows. From this directory, run `python3 figures.py --check` to compare computed results with the published panels. Run `node cover.mjs preview.png` with Chrome installed after installing the product’s pinned Playwright dependency to render the social preview. The readout uses the same numeric data as the study. The main experiment retains its own settings when the study closes.

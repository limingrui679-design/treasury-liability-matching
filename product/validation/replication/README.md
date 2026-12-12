# What did local search leave on the table?

On 28 September 2018, the earlier-deadline portfolio was $84.67 above the continuous lower bound. The integer optimizer saved **$47.84** over the local search. The remaining **$36.83** is the price of imposing $1,000 lot sizes and rounding cash to cents within this model. Treating the entire difference as a lot premium would more than double it.

In all 16 quarter-end replays the global search reduced the local early-schedule cost, with a median saving of $22.52. Yet the median premium for paying early **rose** from 14.371 to 14.508 basis points of original liability present value. Each premium subtracts two costs. Reoptimizing can reduce the cost of the original schedule by more.

## How the comparison works

Start at each quarter-end in 2017–2020. Pay five amounts totaling $1 million on their original annual dates, then separately solve for the same amounts 30 calendar days earlier. Use each start's full eligible issue list, curve-based prices plus 2.5 bp, no short sales, no ticket fees and zero interest on carried cash. All 32 instances use the existing local-search candidate generator and a continuous lower bound. A separate full-universe mixed-integer program enforces the five cumulative funding constraints.

* Every coupon and principal payment on a $1,000 lot lies on a $0.625 grid. The code checks this directly. A deficit of two ticks costs $1.25 in reserve cash. A final odd tick requires $0.63. That extra half cent cannot close a full tick of any other deficit.
* A lot's reduced cost in the relaxation times its count cannot exceed the gap between the local basket and the continuous optimum in any improving solution. This bounds the integer search while retaining nearly zero reduced costs.
* Each deadline gets an integer count of matured principal lots. The solver can branch on their total rather than infer it across hundreds of security weights. The remaining rows track coupons, cash and slack in ticks. Substitution recovers the original cash-flow constraints.
* The checker requires solver success and an absolute incumbent–dual gap under **$0.001**. It walks the dated payments again for each new and saved basket, checking coverage, cent-minimal reserves and independently calculated cost. Solver optimality is numerical to this tolerance. [orders.csv](orders.csv) gives each issue's lot count and a separate reserve row in cents. Alternative tied baskets are allowed.

## Reproduce

Install the parent repository's requirements, including SciPy 1.15.3 and NumPy 2.1.3. Run from this directory.

```sh
python3 -B experiment.py --root /path/to/treasury-liability-matching --check
```

This rebuilds all 32 optimizations and compares [results.json](results.json). Without `--check`, the script writes the results and baskets. Input fingerprints in the script pin [US Treasury issue terms](https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/), [Federal Reserve fitted yield curves](https://www.federalreserve.gov/data/nominal-yield-curve.htm) and the parent market loader's [overnight series](https://fred.stlouisfed.org/series/DFF). The latter supplies no return in this study. The assumed quote spread and hypothetical payment schedule support a numerical research comparison. Real trading costs and fill availability remain unobserved. This study provides no investment advice.

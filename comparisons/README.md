# Reference comparison

QuantLib independently generates semiannual nominal coupon dates and adjusts them with the Federal Reserve banking calendar. The primary study uses its previously specified U.S. federal-holiday calendar. Both computations use the 847 observed Treasury issue terms.

[Measured comparison](results.csv) · [Implementation](benchmark.py) · [900 matched replays](calendar-sensitivity.csv) · [Calendar sensitivity](calendar_sensitivity.py)

## Result

Coupon amounts agree on all 10,992 payments. Dates agree on 10,946. All 46 differences are December 31 Fridays preceding a Saturday New Year’s Day (2010, 2021 or 2027). QuantLib credits those payments on Friday, the study calendar on Monday.

A second replay moves only the bond receipt dates and holds the liability mandates fixed. Across 900 identical portfolio settings, the largest absolute changes are $84.84 in emergency sales and $46.68 in unpaid liabilities. The calendar-sensitivity ledger makes those differences inspectable for every start and policy.

## Reproduce

The reference uses QuantLib 1.44. The result is a comparison of explicit calendar conventions. Each coupon amount uses the same nominal fixed Treasury schedule.

Install the reference environment with `python -m pip install -r comparisons/requirements.txt`. From the repository root, run `python -m comparisons.check`. The command recomputes every row of the public comparison.

Run `python -m comparisons.calendar_sensitivity --check` in the reference environment to verify 900 mandates and 2,700 changes without overwriting the published CSV. The original and Federal Reserve calendars share the same liability dates and portfolio keys. The check rejects missing or repeated keys, nonfinite amounts and a change outside its published rounding interval. It compares each unrounded delta with the six-decimal value, allowing half of the last displayed unit plus USD 0.000000001 for floating-point subtraction.

For example, the 2016-06-30 design portfolio with the duration policy, parallel rate increase and full funding produced an ending surplus change of approximately −0.657623500016 in one replay. The saved figure is −0.657623. Subtracting unrounded balances places the result within USD 0.000000000016 of the rounding boundary. Comparing formatted text would flag the final digit and signed zeros. A shift of a full displayed unit in an unrounded result still fails. To regenerate the CSV deliberately, omit `--check`.

[Upstream project](https://github.com/lballabio/QuantLib) · [Upstream source snapshot inspected](https://github.com/lballabio/QuantLib/tree/cead61b36a3ed9c9d123a65bca4f11298bdb82ce)

### What does a month of payment-date protection cost?

Rebuild the [published results](payment-dates.csv) from the repository root.

```sh
python -m comparisons.payment_dates
```

The payment-date study now takes its opening curve and contractual security schedules directly from an inception-only portfolio. It never requests a later yield curve or overnight accrual. Each of 16 cohorts requires four linear programs, one per date assumption. The 64 solutions reproduce the original table to its published precision.

<h1 align="center">Treasury Liability Matching</h1>

<p align="center"><a href="https://limingrui679-design.github.io/treasury-liability-matching/"><strong>Open the results explorer</strong></a> · <a href="comparisons/README.md">Reference comparison</a> · <a href=".github/workflows/verify.yml">Verification</a></p>

A client has five fixed annual cash needs. An asset manager can buy a bond ladder, match duration, or purchase coupons and principal that fall due before each payment. This project compares those choices on identical inception budgets using U.S. Treasury security terms, Federal Reserve staff yield curves and historical overnight rates.

[Investment committee brief](COMMITTEE.md) · [Source and valuation conventions](data/README.md) · [Registered mandate](PROTOCOL.md) · [Payment and trade records](results)

![Sale proceeds and payment shortfalls at three starting funding ratios](results/funding.png)

At 100% of liability present value, cash-flow dedication required $664 of emergency sales per cohort on average, compared with $196,206 for a ladder and $444,625 for duration matching. A 20 basis-point reserve covered all 16 evaluation starts at the base spread and none at the wider spread.

## What does a month of payment-date protection cost?

For each of 16 historical inception dates, the model advances all five payments on the $1 million liability schedule by 7, 14 or 30 calendar days. It re-solves the minimum-cost long-only cash-flow hedge using the original investment universe, historical curve marks and 2.5-basis-point purchase spread. The comparison holds the original liability present value fixed as the denominator and counts contractual cash received by each cutoff.

Funding a 30-day advance cost a median 14.52 additional basis points of original liability present value across the 16 modeled mandates (range 3.96–29.41). The output separately reports the cumulative funding gap if the original positions are held unchanged. [All 64 date scenarios](comparisons/payment-dates.csv) · [Funding calculation](comparisons/payment_dates.py)

## Reproduce the comparison

```sh
python -m pip install -r requirements.txt
make verify
make reproduce
```

The evaluation covers 16 quarterly investment dates from 2017 through 2020, each followed for five years. Four earlier design dates are recorded separately. Real securities are screened on issue and auction dates before any holdings are selected. The client, fractional trades, bid–ask spreads, liabilities and outcomes are modelled. Curve marks use the Fed's historical staff estimates. [Treasury auction source](https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/) · [Federal Reserve yield curve](https://www.federalreserve.gov/data/nominal-yield-curve.htm) · [Effective Federal Funds Rate](https://fred.stlouisfed.org/series/DFF)

The stock-and-flow ledger reconciles the initial capital, coupon and principal receipts, overnight carry, emergency sales, transaction costs and residual positions for each strategy. A separate diagnostic compares fitted prices with Treasury's auction records. [Independent verification](QUALITY.md)

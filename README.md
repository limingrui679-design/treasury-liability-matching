# Treasury Liability Matching

**[Live Demo · Funding calendar](https://treasury-matching.limingrui2.chatgpt.site/#calendar)**  ·  [Source](product/public/)  ·  [Architecture & walkthrough](product/README.md)  ·  [Test runs](https://github.com/limingrui679-design/treasury-liability-matching/actions/workflows/product.yml)

Move payments earlier, inspect the bonds needed to cover each date and divide the incremental cost across payments.

[Move the last auction month](https://treasury-matching.limingrui2.chatgpt.site/?view=auctions#calendar). A frozen correction helps through September 2026. Adding the eleven original issues from October and November reverses the comparison.

<details>
<summary>Preview on desktop and mobile</summary>

[![Treasury Liability Matching · Funding calendar on desktop](product/screens/desktop.png)](https://treasury-matching.limingrui2.chatgpt.site/#calendar)

[Mobile view](product/screens/mobile.png) · [Reproduce these results](product/README.md#verification)

</details>

Price the cash required for a client’s five annual payments. The study builds real Treasury coupon schedules at 16 historical inception dates, then compares dedication, ladder and duration strategies against the same modelled liability.

[Price a payment schedule](https://limingrui679-design.github.io/treasury-liability-matching/) · [Investment committee brief](COMMITTEE.md) · [Funding strategy comparison](https://limingrui679-design.github.io/treasury-liability-matching/previous/)

![Standalone and jointly funded earlier Treasury cash flows](showcase/comparison.png)

## One earlier deadline or five?

At the 28 September 2018 start, bringing year three forward by 30 days cost 6.53 basis points of original liability present value. Pricing all five changes separately gave a combined 26.53 bp. Reoptimising one portfolio for the full revised schedule cost 24.20 bp. The difference matters to a funding desk pricing more than one contractual change.

Across the 16 starts, the joint 30-day premium had a median of 14.52 bp. A separate five-year historical cash ledger measures forced sales. At 100% starting funding, the dedicated portfolio required an average $664 per cohort in emergency sales, versus $196,206 for the ladder and $444,625 for duration matching.

[48 single-versus-joint comparisons](comparisons/separate-dates.csv) · [Optimisation method](comparisons/separate_dates.py) · [Sources and valuation](data/README.md) · [Cash-flow ledger](results)

## Which payment should bear the joint funding premium?

At the September 2018 inception, advancing all five deadlines by 30 days cost 24.19526 basis points. Pricing the third deadline alone gave 6.53391 bp. Averaging its incremental cost over every order of moving the five deadlines allocated 6.05096 bp to it, with contributions ranging from 5.53212 to 6.58663 bp. [Inspect the comparison](https://limingrui679-design.github.io/treasury-liability-matching/#decision-audit) · [Reproduce](comparisons/payment_contributions.py)

## Do the marks hold up in later auctions?

**Does a correction travel to new auctions?** On 44 original issues through September 2026, a correction frozen at year-end 2025 lowered average absolute error from $0.289 to $0.266 per $100 face. Adding October and November reversed the comparison. [Inspect all 55 dated estimates and their independent yield checks](comparisons/auction_history/).

On 238 new issues in 2022–2025, the median absolute difference from the auction price was $0.103 per $100 face. The figure rose to $0.736 among longer-term issues. [Compare prior and auction-date curves, with a check against the 333 original prices](comparisons/auction_transfer/).

## Reproduce

```sh
python -m pip install -r comparisons/requirements.txt
python -m comparisons.separate_dates
make verify
```

[Research protocol](PROTOCOL.md) · [Verification](QUALITY.md) · [Study handbook](HANDBOOK.md)

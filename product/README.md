# Treasury Liability Matching · Interactive edition

[Funding calendar](https://treasury-matching.limingrui2.chatgpt.site/#calendar)  ·  [Holdings](https://treasury-matching.limingrui2.chatgpt.site/#holdings)  ·  [Cost allocation](https://treasury-matching.limingrui2.chatgpt.site/#allocate)

Move payments earlier, inspect the bonds needed to cover each date and divide the incremental cost across payments.

[![Funding calendar · desktop screenshot](screens/desktop.png)](https://treasury-matching.limingrui2.chatgpt.site/#calendar)

## Which dates change the auction comparison?

[January–September](https://treasury-matching.limingrui2.chatgpt.site/?view=auctions&from=1&to=9&term=all&method=frozen#calendar) · [October–November](https://treasury-matching.limingrui2.chatgpt.site/?view=auctions&from=10&to=11&term=all&method=frozen#calendar) · [All 55 issues](https://treasury-matching.limingrui2.chatgpt.site/?view=auctions#calendar)

The correction subtracts the median signed error on four earlier issues of the same original maturity. Freeze the history at December 2025 or update it after each auction. The first 44 issues favour the frozen correction by $0.0236 in mean absolute error per $100 face. The next 11 favour the unadjusted curve by $0.1128. Pooling the two periods leaves the correction $0.0037 worse on average.

Filter the 66 contiguous month ranges by ten maturity groupings and two histories. Of 1,320 settings, 82 have no qualifying issue. The page suppresses empty exports. The month deletion range holds the original dated histories fixed and drops only months with observations. Positive trace bars mean the correction brought the mark closer to the observed price.

[Issue terms, yields and errors](https://github.com/limingrui679-design/treasury-liability-matching/tree/5ef8c12aa92bdbbfa7c4d1adc1350d61c75baa12/comparisons/auction_history) · [Coupon and dated-history replay](decisions/check.py)

The comparison uses historical observations and the final coupon. The same-day curve provides a later reference. Marks are retrospective estimates, with no change to the existing liability portfolios.

Open **View rows** for the underlying values. **Share view** opens a link with only the study settings. **Export CSV** downloads the visible comparison.

From `product/`, run `python3 decisions/check.py` with Python 3.11+ to verify the public data against the repository. `npm test` runs this check. `npm run test:browser` exercises every setting at mobile and desktop widths, then checks exported rows against the table.

[![Interactive comparison with the starting settings](screens/decisions.png)](https://treasury-matching.limingrui2.chatgpt.site/?view=auctions#calendar)

## Try it

Start on 28 September 2018 and move all five payments forward by 30 days. Funding rises from $911,551.22 to $913,753.76. Look up year three’s 6.05096 basis point share, then reset every advance to zero and check that the premium disappears.

Historical terms and estimated discount curves price a model portfolio. The examples omit execution frictions and represent analytical funding costs.

<details>
<summary>Mobile view</summary>

<a href="https://treasury-matching.limingrui2.chatgpt.site/#calendar"><img src="screens/mobile.png" alt="Funding calendar on a phone" width="315"></a>

</details>

## Architecture

```mermaid
flowchart TD
  A["Treasury terms and discount curves"] --> B["Reprice feasible funding portfolios"]
  B --> C["Reconcile cash flows against each date"]
  C --> D["Average marginal costs over payment orders"]
  D --> E["Save locally, compare runs or export JSON"]
```

| Component | Responsibility |
| --- | --- |
| [Release manifest](release.json) | Maps each experiment to its research revision and records SHA-256 for every publicly served file. |
| [Engine](public/treasury.js) | Runs the calculations used in the experiment. |
| [Screen logic](public/app.js) | Maps input and scenario selections to the results shown on screen. |
| [Browser controls](public/studio.js) | Handles navigation, reset, local run history, comparisons, source links and export. |
| [Interaction tests](exercise.cjs) | Exercises this product’s controls and checks exported values. |

Open the [entry view](https://treasury-matching.limingrui2.chatgpt.site/#calendar) and change one setting. Use **Save** to keep a run in this browser, then **Compare** to inspect a second configuration. **Export report** downloads settings, results and research revisions. The header’s **GitHub** link follows the active experiment.

## Verification

Compare 16,384 funding scenarios against independent SciPy solutions and reconcile 81,920 payment shares. The reference tables also cover joint funding, separate funding and cost allocation.

[Algorithm checks](test.mjs) · [Technical notes](METHODS.md) · [Browser checks](browser.cjs) · [GitHub Actions](https://github.com/limingrui679-design/treasury-liability-matching/actions/workflows/product.yml)

From the repository root, start the app with the Python standard library. Serve the public directory only.

```sh
python3 -m http.server 8080 --bind 127.0.0.1 --directory product/public
```

Open [the local experiment](http://127.0.0.1:8080/#calendar). The static site runs without an application server. For verification use Node.js 22 or later and Chrome in a separate terminal.

```sh
cd product
npm test
npm ci --ignore-scripts --no-audit --no-fund
npm run test:browser
```

`npm test` works offline with the checked-in references. Browser tests launch a temporary loopback server, check five widths from 320 to 1,440 pixels and open each tab in a fresh 414-pixel context. They exercise exports, saved runs and repository links. The [workflow](../.github/workflows/product.yml) runs on pull requests and pushes to `main`. Run `npm run verify:live` after deployment to repeat the browser checks and compare every published file with this snapshot.

## Rebuild the research inputs

The full release is already in [public/](public/). To regenerate research data, run `python3 restore.py` from this directory in a clean working copy. It checks out the revisions below into the ignored `.inputs/` directory, using the local Git object store when possible. Additional repositories or missing revisions require access to GitHub.

- [treasury-liability-matching at `acb46a23`](https://github.com/limingrui679-design/treasury-liability-matching/tree/acb46a23abdd2cbb713f244334348dd9f317ad0f)

Use Python 3.11+, NumPy 2.1.3, SciPy 1.15.3 and pandas 2.2.3. Run `python3 -B build.py` to generate the curve payload and independent reference prices.

Review any regenerated data and reference changes before running `npm run record`. Rerun both local checks before publishing the contents of `public/`. The checksum file identifies the release under test. Updating it does not publish a site.

## How to compare runs

Save a baseline in the relevant view, change one input and open **Compare**. Each saved column shows current minus saved for eligible measurements. Percentages use percentage points. A change in the comparison scope suppresses the arithmetic while retaining both observations. The exported JSON includes the reading guide, the relevant input changes and the signed differences.

- **How much does one earlier payment cost?** Hold the issue date fixed. Advance one payment, then compare the funding premium and peak shortfall. Check the revised portfolio against every deadline.
- **Which security fills the cash gap?** Keep the inception date fixed and inspect the same payment year before and after a change. Follow individual coupons and principal into cumulative cash.
- **Why do separate costs differ from the joint cost?** Advance two payments together. Compare the shared premium with separate funding costs and check that the five allocated shares sum to the joint premium before rounding.

## What does a tradable portfolio cost?

Advancing five payments by 30 days changes the funding need. With $1,000 lots, the integer allocation beats rounding down and adding cash on 15 of 16 start dates. The median saving is $53.18.

[Open the comparison](https://treasury-matching.limingrui2.chatgpt.site/?study=base-quote) · [Data and method](validation/README.md) · [Recomputed results](validation/results.json)

## How much of the funding gap comes from the search?

At the largest early-payment gap, broader search recovered $47.84 of $84.67. Lot sizes and cash rounding explain the remaining $36.83. Local search cost more on all 16 early schedules.

Solve five payment constraints at each of 16 starts, on time and 30 days early, with $1,000 lots and a 2.5 bp markup. Compare the original local search to all eligible Treasury issues. Audit each basket against dated payments and require a solver gap below $0.001. The first view shows the six widest early gaps to the continuous bound.

Issue terms and historical curves are observed. Prices use fitted curves with an assumed markup. These hypothetical funding costs assume zero carry and no ticket fees.

[Compare the results](https://treasury-matching.limingrui2.chatgpt.site/?replica=0.0) · [Reproduce the check](validation/replication/README.md) · [Aggregate results](validation/replication/results.json)

## Do tiered spreads change the price of paying early?

At the same mean markup, tiering raised the premium on eight dates and lowered it on eight. Paying early cost more in all 48 comparisons, with September 2018 retaining the largest local-to-continuous gap.

Re-solve 32 schedules under each of three quote rules. At each start, rank securities by issue recency within tenor and group them by remaining maturity. Compare a flat 2.5 bp ask markup with tiers averaging 2.5 and 10 bp on the same issues.

Issue dates, terms and yield curves are historical. Recency proxies liquidity. Spreads are stress assumptions. Turnover, actual dealer quotes and fill quality are unobserved.

[Explore all 8 comparisons](https://treasury-matching.limingrui2.chatgpt.site/?test=0.0) · [Run the experiment](validation/extension/README.md) · [Inspect the results](validation/extension/results.json)

Run `python3 product/validation/extension/views.py --check` from the repository root with Python 3.11+ to compare every chart with the checked results. Omit `--check` to rebuild the views.

## Checking the published response

Run `npm run verify:live` in this directory. The browser report records both the source SHA-256 and the SHA-256 received over HTTPS for every file. Local checks always require exact bytes. The hosting service can add a script immediately before the final closing body tag of a live HTML page. The checker verifies both surrounding byte ranges and pins the 1,114-byte script template, allowing only its request identifier and timestamp to vary. A changed template, a shifted insertion or any other difference fails verification.

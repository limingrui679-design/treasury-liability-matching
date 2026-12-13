// Generated from product/validation/extension/results.json by views.py.
export default {
  "title": "Do tiered spreads change the price of paying early?",
  "answer": "At the same mean markup, tiering raised the premium on eight dates and lowered it on eight. Paying early cost more in all 48 comparisons, with September 2018 retaining the largest local-to-continuous gap.",
  "metric": "Median early-payment premium (basis points)",
  "unit": " bp",
  "digits": 3,
  "method": "Re-solve 32 schedules under each of three quote rules. At each start, rank securities by issue recency within tenor and group them by remaining maturity. Compare a flat 2.5 bp ask markup with tiers averaging 2.5 and 10 bp on the same issues.",
  "boundary": "Issue dates, terms and yield curves are historical. Recency proxies liquidity. Spreads are stress assumptions. Turnover, actual dealer quotes and fill quality are unobserved.",
  "source": "US Treasury auction terms and Federal Reserve nominal curves",
  "sourceUrl": "https://fiscaldata.treasury.gov/datasets/treasury-securities-auctions-data/",
  "key": "treasury",
  "tag": "96 portfolios",
  "teaser": "Liquidity tiers raised the early-payment premium in eight quarters and lowered it in eight.",
  "action": "Compare spreads",
  "filter": "Measure",
  "code": "https://github.com/limingrui679-design/treasury-liability-matching/tree/main/product/validation/extension",
  "views": [
    {
      "name": "Median premium",
      "note": "Early and original dates use identical price assumptions within each comparison. Spreads vary with issuance rank and time to maturity.",
      "rows": [
        [
          "Flat 2.5 bp",
          14.50834,
          "Largest early gap $84.67 on 2018-09-28"
        ],
        [
          "Tiered 2.5 bp mean",
          14.58157,
          "Largest early gap $84.64 on 2018-09-28"
        ],
        [
          "Tiered 10 bp mean",
          15.17093,
          "Largest early gap $89.05 on 2018-09-28"
        ]
      ],
      "metric": "Median early-payment premium (basis points)",
      "unit": " bp",
      "digits": 3
    },
    {
      "name": "Total gap",
      "note": "The gap to the continuous lower bound splits into the cost of whole lots and the cost of the local search. Maxima can occur on different dates.",
      "rows": [
        [
          "Flat 2.5 bp",
          84.6673,
          "Largest observed on 2018-09-28"
        ],
        [
          "Tiered 2.5 bp mean",
          84.6427,
          "Largest observed on 2018-09-28"
        ],
        [
          "Tiered 10 bp mean",
          89.0469,
          "Largest observed on 2018-09-28"
        ]
      ],
      "metric": "Largest early-payment total gap (USD)",
      "unit": " USD",
      "digits": 2
    },
    {
      "name": "Integer cost",
      "note": "The gap to the continuous lower bound splits into the cost of whole lots and the cost of the local search. Maxima can occur on different dates.",
      "rows": [
        [
          "Flat 2.5 bp",
          36.8267,
          "Largest observed on 2018-09-28"
        ],
        [
          "Tiered 2.5 bp mean",
          40.9003,
          "Largest observed on 2017-09-29"
        ],
        [
          "Tiered 10 bp mean",
          41.3446,
          "Largest observed on 2017-09-29"
        ]
      ],
      "metric": "Largest early-payment integer cost (USD)",
      "unit": " USD",
      "digits": 2
    },
    {
      "name": "Search loss",
      "note": "The gap to the continuous lower bound splits into the cost of whole lots and the cost of the local search. Maxima can occur on different dates.",
      "rows": [
        [
          "Flat 2.5 bp",
          53.1495,
          "Largest observed on 2018-03-30"
        ],
        [
          "Tiered 2.5 bp mean",
          54.8562,
          "Largest observed on 2018-03-30"
        ],
        [
          "Tiered 10 bp mean",
          59.9243,
          "Largest observed on 2018-03-30"
        ]
      ],
      "metric": "Largest early-payment search loss (USD)",
      "unit": " USD",
      "digits": 2
    },
    {
      "name": "2017 · matched mean",
      "note": "Compare the tiered and flat scenarios at the same average spread. The wide spread is shown separately in each row.",
      "rows": [
        [
          "2017-03-31",
          -0.05997,
          "Flat 19.356 bp · tiered 19.296 bp · wide 18.993 bp"
        ],
        [
          "2017-06-30",
          -0.06663,
          "Flat 22.116 bp · tiered 22.050 bp · wide 21.781 bp"
        ],
        [
          "2017-09-29",
          -0.68004,
          "Flat 18.977 bp · tiered 18.297 bp · wide 15.992 bp"
        ],
        [
          "2017-12-29",
          -0.17305,
          "Flat 12.055 bp · tiered 11.882 bp · wide 11.372 bp"
        ]
      ],
      "metric": "Tiered minus flat early premium (bp)",
      "unit": " bp",
      "digits": 4
    },
    {
      "name": "2018 · matched mean",
      "note": "Compare the tiered and flat scenarios at the same average spread. The wide spread is shown separately in each row.",
      "rows": [
        [
          "2018-03-30",
          -0.43801,
          "Flat 23.525 bp · tiered 23.087 bp · wide 21.784 bp"
        ],
        [
          "2018-06-29",
          -0.63308,
          "Flat 29.268 bp · tiered 28.635 bp · wide 26.625 bp"
        ],
        [
          "2018-09-28",
          -0.12014,
          "Flat 24.292 bp · tiered 24.171 bp · wide 23.807 bp"
        ],
        [
          "2018-12-31",
          0.31381,
          "Flat 13.939 bp · tiered 14.253 bp · wide 15.770 bp"
        ]
      ],
      "metric": "Tiered minus flat early premium (bp)",
      "unit": " bp",
      "digits": 4
    },
    {
      "name": "2019 · matched mean",
      "note": "Compare the tiered and flat scenarios at the same average spread. The wide spread is shown separately in each row.",
      "rows": [
        [
          "2019-03-29",
          0.06236,
          "Flat 16.753 bp · tiered 16.815 bp · wide 17.233 bp"
        ],
        [
          "2019-06-28",
          -0.16735,
          "Flat 15.078 bp · tiered 14.910 bp · wide 14.442 bp"
        ],
        [
          "2019-09-30",
          0.17842,
          "Flat 13.777 bp · tiered 13.955 bp · wide 14.572 bp"
        ],
        [
          "2019-12-31",
          0.51095,
          "Flat 11.666 bp · tiered 12.177 bp · wide 13.611 bp"
        ]
      ],
      "metric": "Tiered minus flat early premium (bp)",
      "unit": " bp",
      "digits": 4
    },
    {
      "name": "2020 · matched mean",
      "note": "Compare the tiered and flat scenarios at the same average spread. The wide spread is shown separately in each row.",
      "rows": [
        [
          "2020-03-31",
          0.17868,
          "Flat 4.203 bp · tiered 4.382 bp · wide 5.330 bp"
        ],
        [
          "2020-06-30",
          0.45742,
          "Flat 3.990 bp · tiered 4.447 bp · wide 5.593 bp"
        ],
        [
          "2020-09-30",
          0.52681,
          "Flat 4.412 bp · tiered 4.939 bp · wide 6.098 bp"
        ],
        [
          "2020-12-31",
          0.14219,
          "Flat 4.565 bp · tiered 4.707 bp · wide 5.431 bp"
        ]
      ],
      "metric": "Tiered minus flat early premium (bp)",
      "unit": " bp",
      "digits": 4
    }
  ]
};

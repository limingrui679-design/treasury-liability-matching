"""Buy portfolios on quarterly closing curves and reconstruct all five client payments."""

import numpy as np

from .market import last_business, mark, zero
from .policies import construct

LIABILITIES = np.array([120000.0, 180000.0, 260000.0, 180000.0, 260000.0])
POLICIES = ("ladder", "duration", "dedication")
SCENARIOS = ("historical", "zero_carry", "parallel_up", "twist", "wide_spread")
FUNDING = (0.98, 1.0, 1.02)


class InceptionPortfolio:
    """Inputs available when the portfolio is purchased."""

    def __init__(self, market, day):
        self.market = market
        self.day = day
        self.keys = market.eligible(day)
        self.dates = [last_business(day.year + k, day.month) for k in range(1, 6)]
        self.due = np.array([(d - day).days / 365.25 for d in self.dates])
        par = market.curve(day)
        pv = LIABILITIES * np.exp(-zero(par, self.due) * self.due)
        self.liability_pv = float(pv.sum())
        self.target_duration = float(self.due @ pv / pv.sum())
        self.bonds = [market.bonds[k] for k in self.keys]
        self.maturities = np.array(
            [(r["maturity_date"] - day).days / 365.25 for r in self.bonds]
        )
        p = [mark(par, day, b["dates"], b["amounts"]) for b in self.bonds]
        self.price, self.duration = np.array(p).T


class Cohort(InceptionPortfolio):
    def __init__(self, market, day):
        super().__init__(market, day)
        self.cashflow = np.zeros((5, len(self.keys)))
        self.earned = np.zeros_like(self.cashflow)
        self.marks = {}
        for i, end in enumerate(self.dates):
            start = day if i == 0 else self.dates[i - 1]
            for j, b in enumerate(self.bonds):
                mask = (b["dates"] > start.toordinal()) & (
                    b["dates"] <= end.toordinal()
                )
                ds, amount = b["dates"][mask], b["amounts"][mask]
                self.cashflow[i, j] = amount.sum()
                from datetime import date

                self.earned[i, j] = sum(
                    a * market.growth(date.fromordinal(int(x)), end)
                    for x, a in zip(ds, amount, strict=True)
                )
        for sc in ("historical", "parallel_up", "twist"):
            self.marks[sc] = np.array(
                [
                    [
                        mark(market.curve(end), end, b["dates"], b["amounts"], sc)[0]
                        for b in self.bonds
                    ]
                    for end in self.dates
                ]
            )

    def run(self, policy, scenario, funding):
        spread = 0.0025 if scenario == "wide_spread" else 0.00025
        budget = self.liability_pv * funding
        face, cash, minimum = construct(
            policy,
            self.price,
            self.duration,
            self.maturities,
            self.due,
            self.cashflow.cumsum(axis=0),
            LIABILITIES,
            self.target_duration,
            budget,
            spread,
        )
        holdings = [
            (k, float(q)) for k, q in zip(self.keys, face, strict=True) if q > 1e-7
        ]
        start_cash = cash
        initial_spread = float(face @ self.price * spread)
        quotes = self.marks.get(scenario, self.marks["historical"])
        payments = []
        sales = []
        order = np.argsort(self.maturities, kind="stable")
        for i, (date, need) in enumerate(zip(self.dates, LIABILITIES, strict=True)):
            previous = self.day if i == 0 else self.dates[i - 1]
            prior_cash = cash
            cash *= self.market.growth(previous, date, scenario != "zero_carry")
            nominal = float(self.cashflow[i] @ face)
            cash += float(
                (self.cashflow if scenario == "zero_carry" else self.earned)[i] @ face
            )
            interest = cash - prior_cash - nominal
            with_sales = cash
            gap = max(0.0, need - cash)
            net_sales = cost = 0.0
            for j in order:
                if gap <= 1e-8:
                    break
                if face[j] <= 1e-8 or quotes[i, j] <= 0:
                    continue
                bid = quotes[i, j] * (1 - spread)
                sold = min(face[j], gap / bid)
                net = sold * bid
                face[j] -= sold
                gap = max(0.0, gap - net)
                net_sales += net
                cost += sold * quotes[i, j] * spread
                sales.append((date.isoformat(), self.keys[j], sold, quotes[i, j], net))
            with_sales += net_sales
            paid = min(need, with_sales)
            cash = max(0.0, with_sales - paid)
            payments.append(
                (
                    date.isoformat(),
                    need,
                    prior_cash,
                    nominal,
                    interest,
                    net_sales,
                    cost,
                    paid,
                    need - paid,
                    cash,
                    float(face @ quotes[i]),
                )
            )
        return {
            "capital": budget,
            "starting_cash": start_cash,
            "minimum_dedication": minimum,
            "initial_spread": initial_spread,
            "holdings": holdings,
            "payments": payments,
            "sales": sales,
            "ending_surplus": payments[-1][-2] + payments[-1][-1],
        }

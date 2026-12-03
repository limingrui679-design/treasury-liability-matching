"""Three long-only inception policies under identical capital and trading conventions."""

import numpy as np
from scipy.optimize import linprog


def dedicated_portfolio(ask, cumulative, liabilities):
    """Return the minimum-cost feasible face amounts, reserve and inception cost."""
    cost = np.r_[ask, 1.0]
    matrix = np.column_stack([cumulative, np.ones(len(liabilities))])
    solution = linprog(
        cost,
        A_ub=-matrix,
        b_ub=-np.cumsum(liabilities),
        bounds=(0, None),
        method="highs",
    )
    if not solution.success:
        raise RuntimeError(solution.message)
    if np.min(matrix @ solution.x - np.cumsum(liabilities)) < -1e-5:
        raise ValueError("unfunded dedication constraint")
    return solution.x[:-1], float(solution.x[-1]), float(solution.fun)


def construct(
    name,
    price,
    duration,
    maturities,
    due,
    cumulative,
    liabilities,
    target_duration,
    budget,
    spread,
):
    ask = price * (1 + spread)
    n = len(ask)
    face = np.zeros(n)
    if name == "ladder":
        for d in due:
            j = min(range(n), key=lambda k: (abs(maturities[k] - d), maturities[k], k))
            face[j] += budget / (len(due) * ask[j])
    elif name == "duration":
        lo = int(np.argmin(np.abs(maturities - 0.5)))
        hi = int(np.argmin(np.abs(maturities - 6.5)))
        # Cost exposure is proportional to market value because all securities share the spread.
        w = (target_duration - duration[lo]) / (duration[hi] - duration[lo])
        if not 0 <= w <= 1:
            raise ValueError("mandate lies outside the duration bracket")
        face[lo] = (1 - w) * budget / ask[lo]
        face[hi] = w * budget / ask[hi]
    elif name == "dedication":
        minimum_face, _, minimum_cost = dedicated_portfolio(
            ask, cumulative, liabilities
        )
        # Scale down when the common budget is tight; keep excess capital in cash.
        face = minimum_face * min(1.0, budget / minimum_cost)
        return face, max(0.0, budget - face @ ask), minimum_cost
    else:
        raise ValueError(name)
    return face, max(0.0, budget - face @ ask), None

"""
Bet sizing from simulated edges.

For a bet whose outcome per unit staked has mean mu and second moment m2,
the Kelly fraction (small-edge approximation) is f* = mu / m2: stake that
share of the bankroll. A betting ramp R(tc) then gives, per round,

    mean      M  = sum_tc P(tc) * R(tc) * mu(tc)
    variance  V  = sum_tc P(tc) * R(tc)^2 * m2(tc) - M^2

and the diffusion approximation to the risk of ruin with bankroll B is

    ROR = exp(-2 * M * B / V).

N0 = V / M^2 is the number of rounds after which the expected win equals
one standard deviation: below that, results are mostly noise.
"""

import math
from typing import Callable, Dict, List

from engine.simulate import SimResult

MAX_SPREAD = 12


def game_ramp(tc: int) -> float:
    """The 1-12 spread the game's CardCounter used (by floored true count)."""
    if tc <= 1:
        return 1
    if tc == 2:
        return 2
    if tc == 3:
        return 4
    if tc == 4:
        return 8
    return 12


def kelly_fractions(res: SimResult, min_hands: int = 5000) -> Dict[int, float]:
    return {r["tc"]: max(0.0, r["edge"] / r["second_moment"])
            for r in res.by_true_count(min_hands)}


def kelly_ramp(res: SimResult, bankroll: float, scale: float = 0.5,
               max_spread: float = MAX_SPREAD) -> Callable[[int], float]:
    """Bet scale x Kelly of the bankroll (in units), at least 1 unit, at most max_spread."""
    f = kelly_fractions(res)

    def ramp(tc: int) -> float:
        bet = scale * f.get(tc, f[max(f)] if tc > max(f) else 0.0) * bankroll
        return float(min(max(1.0, round(bet)), max_spread))
    return ramp


def evaluate(res: SimResult, ramp: Callable[[int], float], bankroll: float) -> Dict:
    m, m2 = 0.0, 0.0
    for r in res.by_true_count(1):
        b = ramp(r["tc"])
        m += r["freq"] * b * r["edge"]
        m2 += r["freq"] * b * b * r["second_moment"]
    var = m2 - m * m
    ror = math.exp(-2 * m * bankroll / var) if m > 0 else 1.0
    return {
        "ev_per_round_units": m,
        "sd_per_round_units": math.sqrt(var),
        "ev_per_100_rounds_units": 100 * m,
        "risk_of_ruin": ror,
        "n0_rounds": var / (m * m) if m > 0 else float("inf"),
        "avg_bet_units": sum(r["freq"] * ramp(r["tc"]) for r in res.by_true_count(1)),
    }


def summary(res: SimResult, bankroll: float) -> Dict:
    half = kelly_ramp(res, bankroll, 0.5)
    full = kelly_ramp(res, bankroll, 1.0)
    return {
        "bankroll_units": bankroll,
        "kelly_fraction_by_tc": kelly_fractions(res),
        "ramps": {
            "flat_1_unit": evaluate(res, lambda tc: 1.0, bankroll),
            "game_1_to_12": evaluate(res, game_ramp, bankroll),
            "half_kelly_cap_12": evaluate(res, half, bankroll),
            "full_kelly_cap_12": evaluate(res, full, bankroll),
        },
        "half_kelly_bets": {tc: half(tc) for tc in range(-2, 9)},
    }


def report(res: SimResult, bankroll: float) -> str:
    s = summary(res, bankroll)
    lines = ["", f"KELLY (bankroll = {bankroll:g} minimum-bet units)",
             f"{'TC':>4} {'edge':>8} {'Kelly f*':>9} {'half-Kelly bet':>15}"]
    for r in res.by_true_count(5000):
        if -2 <= r["tc"] <= 8:
            f = s["kelly_fraction_by_tc"].get(r["tc"], 0.0)
            lines.append(f"{r['tc']:>+4d} {r['edge']*100:+7.2f}% {f*100:8.3f}% "
                         f"{s['half_kelly_bets'].get(r['tc'], 1):>12g} u")
    lines += ["", f"{'ramp':<20} {'avg bet':>8} {'EV/100':>8} {'SD/round':>9} {'risk of ruin':>13} {'N0':>12}"]
    for name, e in s["ramps"].items():
        n0 = f"{e['n0_rounds']:,.0f}" if math.isfinite(e["n0_rounds"]) else "never"
        lines.append(f"{name:<20} {e['avg_bet_units']:7.2f}u {e['ev_per_100_rounds_units']:+7.2f}u "
                     f"{e['sd_per_round_units']:8.2f}u {e['risk_of_ruin']*100:12.1f}% {n0:>12}")
    return "\n".join(lines)

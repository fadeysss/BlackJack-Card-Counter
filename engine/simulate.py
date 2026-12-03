"""
Monte Carlo blackjack simulator.

Plays complete rounds (peek, splits, doubles after splits, 3:2 blackjack,
cut card) with basic strategy and tracks the Hi-Lo count. Each round's result
is binned by the true count at the moment the bet was placed, so we can
measure the player's edge as a function of the count instead of assuming it.

Usage:
    python -m engine.simulate --hands 10000000 --workers 15 \
        --json results/sim_6d_s17_das.json --plot reports/edge_by_true_count.png
"""

import argparse
import json
import math
import os
import random
import time
from dataclasses import dataclass, field
from multiprocessing import Pool
from typing import Dict, List, Tuple

import numpy as np

from engine.rules import Rules
from engine.strategy import action, pair_action

# Hi-Lo tags indexed by card value (index 0 unused): 2-6 = +1, 7-9 = 0, 10/A = -1
HI_LO = (0, -1, 1, 1, 1, 1, 1, 0, 0, 0, -1)

TC_LO, TC_HI = -10, 10              # true-count bins, floored and clipped
N_BINS = TC_HI - TC_LO + 1


def _add(total: int, soft: bool, v: int) -> Tuple[int, bool]:
    total += v
    if soft and total > 21:
        total -= 10
        soft = False
    if v == 1 and not soft and total + 10 <= 21:
        total += 10
        soft = True
    return total, soft


def _play_hand(shoe, pos, total, soft, up, can_double):
    """Play one player hand with basic strategy. Returns (total, bet multiplier, pos)."""
    bet = 1.0
    while total < 21:
        a = action(total, soft, up, can_double)
        if a == "S":
            break
        total, soft = _add(total, soft, shoe[pos])
        pos += 1
        if a == "D":
            bet = 2.0
            break
        can_double = False
    return total, bet, pos


def play_round(shoe: List[int], pos: int, rules: Rules) -> Tuple[float, int]:
    """Play one round from shoe[pos:]. Returns (net result in units, new pos)."""
    p1, up, p2, hole = shoe[pos], shoe[pos + 1], shoe[pos + 2], shoe[pos + 3]
    pos += 4
    player_bj = p1 + p2 == 11 and (p1 == 1 or p2 == 1)
    dealer_bj = up + hole == 11 and (up == 1 or hole == 1)
    if dealer_bj:                      # peek: the round ends before the player acts
        return (0.0 if player_bj else -1.0), pos
    if player_bj:
        return rules.blackjack_pays, pos

    hands = []                         # (final total, bet multiplier)
    if p1 == p2 and pair_action(p1, up):
        for card in (p1, p2):
            total, soft = _add(*_add(0, False, card), shoe[pos])
            pos += 1
            if card == 1:              # split aces: one card each
                hands.append((total, 1.0))
            else:
                t, b, pos = _play_hand(shoe, pos, total, soft, up, rules.double_after_split)
                hands.append((t, b))
    else:
        total, soft = _add(*_add(0, False, p1), p2)
        t, b, pos = _play_hand(shoe, pos, total, soft, up, True)
        hands.append((t, b))

    if all(t > 21 for t, _ in hands):
        return -sum(b for _, b in hands), pos

    d_total, d_soft = _add(*_add(0, False, up), hole)
    while not rules.dealer_stands(d_total, d_soft):
        d_total, d_soft = _add(d_total, d_soft, shoe[pos])
        pos += 1

    net = 0.0
    for t, b in hands:
        if t > 21:
            net -= b
        elif d_total > 21 or t > d_total:
            net += b
        elif t < d_total:
            net -= b
    return net, pos


def new_shoe(decks: int) -> List[int]:
    return [v for v in range(1, 11) for _ in range(4 * decks * (4 if v == 10 else 1))]


def _worker(args) -> Tuple[List[int], List[float], List[float]]:
    seed, n_hands, rules = args
    rng = random.Random(seed)
    shoe = new_shoe(rules.decks)
    size = len(shoe)
    cut = int(size * rules.penetration)
    rng.shuffle(shoe)
    pos, rc = 0, 0
    cnt = [0] * N_BINS
    tot = [0.0] * N_BINS
    sq = [0.0] * N_BINS
    tag = HI_LO.__getitem__
    for _ in range(n_hands):
        if pos >= cut:
            rng.shuffle(shoe)
            pos, rc = 0, 0
        tc = rc * 52.0 / (size - pos)
        b = min(max(math.floor(tc), TC_LO), TC_HI) - TC_LO
        start = pos
        net, pos = play_round(shoe, pos, rules)
        rc += sum(map(tag, shoe[start:pos]))   # all cards are face up by round end
        cnt[b] += 1
        tot[b] += net
        sq[b] += net * net
    return cnt, tot, sq


@dataclass
class SimResult:
    rules: Rules
    hands: int
    seconds: float
    tc: np.ndarray = field(repr=False)
    count: np.ndarray = field(repr=False)
    total: np.ndarray = field(repr=False)
    sumsq: np.ndarray = field(repr=False)

    @property
    def mean(self) -> float:
        return float(self.total.sum() / self.count.sum())

    @property
    def variance(self) -> float:
        n = self.count.sum()
        return float(self.sumsq.sum() / n - self.mean ** 2)

    @property
    def std_error(self) -> float:
        return math.sqrt(self.variance / self.count.sum())

    def by_true_count(self, min_hands: int = 1) -> List[Dict]:
        rows = []
        n_all = self.count.sum()
        for i, tc in enumerate(self.tc):
            n = int(self.count[i])
            if n < max(min_hands, 2):
                continue
            mu = self.total[i] / n
            var = self.sumsq[i] / n - mu * mu
            rows.append({"tc": int(tc), "hands": n, "freq": n / n_all, "edge": float(mu),
                         "second_moment": float(self.sumsq[i] / n),
                         "se": float(math.sqrt(var / n))})
        return rows

    def edge_slope(self, lo: int = -4, hi: int = 6) -> Tuple[float, float]:
        """Weighted least-squares fit edge = a + b * tc over lo..hi. Returns (a, b)."""
        rows = [r for r in self.by_true_count(1000) if lo <= r["tc"] <= hi]
        x = np.array([r["tc"] + 0.5 for r in rows])      # bin centre: floor(tc) = k means k <= tc < k+1
        y = np.array([r["edge"] for r in rows])
        w = 1.0 / np.array([r["se"] for r in rows]) ** 2
        W = np.diag(w)
        X = np.column_stack([np.ones_like(x), x])
        a, b = np.linalg.solve(X.T @ W @ X, X.T @ W @ y)
        return float(a), float(b)

    def to_json(self) -> Dict:
        a, b = self.edge_slope()
        return {
            "rules": self.rules.__dict__,
            "hands": self.hands,
            "seconds": round(self.seconds, 1),
            "house_edge": -self.mean,
            "player_edge": self.mean,
            "std_error": self.std_error,
            "std_dev_per_hand": math.sqrt(self.variance),
            "edge_fit": {"intercept": a, "per_true_count": b, "bins": "floor(tc), fit on -4..+6"},
            "by_true_count": self.by_true_count(),
        }


def run(hands: int, rules: Rules = Rules(), workers: int = 0, seed: int = 1,
        chunk: int = 250_000) -> SimResult:
    workers = workers or max(1, (os.cpu_count() or 2) - 1)
    jobs, left, i = [], hands, 0
    while left > 0:
        n = min(chunk, left)
        jobs.append((seed * 1_000_003 + i, n, rules))
        left -= n
        i += 1
    count = np.zeros(N_BINS, dtype=np.int64)
    total = np.zeros(N_BINS)
    sumsq = np.zeros(N_BINS)
    t0 = time.perf_counter()
    if workers == 1:
        parts = map(_worker, jobs)
        for c, t, s in parts:
            count += c; total += t; sumsq += s
    else:
        with Pool(workers) as pool:
            for c, t, s in pool.imap_unordered(_worker, jobs):
                count += c; total += t; sumsq += s
    return SimResult(rules, hands, time.perf_counter() - t0,
                     np.arange(TC_LO, TC_HI + 1), count, total, sumsq)


def plot(result: SimResult, path: str) -> None:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = [r for r in result.by_true_count(5000) if -6 <= r["tc"] <= 8]
    x = np.array([r["tc"] + 0.5 for r in rows])
    y = np.array([r["edge"] for r in rows]) * 100
    e = 1.96 * np.array([r["se"] for r in rows]) * 100
    f = np.array([r["freq"] for r in rows]) * 100
    a, b = result.edge_slope()

    fig, ax = plt.subplots(figsize=(9, 5.2))
    ax2 = ax.twinx()
    ax2.bar(x, f, width=0.8, color="#c9d6e3", zorder=0)
    ax2.set_ylabel("share of hands (%)", color="#6b7c8f")
    ax.set_zorder(ax2.get_zorder() + 1)
    ax.patch.set_visible(False)
    ax.errorbar(x, y, yerr=e, fmt="o", color="#1f4e79", capsize=3, label="simulated edge, 95% CI")
    xs = np.linspace(-4.5, 6.5, 50)
    ax.plot(xs, (a + b * xs) * 100, color="#c0392b",
            label=f"fit: {a*100:+.2f}% {b*100:+.2f}% per true count")
    ax.axhline(0, color="black", lw=0.8)
    ax.set_xlabel("Hi-Lo true count at bet time (bin centre)")
    ax.set_ylabel("player edge (% of initial bet)")
    r = result.rules
    ax.set_title(f"Edge by true count: {result.hands:,} hands, {r.decks} decks, "
                 f"{'H17' if r.hit_soft_17 else 'S17'}, DAS, {int(r.penetration*100)}% penetration")
    ax.legend(loc="upper left")
    fig.tight_layout()
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    fig.savefig(path, dpi=130)
    plt.close(fig)


def main() -> None:
    from engine import kelly

    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--hands", type=int, default=2_000_000)
    ap.add_argument("--decks", type=int, default=6)
    ap.add_argument("--h17", action="store_true", help="dealer hits soft 17")
    ap.add_argument("--penetration", type=float, default=0.75)
    ap.add_argument("--workers", type=int, default=0)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--bankroll", type=float, default=1000, help="bankroll in minimum-bet units")
    ap.add_argument("--json", help="write results to this JSON file")
    ap.add_argument("--plot", help="write the edge-by-count chart to this PNG")
    args = ap.parse_args()

    rules = Rules(decks=args.decks, hit_soft_17=args.h17, penetration=args.penetration)
    res = run(args.hands, rules, args.workers, args.seed)
    print(report(res))
    print(kelly.report(res, args.bankroll))
    if args.json:
        os.makedirs(os.path.dirname(args.json) or ".", exist_ok=True)
        data = res.to_json()
        data["kelly"] = kelly.summary(res, args.bankroll)
        with open(args.json, "w") as fh:
            json.dump(data, fh, indent=2)
        print(f"wrote {args.json}")
    if args.plot:
        plot(res, args.plot)
        print(f"wrote {args.plot}")


def report(res: SimResult) -> str:
    ci = 1.96 * res.std_error
    a, b = res.edge_slope()
    lines = [
        f"{res.hands:,} hands in {res.seconds:.1f}s ({res.hands / res.seconds:,.0f} hands/s)",
        f"house edge (basic strategy, flat bet): {-res.mean*100:.3f}% +/- {ci*100:.3f}% (95% CI)",
        f"std dev per hand: {math.sqrt(res.variance):.3f} units",
        f"edge by true count, linear fit on -4..+6: {a*100:+.3f}% {b*100:+.3f}% per +1 TC",
        "",
        f"{'TC':>4} {'share':>7} {'edge':>8} {'95% CI':>8}",
    ]
    for r in res.by_true_count(5000):
        lines.append(f"{r['tc']:>+4d} {r['freq']*100:6.2f}% {r['edge']*100:+7.2f}% {1.96*r['se']*100:7.2f}%")
    return "\n".join(lines)


if __name__ == "__main__":
    main()

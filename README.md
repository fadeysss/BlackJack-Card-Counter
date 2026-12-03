# Blackjack Card Counter

A blackjack trainer with Hi-Lo counting, plus an **exact expected-value engine** and a
**Monte Carlo simulator** that measures what counting is actually worth.

Every decision in the game shows the exact EV of stand, hit, double and split for
the cards still unseen. The betting advice uses an edge measured from 100 million
simulated hands, not a rule of thumb.

## Results (6 decks, dealer stands on soft 17, double after split, 3:2, 75% penetration)

100,000,000 hands, basic strategy, flat bet (`results/sim_6d_s17_das.json`):

| quantity | measured |
|---|---|
| house edge | **0.500% ± 0.022%** (95% CI) |
| SD per hand | 1.147 units |
| edge vs true count, fit on TC −4..+6 | **−0.48% + 0.484% per +1 TC** |
| break-even true count | ≈ +1 |

![edge by true count](reports/edge_by_true_count.png)

| TC | share of hands | player edge |
|---|---|---|
| −2 | 12.4% | −1.18% |
| 0 | 26.6% | −0.25% |
| +2 | 6.5% | +0.82% |
| +4 | 2.1% | +1.56% |
| +6 | 0.6% | +2.33% |

Bet ramps, 1000-unit bankroll (`engine/kelly.py`):

| ramp | avg bet | EV / 100 rounds | risk of ruin | N0 (rounds) |
|---|---|---|---|---|
| flat 1 unit | 1.00 | −0.50 u | 100% | never |
| 1-12 spread | 1.60 | +0.60 u | 24% | 232k |
| half-Kelly, cap 12 | 1.61 | +0.51 u | 24% | 272k |
| full Kelly, cap 12 | 2.25 | +1.20 u | 24% | 117k |

So a 1-12 spread in a 6-deck game turns −0.5% into a small positive edge. It takes
about 10⁵ rounds before that edge exceeds one standard deviation of luck.

## How it works

- **`engine/exact.py`**: an exact, composition-dependent recursion over the remaining
  shoe (memoised). It gives the dealer's final-total distribution, conditioned on the
  dealer having peeked for blackjack, and the EV of stand, hit, double and split.
  - It is optimal play over the cards left.
  - Split EV is approximated as twice one post-split hand (one split, DAS). Insurance EV is `3p(ten) − 1`.
- **`engine/strategy.py`**: the total-dependent basic-strategy chart. `tests/test_engine.py` checks
  every cell against the exact engine; none costs more than 0.25% of a bet.
- **`engine/simulate.py`**: a multiprocess Monte Carlo (~1.2M hands/s on 16 cores).
  - Hi-Lo true count is binned per round.
  - The edge-vs-count fit is weighted least squares.
  - It reports CIs from the per-bin variance.
- **`engine/kelly.py`**: Kelly bet sizing per true count (`f* = μ / E[x²]`), the risk of
  ruin `exp(−2·EV·B / Var)`, and N0 `= Var / EV²`.

```bash
python -m engine.simulate --hands 100000000 --json results/sim.json --plot reports/edge.png
python -m engine.simulate --hands 2000000 --h17 --decks 2   # other rules
python -m unittest discover -s tests
```

## Playing

```bash
pip install -r requirements.txt
python main.py        # option 2: 6 decks, $1000
```

Commands: `deal [bet]`, `hit`, `stand`, `double`, `split`, `status`, `quit`.

Each hand shows:
- Running and true count, and how much of the shoe has been dealt.
- The chart's advice.
- The exact EV of every legal action. If the exact cards make another play better than the chart, it says so.
- Insurance EV when the dealer shows an ace.
- Your bust chance and the dealer's.
- The next bet from the measured edge.

## Bugs fixed in this version

- The dealer's hole card was counted and used in the probabilities before it was turned over. It is now unseen until revealed.
- A won double returned 2.5× the original bet instead of 4×, and split hands were paid outside the game. All settlement now lives in one `_settle` and is tested.
- There was no dealer peek. Blackjack is now checked before the player acts. A natural beats a multi-card 21, and A+10 after a split is not a natural.
- There was no cut card: the shoe was only reshuffled when it ran out, and the count never reset. The shoe now reshuffles at 75% penetration and resets the count.
- The true count divided by the undealt shoe, which left out the unseen hole card. It now divides by all unseen cards ÷ 52.
- A circular import between the game and the probability engine.
- The bust and EV figures were heuristics. They are now exact.

## Limits

- The split EV is an approximation, as above.
- The simulator plays fixed basic strategy, with no index deviations (Illustrious 18), so the counting edge is slightly understated.
- Card counting may be prohibited in casinos. This is an educational tool.

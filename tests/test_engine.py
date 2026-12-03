"""
Tests for the exact engine and the simulator.

Run: python -m unittest discover -s tests -v
"""

import math
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from engine import exact, strategy
from engine.rules import Rules
from engine.shoe import add_card, full_shoe, hand_total, remove_all
from engine.simulate import new_shoe, play_round, run

NO_PEEK = Rules(dealer_peeks=False)

# Dealer bust probability, infinite deck, dealer stands on soft 17, not
# conditioned on the dealer lacking blackjack. Computed independently with a
# fixed-probability recursion (1/13 per rank, 4/13 for tens).
INFINITE_DECK_BUST = {2: 0.3536, 3: 0.3739, 4: 0.3945, 5: 0.4164, 6: 0.4232,
                      7: 0.2623, 8: 0.2447, 9: 0.2284, 10: 0.2121, 1: 0.1153}


class TestHandArithmetic(unittest.TestCase):
    def test_soft_and_hard_totals(self):
        self.assertEqual(hand_total([1, 6]), (17, True))
        self.assertEqual(hand_total([1, 6, 10]), (17, False))
        self.assertEqual(hand_total([1, 1]), (12, True))
        self.assertEqual(hand_total([1, 1, 9]), (21, True))
        self.assertEqual(hand_total([10, 6, 1]), (17, False))
        self.assertEqual(add_card(20, True, 5), (15, False))


class TestDealer(unittest.TestCase):
    def test_distribution_sums_to_one(self):
        shoe = full_shoe(6)
        for up in range(1, 11):
            for rules in (Rules(), NO_PEEK, Rules(hit_soft_17=True)):
                dist = exact.dealer_distribution(remove_all(shoe, [up]), up, rules)
                self.assertAlmostEqual(sum(dist), 1.0, places=12)

    def test_matches_infinite_deck_limit(self):
        big = full_shoe(400)
        for up, expected in INFINITE_DECK_BUST.items():
            dist = exact.dealer_distribution(remove_all(big, [up]), up, NO_PEEK)
            self.assertAlmostEqual(dist[exact.BUST], expected, delta=0.0006, msg=f"upcard {up}")

    def test_matches_monte_carlo(self):
        """Exact dealer distribution vs 200k simulated dealer hands from a fixed shoe."""
        rng = random.Random(7)
        base = remove_all(full_shoe(2), [10, 6, 6])        # player 10,6, dealer shows 6
        cards = [v for v in range(1, 11) for _ in range(base[v - 1])]
        n, busts = 200_000, 0
        for _ in range(n):
            draw = rng.sample(cards, 12)
            t, s = hand_total([6])
            i = 0
            while not Rules().dealer_stands(t, s):
                t, s = add_card(t, s, draw[i])
                i += 1
            busts += t > 21
        p_sim = busts / n
        p_exact = exact.dealer_distribution(base, 6, Rules())[exact.BUST]
        se = math.sqrt(p_exact * (1 - p_exact) / n)
        self.assertLess(abs(p_sim - p_exact), 4 * se)

    def test_peek_conditioning(self):
        """Under an ace with peek, the dealer cannot finish on a two-card 21."""
        shoe = remove_all(full_shoe(6), [1])
        peek = exact.dealer_distribution(shoe, 1, Rules())
        no_peek = exact.dealer_distribution(shoe, 1, NO_PEEK)
        self.assertLess(peek[4], no_peek[4])


class TestPlayerEV(unittest.TestCase):
    def ev(self, hand, up, decks=6):
        return exact.analyze(list(hand), up, remove_all(full_shoe(decks), list(hand) + [up]))

    def test_stand_ev_bounds(self):
        dist = (0.2, 0.2, 0.2, 0.2, 0.1, 0.1)
        self.assertEqual(exact.stand_ev(22, dist), -1.0)
        self.assertAlmostEqual(exact.stand_ev(16, dist), 2 * 0.1 - 1)
        self.assertAlmostEqual(exact.stand_ev(21, dist), 0.9)     # beats all but 21

    def test_known_decisions(self):
        cases = [((10, 6), 10, "hit"), ((6, 5), 6, "double"), ((1, 7), 9, "hit"),
                 ((8, 8), 10, "split"), ((1, 1), 6, "split"), ((10, 10), 6, "stand"),
                 ((10, 3), 2, "stand"), ((10, 2), 2, "hit"), ((1, 6), 4, "double")]
        for hand, up, best in cases:
            self.assertEqual(self.ev(hand, up)["best"], best, msg=f"{hand} vs {up}")

    def test_double_is_twice_one_card_stand(self):
        r = self.ev((6, 5), 6)
        self.assertGreater(r["double"], r["hit"])
        self.assertLessEqual(r["double"], 2.0)

    def test_twenty_one_only_stands(self):
        r = exact.analyze([10, 5, 6], 7, remove_all(full_shoe(6), [10, 5, 6, 7]))
        self.assertNotIn("hit", r)
        self.assertGreater(r["stand"], 0.8)

    def test_bust_probability(self):
        shoe = full_shoe(1)
        self.assertEqual(exact.bust_probability(17, True, shoe), 0.0)     # soft hands never bust
        self.assertEqual(exact.bust_probability(11, False, shoe), 0.0)
        self.assertAlmostEqual(exact.bust_probability(20, False, shoe), 48 / 52)   # all but aces
        self.assertAlmostEqual(exact.bust_probability(12, False, shoe), 16 / 52)   # tens only

    def test_insurance(self):
        self.assertAlmostEqual(exact.insurance_ev((0,) * 9 + (10,)), 2.0)
        self.assertAlmostEqual(exact.insurance_ev(full_shoe(6)), 3 * 16 / 52 - 1)


class TestBasicStrategyChart(unittest.TestCase):
    """The chart is a total-dependent summary of the exact composition-dependent engine.

    Cells where hit and stand (or double) are within 0.25% of a bet are known
    to flip with the exact two-card composition, so they are not counted as
    disagreements. Everything else must match.
    """

    def test_chart_agrees_with_exact_engine(self):
        shoe6 = full_shoe(6)
        checked, mismatches = 0, []
        code = {"hit": "H", "stand": "S", "double": "D", "split": "P"}
        hands = []
        for t in range(5, 21):                         # hard totals as two non-pair cards
            for a in range(2, 11):
                b = t - a
                if 2 <= b <= 10 and b != a and a > b:
                    hands.append((a, b))
                    break
        hands += [(1, x) for x in range(2, 10)]        # soft 13..20
        hands += [(x, x) for x in range(1, 11)]        # pairs
        for hand in hands:
            for up in range(1, 11):
                r = exact.analyze(list(hand), up, remove_all(shoe6, list(hand) + [up]))
                total, soft = hand_total(hand)
                pair = hand[0] if hand[0] == hand[1] else 0
                chart = strategy.action(total, soft, up, True, pair)
                evs = {code[k]: v for k, v in r.items() if k in code}
                checked += 1
                if evs[chart] < max(evs.values()) - 0.0025:
                    mismatches.append((hand, up, chart, code[r["best"]],
                                       round(max(evs.values()) - evs[chart], 4)))
        self.assertEqual(mismatches, [], f"{len(mismatches)}/{checked} chart cells cost > 0.25%")


class TestSimulator(unittest.TestCase):
    def test_round_settlement(self):
        r = Rules()
        # player A,K vs dealer 9 + 7: blackjack pays 3:2
        self.assertEqual(play_round([1, 9, 10, 7] + [2] * 10, 0, r), (1.5, 4))
        # dealer blackjack beats player 20 before the player acts
        self.assertEqual(play_round([10, 1, 10, 10] + [2] * 10, 0, r), (-1.0, 4))
        # both blackjack: push
        self.assertEqual(play_round([1, 10, 10, 1] + [2] * 10, 0, r)[0], 0.0)
        # 11 vs 6: double, draw 10 = 21; dealer 6+10 = 16 draws 10 and busts -> +2
        self.assertEqual(play_round([6, 6, 5, 10, 10, 10], 0, r), (2.0, 6))
        # 8,8 vs 10: split; each hand draws a 10 (18, 18); dealer 10+9 = 19 -> -2
        self.assertEqual(play_round([8, 10, 8, 9, 10, 10], 0, r), (-2.0, 6))

    def test_shoe_composition(self):
        s = new_shoe(6)
        self.assertEqual(len(s), 312)
        self.assertEqual(s.count(10), 96)
        self.assertEqual(s.count(1), 24)

    def test_reproducible_and_sane(self):
        a = run(60_000, workers=1, seed=3)
        b = run(60_000, workers=1, seed=3)
        self.assertEqual(a.total.sum(), b.total.sum())
        self.assertEqual(int(a.count.sum()), 60_000)
        self.assertLess(abs(a.mean), 0.03)                    # house edge is ~0.5%, 5 SE band
        self.assertTrue(1.0 < math.sqrt(a.variance) < 1.3)    # known SD per hand ~1.15


if __name__ == "__main__":
    unittest.main()

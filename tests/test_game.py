"""
Integration tests for the interactive game: settlement, information hygiene
(the hole card), the cut card, and conservation of money and count.
"""

import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from game.blackjack_game import BlackjackGame
from game.card import Card
from game.card_counter import CardCounter


def rig(game: BlackjackGame, ranks):
    """Make the shoe deal `ranks` in order (deal() pops from the end). The rest of
    the shoe is a full shoe minus those cards, so the composition stays realistic."""
    rest = [Card(r, s) for _ in range(game.num_decks) for s in Card.SUITS for r in Card.RANKS]
    for r in ranks:
        rest.remove(next(c for c in rest if c.rank == r))
    random.Random(1).shuffle(rest)
    game.deck.cards = rest[:300 - len(ranks)] + [Card(r, '♠') for r in reversed(ranks)]
    game.deck.discarded = []


def hilo(cards):
    return sum(CardCounter.HI_LO_VALUES[c.rank] for c in cards)


class TestSettlement(unittest.TestCase):
    def setUp(self):
        random.seed(0)
        self.game = BlackjackGame(num_decks=6, starting_bankroll=1000, analysis=False)

    def test_double_pays_even_money_on_twice_the_stake(self):
        # deal order: player, dealer up, player, dealer hole, then draws
        rig(self.game, ['6', '6', '5', '10', '10', '10'])
        self.game.play_round(10)
        self.game.double_down()
        self.assertEqual(self.game.results[0]['outcome'], 'win')
        self.assertEqual(self.game.results[0]['net'], 20)
        self.assertEqual(self.game.bankroll, 1020)

    def test_blackjack_pays_three_to_two(self):
        rig(self.game, ['A', '9', 'K', '7'])
        state = self.game.play_round(10)
        self.assertTrue(state['round_over'])
        self.assertEqual(self.game.results[0]['outcome'], 'blackjack')
        self.assertEqual(self.game.bankroll, 1015)

    def test_dealer_blackjack_is_checked_before_the_player_acts(self):
        rig(self.game, ['10', 'A', '9', 'K'])
        state = self.game.play_round(10)
        self.assertTrue(state['round_over'])
        self.assertEqual(self.game.results[0]['outcome'], 'loss')
        self.assertEqual(self.game.bankroll, 990)

    def test_blackjack_against_blackjack_pushes(self):
        rig(self.game, ['A', 'A', 'Q', 'K'])
        self.game.play_round(10)
        self.assertEqual(self.game.results[0]['outcome'], 'push')
        self.assertEqual(self.game.bankroll, 1000)

    def test_player_blackjack_beats_dealer_multi_card_21(self):
        rig(self.game, ['A', '7', 'K', '4', '10'])        # dealer 7,4 would draw to 21
        self.game.play_round(10)
        self.assertEqual(self.game.results[0]['outcome'], 'blackjack')
        self.assertEqual(self.game.bankroll, 1015)

    def test_split_is_two_bets(self):
        # 8,8 vs 10 (hole 9): each hand draws a 10 -> 18, 18 vs 19
        rig(self.game, ['8', '10', '8', '9', '10', '10'])
        self.game.play_round(10)
        results = self.game.split_pair()
        self.assertEqual([r['outcome'] for r in results], ['loss', 'loss'])
        self.assertEqual(self.game.bankroll, 980)

    def test_split_aces_get_one_card(self):
        rig(self.game, ['A', '9', 'A', '8', '2', '3', '10'])
        self.game.play_round(10)
        results = self.game.split_pair()
        self.assertEqual([len(r['hand']) for r in results], [2, 2])
        self.assertNotIn('blackjack', [r['outcome'] for r in results])   # A+10 after a split is 21, not a natural


class TestInformation(unittest.TestCase):
    def test_hole_card_is_not_counted_until_revealed(self):
        game = BlackjackGame(num_decks=6)
        rig(game, ['10', '10', '6', '5', '10'])           # hole card is a 5 (+1)
        state = game.play_round(10)
        self.assertEqual(state['running_count'], -1)      # 10, 10, 6 seen; the 5 is hidden
        self.assertEqual(state['dealer_hand'][1], '??')
        self.assertEqual(sum(game.unseen_shoe()), game.deck.cards_remaining() + 1)
        game.hit()                                        # 16 + 10 busts: hole card is turned over
        self.assertTrue(game.round_over)
        self.assertEqual(game.counter.running_count, -1 + 1 - 1)

    def test_cut_card_reshuffles_and_resets_count(self):
        game = BlackjackGame(num_decks=1)
        game.counter.running_count = 7
        game.deck.cards = game.deck.cards[:10]            # far past the 75% cut card
        state = game.play_round(5)
        self.assertTrue(state['shuffled'])
        self.assertGreaterEqual(game.deck.cards_remaining(), 52 - 12)

    def test_exact_ev_is_offered_for_every_decision(self):
        game = BlackjackGame(num_decks=6)
        rig(game, ['10', '10', '6', '7'])
        state = game.play_round(10)
        self.assertEqual(state['best_action'], 'HIT')     # 16 vs 10: hit (or surrender)
        self.assertIn('stand', state['ev'])
        self.assertIn('hit', state['ev'])
        self.assertEqual(state['basic_strategy_advice'], 'HIT')


class TestConservation(unittest.TestCase):
    def test_money_and_count_over_many_rounds(self):
        random.seed(42)
        game = BlackjackGame(num_decks=6, starting_bankroll=10**6, analysis=False)
        for _ in range(2000):
            before = game.bankroll
            state = game.play_round(10)
            while not game.round_over:
                advice = game.basic_strategy.get_advice(game.player_hand, game.dealer_hand[0],
                                                        game.can_double(), game.can_split())
                if advice == 'SPLIT':
                    game.split_pair()
                elif advice == 'DOUBLE DOWN':
                    game.double_down()
                elif advice == 'HIT':
                    game.hit()
                else:
                    game.stand()
            self.assertAlmostEqual(game.bankroll - before, sum(r['net'] for r in game.results))
            # every dealt card is face up at the end of a round, so the count must equal its Hi-Lo sum
            self.assertEqual(game.counter.running_count, hilo(game.deck.discarded))


if __name__ == "__main__":
    unittest.main()

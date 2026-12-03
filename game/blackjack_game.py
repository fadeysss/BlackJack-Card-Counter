"""
Blackjack game: a shoe with a cut card, Hi-Lo counting of the cards the
player can actually see, dealer peek, 3:2 blackjack, doubling, splitting,
and exact expected values for every decision.

Information the player does not have (the dealer's hole card) is never
counted or used before it is turned over: the analysis treats it as one
of the unseen cards, exactly like a real counter has to.
"""

import random
from collections import Counter
from typing import Dict, List, Optional

from engine import exact, strategy
from engine.rules import Rules
from engine.shoe import Shoe, add_card, hand_total
from game.card import Card
from game.card_counter import CardCounter
from game.probability_engine import ProbabilityEngine, card_value, shoe_from_cards, values
from strategy.basic_strategy import ADVICE, BasicStrategy


class Deck:
    """A multi-deck shoe with a cut card."""

    def __init__(self, num_decks: int = 1, penetration: float = 0.75):
        self.num_decks = num_decks
        self.cut_penetration = penetration
        self.cards: List[Card] = []
        self.discarded: List[Card] = []
        self._create_deck()
        self.shuffle()

    def _create_deck(self):
        self.cards = [Card(rank, suit) for _ in range(self.num_decks)
                      for suit in Card.SUITS for rank in Card.RANKS]
        self.discarded = []

    def shuffle(self):
        random.shuffle(self.cards)

    def deal(self) -> Card:
        if not self.cards:              # only reachable with penetration near 100%
            self.reshuffle()
        card = self.cards.pop()
        self.discarded.append(card)
        return card

    def reshuffle(self):
        """Gather every card back into the shoe and shuffle."""
        self._create_deck()
        self.shuffle()

    def needs_shuffle(self) -> bool:
        return self.penetration() >= self.cut_penetration

    def cards_remaining(self) -> int:
        return len(self.cards)

    def penetration(self) -> float:
        total_cards = self.num_decks * 52
        return (total_cards - self.cards_remaining()) / total_cards


def is_blackjack(hand: List[Card]) -> bool:
    return len(hand) == 2 and sorted(values(hand)) == [1, 10]


class BlackjackGame:
    """One player against the dealer. Money is handled here, in whole currency units."""

    def __init__(self, num_decks: int = 6, starting_bankroll: int = 1000,
                 rules: Optional[Rules] = None, analysis: bool = True):
        """analysis=False skips the exact EV computation (for fast automated play)."""
        self.analysis = analysis
        self.rules = rules or Rules(decks=num_decks)
        self.num_decks = self.rules.decks
        self.deck = Deck(self.num_decks, self.rules.penetration)
        self.counter = CardCounter()
        self.prob_calc = ProbabilityEngine(self.rules)
        self.basic_strategy = BasicStrategy()
        self.bankroll = starting_bankroll
        self.player_hand: List[Card] = []
        self.dealer_hand: List[Card] = []
        self.split_hands: List[List[Card]] = []
        self.current_bet = self.base_bet = 0
        self.is_doubled = False
        self.is_split = False
        self.hole_revealed = True
        self.round_over = True
        self.results: List[Dict] = []
        self.shuffled_this_round = False

    # -- information ----------------------------------------------------
    def _see(self, card: Card):
        self.counter.update_count(card)

    def _reveal_hole(self):
        if not self.hole_revealed:
            self.hole_revealed = True
            self._see(self.dealer_hand[1])

    def unseen_shoe(self) -> Shoe:
        """Cards the player has not seen: the undealt shoe plus the hole card."""
        unseen = list(self.deck.cards)
        if not self.hole_revealed:
            unseen.append(self.dealer_hand[1])
        return shoe_from_cards(unseen)

    def true_count(self) -> float:
        unseen = sum(self.unseen_shoe())
        return self.counter.get_true_count(unseen / 52) if unseen else 0.0

    # -- round flow -----------------------------------------------------
    def play_round(self, bet_amount: int) -> Dict:
        """Take the bet, deal, and resolve blackjacks (the dealer peeks under an ace or ten)."""
        self.shuffled_this_round = False
        if self.deck.needs_shuffle():
            self.deck.reshuffle()
            self.counter.reset()
            self.shuffled_this_round = True

        self.bankroll -= bet_amount
        self.current_bet = self.base_bet = bet_amount
        self.is_doubled = self.is_split = False
        self.split_hands, self.results = [], []
        self.round_over = False

        deal = self.deck.deal
        p1, up, p2, hole = deal(), deal(), deal(), deal()
        self.player_hand, self.dealer_hand = [p1, p2], [up, hole]
        self.hole_revealed = False
        for card in (p1, up, p2):
            self._see(card)

        state = self._analyze_game_state()        # decision info, before the peek resolves anything
        player_bj = is_blackjack(self.player_hand)
        dealer_bj = is_blackjack(self.dealer_hand)
        if dealer_bj or player_bj:
            self._reveal_hole()
            self._settle()
            state = self._analyze_game_state()
        state['is_blackjack'] = player_bj
        if player_bj:
            state['basic_strategy_advice'] = "BLACKJACK!"
        return state

    def hit(self) -> Dict:
        card = self.deck.deal()
        self.player_hand.append(card)
        self._see(card)
        if hand_total(values(self.player_hand))[0] > 21:
            self._reveal_hole()                     # a busted hand loses; the dealer just turns over
            self._settle()
        return self._analyze_game_state()

    def stand(self) -> Dict:
        self._dealer_plays()
        self._settle()
        return self._analyze_game_state()

    def can_double(self) -> bool:
        return len(self.player_hand) == 2 and not self.round_over and self.bankroll >= self.current_bet

    def double_down(self) -> Dict:
        """Double the bet, take exactly one card, then stand."""
        if not self.can_double():
            return self._analyze_game_state()
        self.bankroll -= self.current_bet
        self.current_bet *= 2
        self.is_doubled = True
        card = self.deck.deal()
        self.player_hand.append(card)
        self._see(card)
        if hand_total(values(self.player_hand))[0] > 21:
            self._reveal_hole()
            self._settle()
            return self._analyze_game_state()
        return self.stand()

    def can_split(self) -> bool:
        h = self.player_hand
        return (len(h) == 2 and not self.is_split and not self.round_over
                and card_value(h[0]) == card_value(h[1]) and self.bankroll >= self.current_bet)

    def split_pair(self, original_bet: Optional[int] = None) -> List[Dict]:
        """Split once. Each hand is played by the basic-strategy chart (double after split
        allowed); split aces get one card each. Returns one result dict per hand."""
        if not self.can_split():
            return []
        bet = self.current_bet
        self.bankroll -= bet
        self.is_split = True
        up = card_value(self.dealer_hand[0])
        hands = []
        for first in self.player_hand:
            hand = [first, self.deck.deal()]
            self._see(hand[1])
            stake = bet
            if card_value(first) != 1:
                total, soft = hand_total(values(hand))
                can_dbl = self.rules.double_after_split
                while total < 21:
                    a = strategy.action(total, soft, up, can_dbl and self.bankroll >= bet)
                    if a == "S":
                        break
                    card = self.deck.deal()
                    hand.append(card)
                    self._see(card)
                    total, soft = add_card(total, soft, card_value(card))
                    if a == "D":
                        self.bankroll -= bet
                        stake = 2 * bet
                        break
                    can_dbl = False
            hands.append((hand, stake))
        self.split_hands = [h for h, _ in hands]
        self._split_stakes = [s for _, s in hands]
        self._dealer_plays()
        self._settle()
        return self.results

    def _dealer_plays(self):
        self._reveal_hole()
        hands = self.split_hands or [self.player_hand]
        if all(hand_total(values(h))[0] > 21 for h in hands):
            return
        total, soft = hand_total(values(self.dealer_hand))
        while not self.rules.dealer_stands(total, soft):
            card = self.deck.deal()
            self.dealer_hand.append(card)
            self._see(card)
            total, soft = add_card(total, soft, card_value(card))

    def _settle(self):
        """Pay every hand and record the results. Returned amounts include the stake."""
        dealer_total = hand_total(values(self.dealer_hand))[0]
        dealer_bj = is_blackjack(self.dealer_hand)
        if self.split_hands:
            hands = list(zip(self.split_hands, self._split_stakes))
        else:
            hands = [(self.player_hand, self.current_bet)]
        self.results = []
        for hand, stake in hands:
            total = hand_total(values(hand))[0]
            natural = is_blackjack(hand) and not self.split_hands
            if natural and dealer_bj:
                outcome, net = 'push', 0
            elif natural:
                outcome, net = 'blackjack', stake * self.rules.blackjack_pays
            elif dealer_bj:
                outcome, net = 'loss', -stake
            elif total > 21:
                outcome, net = 'bust', -stake
            elif dealer_total > 21 or total > dealer_total:
                outcome, net = 'win', stake
            elif total < dealer_total:
                outcome, net = 'loss', -stake
            else:
                outcome, net = 'push', 0
            returned = stake + net
            self.bankroll += returned
            self.results.append({'hand': hand, 'value': total, 'stake': stake, 'outcome': outcome,
                                 'net': net, 'returned': returned, 'dealer_value': dealer_total})
        self.round_over = True

    # -- analysis -------------------------------------------------------
    def _analyze_game_state(self) -> Dict:
        hand = self.player_hand
        up = self.dealer_hand[0]
        total, soft = hand_total(values(hand))
        unseen = self.unseen_shoe()
        tc = self.true_count()
        can_dbl = self.can_double()
        can_spl = self.can_split()

        state = {
            'player_hand': hand,
            'player_value': total,
            'player_soft': soft,
            'dealer_hand': self.dealer_hand if self.hole_revealed else [up, '??'],
            'dealer_upcard': up,
            'dealer_value': hand_total(values(self.dealer_hand if self.hole_revealed else [up]))[0],
            'running_count': self.counter.running_count,
            'true_count': round(tc, 2),
            'cards_remaining': self.deck.cards_remaining(),
            'deck_penetration': round(self.deck.penetration() * 100, 1),
            'shuffled': self.shuffled_this_round,
            'is_blackjack': is_blackjack(hand),
            'can_double': can_dbl,
            'can_split': can_spl,
            'round_over': self.round_over,
            'results': self.results,
            'betting_advice': self._get_betting_advice(tc),
            'insurance_ev': None,
            'ev': {},
        }
        if self.round_over or total >= 21:
            state.update(player_bust_probability=0.0, dealer_bust_probability=0.0,
                         basic_strategy_advice="STAND", best_action=None)
            return state
        if not self.analysis:
            state.update(player_bust_probability=round(exact.bust_probability(total, soft, unseen) * 100, 1),
                         dealer_bust_probability=None, best_action=None,
                         basic_strategy_advice=self.basic_strategy.get_advice(hand, up, can_dbl, can_spl))
            return state

        ev = self.prob_calc.analyze(hand, up, unseen, can_dbl, can_spl)
        dealer = self.prob_calc.dealer_distribution(up.rank, unseen)
        state['ev'] = {k: v for k, v in ev.items() if k != 'best'}
        state['best_action'] = ev['best'].upper()
        state['basic_strategy_advice'] = self.basic_strategy.get_advice(hand, up, can_dbl, can_spl)
        state['player_bust_probability'] = round(exact.bust_probability(total, soft, unseen) * 100, 1)
        state['dealer_bust_probability'] = round(dealer['bust'] * 100, 1)
        if card_value(up) == 1 and len(hand) == 2:
            state['insurance_ev'] = exact.insurance_ev(unseen)
        return state

    # Measured, not assumed: weighted fit of 100M simulated hands (6 decks, S17, DAS,
    # 75% penetration, basic strategy), see results/sim_6d_s17_das.json.
    EDGE_AT_TC0 = -0.0048
    EDGE_PER_TC = 0.00484

    def estimated_edge(self, true_count: float) -> float:
        return self.EDGE_AT_TC0 + self.EDGE_PER_TC * true_count

    def _get_betting_advice(self, true_count: float) -> str:
        units = self.counter.get_betting_units(true_count)
        edge = self.estimated_edge(true_count) * 100
        if edge > 0:
            return f"{units} units: the count favours you (about {edge:+.2f}% edge)"
        return f"1 unit (minimum): the house has the edge (about {edge:+.2f}%)"

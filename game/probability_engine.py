"""
Probability engine for the interactive game.

A thin adapter between the game's Card objects and the exact,
composition-dependent engine in `engine/exact.py`. Every number it returns
is computed from the cards actually left in the shoe. There are no fitted
constants or rules of thumb.
"""

from collections import Counter
from typing import Dict, Iterable, List, Optional

from engine import exact
from engine.rules import Rules
from engine.shoe import Shoe, full_shoe, hand_total, rank_to_value, remove_all
from game.card import Card


def card_value(card: Card) -> int:
    """Engine card value: 1 = ace, 10 = ten-valued."""
    return rank_to_value(card.rank)


def values(cards: Iterable[Card]) -> List[int]:
    return [card_value(c) for c in cards]


def shoe_from_cards(cards: Iterable[Card]) -> Shoe:
    counts = [0] * 10
    for c in cards:
        counts[card_value(c) - 1] += 1
    return tuple(counts)


def shoe_from_counter(remaining: Counter) -> Shoe:
    counts = [0] * 10
    for rank, n in remaining.items():
        counts[rank_to_value(rank) - 1] += n
    return tuple(counts)


class ProbabilityEngine:
    """Exact blackjack probabilities and expected values."""

    def __init__(self, rules: Rules = Rules()):
        self.rules = rules

    # -- hand arithmetic ------------------------------------------------
    def calculate_hand_value(self, hand: List[Card]) -> int:
        return hand_total(values(hand))[0]

    def is_soft(self, hand: List[Card]) -> bool:
        return hand_total(values(hand))[1]

    # -- player ---------------------------------------------------------
    def calculate_bust_probability(self, hand_value: int, remaining_cards: Counter,
                                   soft: bool = False) -> float:
        """Exact chance that one more card busts the hand (0 for a soft hand)."""
        return exact.bust_probability(hand_value, soft, shoe_from_counter(remaining_cards))

    def analyze(self, player_hand: List[Card], dealer_upcard: Card, unseen: Shoe,
                can_double: Optional[bool] = None, can_split: Optional[bool] = None) -> Dict:
        """EV of every legal action; see engine.exact.analyze."""
        return exact.analyze(values(player_hand), card_value(dealer_upcard), unseen,
                             self.rules, can_double, can_split)

    def calculate_expected_value(self, action: str, player_hand: List[Card],
                                 dealer_upcard: Card, remaining_cards: Counter) -> float:
        evs = self.analyze(player_hand, dealer_upcard, shoe_from_counter(remaining_cards))
        return evs.get(action, float("nan"))

    # -- dealer ---------------------------------------------------------
    def dealer_distribution(self, upcard_rank: str, unseen: Shoe) -> Dict:
        return exact.dealer_probabilities(unseen, rank_to_value(upcard_rank), self.rules)

    def calculate_dealer_bust_probability(self, dealer_upcard: str, remaining_cards: Counter) -> float:
        return self.dealer_distribution(dealer_upcard, shoe_from_counter(remaining_cards))["bust"]

    def calculate_dealer_final_probabilities(self, dealer_upcard: str,
                                             remaining_cards: Optional[Counter] = None) -> Dict:
        """Dealer's final-total distribution. Without remaining_cards, a full shoe minus the upcard."""
        if remaining_cards is None:
            unseen = remove_all(full_shoe(self.rules.decks), [rank_to_value(dealer_upcard)])
        else:
            unseen = shoe_from_counter(remaining_cards)
        return self.dealer_distribution(dealer_upcard, unseen)

    # -- side decisions -------------------------------------------------
    def calculate_insurance_ev(self, unseen: Shoe) -> float:
        """Exact EV per unit of insurance: positive when tens are over 1/3 of unseen cards."""
        return exact.insurance_ev(unseen)

    def calculate_card_counting_efficiency(self, remaining_cards: Counter) -> Dict[str, float]:
        total = sum(remaining_cards.values())
        high = sum(remaining_cards[r] for r in ['10', 'J', 'Q', 'K', 'A'])
        low = sum(remaining_cards[r] for r in ['2', '3', '4', '5', '6'])
        return {
            'high_card_ratio': high / total,
            'low_card_ratio': low / total,
            'neutral_card_ratio': 1 - (high + low) / total,
            'penetration': 1 - total / (52 * self.rules.decks),
            'betting_correlation': (high - low) / total,
        }

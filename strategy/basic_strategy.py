"""
Basic strategy for the interactive game.

The chart itself lives in `engine/strategy.py` (4-8 decks, S17, DAS, no
surrender) and is checked cell by cell against the exact engine in
`tests/test_engine.py`. This module adapts it to the game's Card objects.
"""

from typing import List

from engine import strategy
from engine.shoe import hand_total, rank_to_value
from game.card import Card

ADVICE = {"H": "HIT", "S": "STAND", "D": "DOUBLE DOWN", "P": "SPLIT"}


class BasicStrategy:
    """Total-dependent basic strategy (the chart a counter memorises)."""

    def get_advice(self, player_hand: List[Card], dealer_upcard: Card,
                   can_double: bool = None, can_split: bool = None) -> str:
        vals = [rank_to_value(c.rank) for c in player_hand]
        total, soft = hand_total(vals)
        if total >= 21:
            return "STAND"
        two = len(vals) == 2
        if can_double is None:
            can_double = two
        if can_split is None:
            can_split = two and vals[0] == vals[1]
        pair = vals[0] if can_split else 0
        code = strategy.action(total, soft, rank_to_value(dealer_upcard.rank), can_double, pair)
        return ADVICE[code]


class QuickStrategy:
    """Advice from a total alone (no pair information)."""

    @staticmethod
    def get_quick_advice(player_value: int, dealer_upcard: str, is_soft: bool = False,
                         can_double: bool = True) -> str:
        code = strategy.action(player_value, is_soft, rank_to_value(dealer_upcard), can_double)
        return ADVICE[code]

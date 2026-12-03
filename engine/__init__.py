"""
Exact blackjack mathematics.

engine.exact     composition-dependent EV of every action, computed by recursion
                 over the cards actually left in the shoe
engine.strategy  basic strategy chart (4-8 decks, S17, DAS, no surrender)
engine.simulate  Monte Carlo simulator: house edge, edge by true count
engine.kelly     Kelly bet sizing and risk of ruin from simulated edges

Card values are integers 1..10: 1 is the ace, 10 is any ten-valued card.
A shoe is a tuple of 10 counts, index 0 = aces ... index 9 = tens.
"""

from engine.rules import Rules
from engine.shoe import full_shoe, rank_to_value, remove

__all__ = ["Rules", "full_shoe", "rank_to_value", "remove"]

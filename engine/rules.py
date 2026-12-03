"""Table rules shared by the exact engine and the simulator."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Rules:
    decks: int = 6
    hit_soft_17: bool = False      # False = dealer stands on soft 17 (S17)
    double_after_split: bool = True
    blackjack_pays: float = 1.5    # 3:2
    dealer_peeks: bool = True      # dealer checks for blackjack under an A or 10
    late_surrender: bool = False
    penetration: float = 0.75      # fraction of the shoe dealt before the cut card

    def dealer_stands(self, total: int, soft: bool) -> bool:
        if total > 17:
            return True
        if total == 17:
            return not (soft and self.hit_soft_17)
        return False

"""
Basic strategy for 4-8 decks, dealer stands on soft 17, double after split,
no surrender. Values: 1 = ace, 10 = ten-valued card.

Actions: 'H' hit, 'S' stand, 'D' double, 'P' split.
`tests/test_engine.py` checks this chart against the exact engine's best action.
"""


def hard_action(total: int, up: int, can_double: bool) -> str:
    if total <= 8:
        return "H"
    if total == 9:
        return "D" if can_double and 3 <= up <= 6 else "H"
    if total == 10:
        return "D" if can_double and 2 <= up <= 9 else "H"
    if total == 11:
        return "D" if can_double and up != 1 else "H"
    if total == 12:
        return "S" if 4 <= up <= 6 else "H"
    if total <= 16:
        return "S" if 2 <= up <= 6 else "H"
    return "S"


def soft_action(total: int, up: int, can_double: bool) -> str:
    """total is the soft total (ace counted as 11), 12..21."""
    if total <= 14:                                   # A,A (unsplit) A,2 A,3
        return "D" if can_double and total >= 13 and up in (5, 6) else "H"
    if total <= 16:                                   # A,4 A,5
        return "D" if can_double and 4 <= up <= 6 else "H"
    if total == 17:                                   # A,6
        return "D" if can_double and 3 <= up <= 6 else "H"
    if total == 18:                                   # A,7
        if 3 <= up <= 6:
            return "D" if can_double else "S"
        return "S" if up in (2, 7, 8) else "H"
    return "S"                                        # A,8+


def pair_action(value: int, up: int) -> bool:
    """True if the pair should be split (double after split allowed)."""
    if value in (1, 8):
        return True
    if value in (5, 10):
        return False
    if value == 9:
        return up in (2, 3, 4, 5, 6, 8, 9)
    if value == 7:
        return 2 <= up <= 7
    if value == 6:
        return 2 <= up <= 6
    if value == 4:
        return up in (5, 6)
    return 2 <= up <= 7                               # 2,2 and 3,3


def action(total: int, soft: bool, up: int, can_double: bool, pair: int = 0) -> str:
    """Basic-strategy action. pair = the pair's card value when splitting is allowed, else 0."""
    if pair and pair_action(pair, up):
        return "P"
    if soft:
        return soft_action(total, up, can_double)
    return hard_action(total, up, can_double)


NAMES = {"H": "HIT", "S": "STAND", "D": "DOUBLE", "P": "SPLIT"}

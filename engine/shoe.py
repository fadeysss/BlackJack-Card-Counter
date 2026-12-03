"""Shoe representation: a tuple of 10 counts, index v-1 holds the cards of value v."""

from typing import Iterable, Tuple

Shoe = Tuple[int, ...]

ACE = 1
TEN = 10


def rank_to_value(rank: str) -> int:
    """'A' -> 1, '2'..'9' -> 2..9, '10'/'J'/'Q'/'K' -> 10."""
    if rank == "A":
        return ACE
    if rank in ("10", "J", "Q", "K"):
        return TEN
    return int(rank)


def full_shoe(decks: int) -> Shoe:
    return tuple([4 * decks] * 9 + [16 * decks])


def remove(shoe: Shoe, value: int) -> Shoe:
    i = value - 1
    if shoe[i] <= 0:
        raise ValueError(f"no card of value {value} left in the shoe")
    return shoe[:i] + (shoe[i] - 1,) + shoe[i + 1:]


def remove_all(shoe: Shoe, values: Iterable[int]) -> Shoe:
    for v in values:
        shoe = remove(shoe, v)
    return shoe


def from_ranks(ranks: Iterable[str]) -> Shoe:
    counts = [0] * 10
    for r in ranks:
        counts[rank_to_value(r) - 1] += 1
    return tuple(counts)


def add_card(total: int, soft: bool, value: int) -> Tuple[int, bool]:
    """Add a card to a hand held as (best total, soft?).

    soft means one ace is currently counted as 11.
    """
    total += value
    if soft and total > 21:
        total -= 10
        soft = False
    if value == ACE and not soft and total + 10 <= 21:
        total += 10
        soft = True
    return total, soft


def hand_total(values: Iterable[int]) -> Tuple[int, bool]:
    total, soft = 0, False
    for v in values:
        total, soft = add_card(total, soft, v)
    return total, soft

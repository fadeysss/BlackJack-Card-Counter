"""
Exact, composition-dependent blackjack expected values.

Every number here is computed by recursion over the cards that are actually
left in the shoe. Nothing is a lookup table or a fitted constant.

Conventions
-----------
* EV is in units of the original bet: +1 win, -1 loss, 0 push,
  +2/-2 for a won/lost double.
* `shoe` is the multiset of cards the player has NOT seen: the undealt cards
  plus the dealer's hole card. The engine never peeks at the hole card.
* With `dealer_peeks` (the default) and an ace or ten up, the dealer has
  already checked for blackjack, so every EV is conditioned on the dealer
  NOT having one: the hole card cannot complete a blackjack.

Exactness, and the two standard approximations
----------------------------------------------
* Stand, double, and the dealer's final-total distribution are exact for the
  given shoe.
* Hit is exact under optimal hit/stand play afterwards, with the dealer's
  distribution recomputed after every card the player draws.
* Approximation 1 (peek): the no-blackjack condition is applied to the
  dealer's hole card only. The player's own draws use the plain unseen shoe.
  The error is a fraction of a hundredth of a percent in a multi-deck shoe.
* Approximation 2 (split): the EV of a split is 2 x the EV of one post-split
  hand. The two hands are assumed not to deplete each other's cards. No
  resplits; split aces take one card each.
Both are what most published combinatorial analysers do by default.
"""

from functools import lru_cache
from typing import Dict, Optional, Sequence, Tuple

from engine.rules import Rules
from engine.shoe import ACE, TEN, Shoe, add_card, hand_total, remove

# Dealer outcomes are indexed 0..5 = final 17, 18, 19, 20, 21, bust.
BUST = 5
OUTCOMES = (17, 18, 19, 20, 21, "bust")

_CACHE_SIZE = 1 << 20


def _peek_exclusion(upcard: int, rules: Rules) -> int:
    """Hole-card value ruled out by the dealer's blackjack check, or 0."""
    if not rules.dealer_peeks:
        return 0
    if upcard == ACE:
        return TEN
    if upcard == TEN:
        return ACE
    return 0


@lru_cache(maxsize=_CACHE_SIZE)
def _dealer(shoe: Shoe, total: int, soft: bool, h17: bool, exclude: int) -> Tuple[float, ...]:
    """Distribution of the dealer's final total from (total, soft), drawing from shoe.

    exclude: a card value the next draw cannot be (used once, for the hole card).
    """
    if total > 17 or (total == 17 and not (soft and h17)):
        out = [0.0] * 6
        out[total - 17] = 1.0
        return tuple(out)

    n = sum(shoe) - (shoe[exclude - 1] if exclude else 0)
    if n <= 0:
        raise ValueError("shoe exhausted while the dealer was drawing")

    acc = [0.0] * 6
    for v in range(1, 11):
        c = shoe[v - 1]
        if c == 0 or v == exclude:
            continue
        p = c / n
        t, s = add_card(total, soft, v)
        if t > 21:
            acc[BUST] += p
            continue
        sub = _dealer(remove(shoe, v), t, s, h17, 0)
        for i in range(6):
            acc[i] += p * sub[i]
    return tuple(acc)


def dealer_distribution(shoe: Shoe, upcard: int, rules: Rules = Rules()) -> Tuple[float, ...]:
    """P(dealer finishes on 17, 18, 19, 20, 21, bust), given the upcard and the unseen shoe."""
    total, soft = hand_total([upcard])
    return _dealer(shoe, total, soft, rules.hit_soft_17, _peek_exclusion(upcard, rules))


def dealer_probabilities(shoe: Shoe, upcard: int, rules: Rules = Rules()) -> Dict:
    dist = dealer_distribution(shoe, upcard, rules)
    return {k: dist[i] for i, k in enumerate(OUTCOMES)}


def stand_ev(total: int, dist: Sequence[float]) -> float:
    """EV of standing on `total` against a dealer final-total distribution."""
    if total > 21:
        return -1.0
    bust = dist[BUST]
    if total < 17:
        return 2.0 * bust - 1.0
    k = total - 17                       # dealer index that pushes
    win = bust + sum(dist[:k])
    lose = sum(dist[k + 1:BUST])
    return win - lose


@lru_cache(maxsize=_CACHE_SIZE)
def _stand(shoe: Shoe, total: int, up: int, h17: bool, exclude: int) -> float:
    up_total, up_soft = hand_total([up])
    return stand_ev(total, _dealer(shoe, up_total, up_soft, h17, exclude))


@lru_cache(maxsize=_CACHE_SIZE)
def _hit(shoe: Shoe, total: int, soft: bool, up: int, h17: bool, exclude: int) -> float:
    """EV of taking one card, then playing hit/stand optimally."""
    n = sum(shoe)
    ev = 0.0
    for v in range(1, 11):
        c = shoe[v - 1]
        if c == 0:
            continue
        t, s = add_card(total, soft, v)
        if t > 21:
            ev -= c / n
        else:
            ev += c / n * _best_hit_stand(remove(shoe, v), t, s, up, h17, exclude)
    return ev


def _best_hit_stand(shoe: Shoe, total: int, soft: bool, up: int, h17: bool, exclude: int) -> float:
    st = _stand(shoe, total, up, h17, exclude)
    if total >= 21:
        return st
    return max(st, _hit(shoe, total, soft, up, h17, exclude))


def _double(shoe: Shoe, total: int, soft: bool, up: int, h17: bool, exclude: int) -> float:
    n = sum(shoe)
    ev = 0.0
    for v in range(1, 11):
        c = shoe[v - 1]
        if c == 0:
            continue
        t, _ = add_card(total, soft, v)
        ev += c / n * (-1.0 if t > 21 else _stand(remove(shoe, v), t, up, h17, exclude))
    return 2.0 * ev


def _split(shoe: Shoe, pair: int, up: int, rules: Rules, exclude: int) -> float:
    """2 x EV of one hand started from a single card of the pair."""
    h17 = rules.hit_soft_17
    n = sum(shoe)
    one_hand = 0.0
    start_total, start_soft = hand_total([pair])
    for v in range(1, 11):
        c = shoe[v - 1]
        if c == 0:
            continue
        rest = remove(shoe, v)
        t, s = add_card(start_total, start_soft, v)
        if pair == ACE:                       # split aces: one card, no choice
            value = _stand(rest, t, up, h17, exclude)
        else:
            value = _best_hit_stand(rest, t, s, up, h17, exclude)
            if rules.double_after_split:
                value = max(value, _double(rest, t, s, up, h17, exclude))
        one_hand += c / n * value
    return 2.0 * one_hand


def analyze(player: Sequence[int], upcard: int, shoe: Shoe, rules: Rules = Rules(),
            can_double: Optional[bool] = None, can_split: Optional[bool] = None) -> Dict:
    """EV of every legal action for the player's hand.

    player:  card values in the hand (1 = ace, 10 = ten-valued)
    upcard:  dealer upcard value
    shoe:    unseen cards (undealt + dealer hole card), as a 10-count tuple

    Returns {'stand': ev, 'hit': ev, 'double': ev?, 'split': ev?,
             'surrender': ev?, 'best': action name}.
    """
    total, soft = hand_total(player)
    h17 = rules.hit_soft_17
    exclude = _peek_exclusion(upcard, rules)
    two_cards = len(player) == 2
    if can_double is None:
        can_double = two_cards
    if can_split is None:
        can_split = two_cards and player[0] == player[1]

    evs: Dict[str, float] = {"stand": _stand(shoe, total, upcard, h17, exclude)}
    if total < 21:
        evs["hit"] = _hit(shoe, total, soft, upcard, h17, exclude)
        if can_double:
            evs["double"] = _double(shoe, total, soft, upcard, h17, exclude)
    if can_split:
        evs["split"] = _split(shoe, player[0], upcard, rules, exclude)
    if rules.late_surrender and two_cards:
        evs["surrender"] = -0.5
    evs["best"] = max((k for k in evs), key=lambda k: evs[k])
    return evs


def bust_probability(total: int, soft: bool, shoe: Shoe) -> float:
    """Exact chance that one more card busts the hand. A soft hand can never bust."""
    if soft or total <= 11:
        return 0.0
    n = sum(shoe)
    if n == 0:
        return 0.0
    over = 21 - total                      # any card value above this busts
    return sum(shoe[v - 1] for v in range(over + 1, 11)) / n


def insurance_ev(shoe: Shoe) -> float:
    """EV per unit of insurance (pays 2:1) when the dealer shows an ace.

    The hole card is one of the unseen cards, so P(ten) = tens / unseen.
    """
    n = sum(shoe)
    p_ten = shoe[TEN - 1] / n
    return 2.0 * p_ten - (1.0 - p_ten)


def clear_caches() -> None:
    for f in (_dealer, _stand, _hit):
        f.cache_clear()

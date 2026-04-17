"""
Enhanced Blackjack Game Engine with Double, Split, Blackjack 3:2, and Colored Display
"""

import random
from collections import Counter
from typing import List, Dict, Tuple
from game.card import Card  # Import from separate file
from game.card_counter import CardCounter
from game.probability_engine import ProbabilityEngine
from strategy.basic_strategy import BasicStrategy

class Deck:
    """Card deck with counting support and enhanced functionality"""
    
    def __init__(self, num_decks: int = 1):
        self.num_decks = num_decks
        self.cards = []
        self.discarded = []
        self._create_deck()
        self.shuffle()
    
    def _create_deck(self):
        """Create multiple decks of cards"""
        for _ in range(self.num_decks):
            for suit in Card.SUITS:
                for rank in Card.RANKS:
                    self.cards.append(Card(rank, suit))
    
    def shuffle(self):
        """Shuffle the deck"""
        random.shuffle(self.cards)
    
    def deal(self) -> Card:
        """Deal a card from the deck"""
        if not self.cards:
            self.reshuffle()
        card = self.cards.pop()
        self.discarded.append(card)
        return card
    
    def reshuffle(self):
        """Reshuffle discarded cards back into deck"""
        self.cards.extend(self.discarded)
        self.discarded = []
        self.shuffle()
    
    def cards_remaining(self) -> int:
        """Get number of cards remaining in deck"""
        return len(self.cards)
    
    def penetration(self) -> float:
        """Calculate deck penetration percentage"""
        total_cards = self.num_decks * 52
        return (total_cards - self.cards_remaining()) / total_cards

class BlackjackGame:
    """Complete blackjack game with all features including double, split, and blackjack detection"""
    
    def __init__(self, num_decks: int = 6, starting_bankroll: int = 1000):
        self.num_decks = num_decks
        self.deck = Deck(num_decks)
        self.counter = CardCounter()
        self.prob_calc = ProbabilityEngine()
        self.basic_strategy = BasicStrategy()
        self.player_hand = []
        self.dealer_hand = []
        self.split_hands = []  # For split functionality
        self.current_split_hand = 0
        self.bankroll = starting_bankroll
        self.current_bet = 0
        self.is_doubled = False
        self.is_split = False
    
    def play_round(self, bet_amount: int) -> Dict:
        """Play a complete round with blackjack detection"""
        self.current_bet = bet_amount
        self.is_doubled = False
        self.is_split = False
        
        # Deal initial cards
        self.player_hand = [self.deck.deal(), self.deck.deal()]
        self.dealer_hand = [self.deck.deal(), self.deck.deal()]
        
        # Update count
        for card in self.player_hand + self.dealer_hand:
            self.counter.update_count(card)
        
        # Check for blackjack
        is_blackjack = self._is_blackjack(self.player_hand)
        
        # Analyze game state
        game_state = self._analyze_game_state()
        game_state['is_blackjack'] = is_blackjack
        
        if is_blackjack:
            game_state['basic_strategy_advice'] = "BLACKJACK!"
        
        return game_state
    
    def _is_blackjack(self, hand: List[Card]) -> bool:
        """Check if hand is blackjack (Ace + 10-value card)"""
        if len(hand) != 2:
            return False
        
        values = sorted([card.value for card in hand])
        return values == [10, 11]  # 10 and Ace
    
    def double_down(self) -> Dict:
        """Double down functionality - hit once and stand"""
        if len(self.player_hand) != 2:
            return self._analyze_game_state()
        
        # Take exactly one more card
        new_card = self.deck.deal()
        self.player_hand.append(new_card)
        self.counter.update_count(new_card)
        
        self.is_doubled = True
        
        # Automatically stand after doubling
        return self.stand()
    
    def split_pair(self, original_bet: int) -> List[Tuple[List[Card], Dict]]:
        """Split pair functionality"""
        if len(self.player_hand) != 2:
            return []
        
        if self.player_hand[0].rank != self.player_hand[1].rank:
            return []
        
        if self.player_hand[0].rank == 'A' and len(self.player_hand) > 2:
            return []  # Some rules don't allow resplitting aces
        
        self.is_split = True
        
        # Create two hands
        hand1 = [self.player_hand[0], self.deck.deal()]
        hand2 = [self.player_hand[1], self.deck.deal()]
        
        # Update count for new cards
        for card in [hand1[1], hand2[1]]:
            self.counter.update_count(card)
        
        results = []
        
        # Play out first hand
        result1 = self._play_split_hand(hand1, original_bet)
        results.append((hand1, result1))
        
        # Play out second hand
        result2 = self._play_split_hand(hand2, original_bet)
        results.append((hand2, result2))
        
        return results
    
    def _play_split_hand(self, hand: List[Card], bet: int) -> Dict:
        """Play out a split hand"""
        self.player_hand = hand
        game_state = self._analyze_game_state()
        
        # Auto-play basic strategy for split hands (simplified)
        while game_state['player_value'] < 17:
            game_state = self.hit()
            if game_state['player_value'] > 21:
                break
        
        # Final stand
        game_state = self.stand()
        
        return {
            'outcome': self._determine_split_outcome(game_state),
            'dealer_value': self.prob_calc.calculate_hand_value(self.dealer_hand),
            'winnings': self._calculate_split_winnings(game_state, bet)
        }
    
    def _determine_split_outcome(self, game_state: Dict) -> str:
        """Determine outcome for split hand"""
        player_value = game_state['player_value']
        dealer_value = self.prob_calc.calculate_hand_value(self.dealer_hand)
        
        if player_value > 21:
            return 'loss'
        elif dealer_value > 21:
            return 'win'
        elif player_value > dealer_value:
            return 'win'
        elif player_value < dealer_value:
            return 'loss'
        else:
            return 'push'
    
    def _calculate_split_winnings(self, game_state: Dict, bet: int) -> int:
        """Calculate winnings for split hand"""
        outcome = self._determine_split_outcome(game_state)
        
        if outcome == 'win':
            return bet * 2
        elif outcome == 'push':
            return bet
        else:
            return 0
    
    def hit(self) -> Dict:
        """Player takes a hit"""
        new_card = self.deck.deal()
        self.player_hand.append(new_card)
        self.counter.update_count(new_card)
        return self._analyze_game_state()
    
    def stand(self) -> Dict:
        """Player stands, dealer plays out hand"""
        # Dealer hits until 17 or more
        while self.prob_calc.calculate_hand_value(self.dealer_hand) < 17:
            new_card = self.deck.deal()
            self.dealer_hand.append(new_card)
            self.counter.update_count(new_card)
        
        return self._analyze_game_state()
    
    def _analyze_game_state(self) -> Dict:
        """Enhanced game state analysis"""
        player_value = self.prob_calc.calculate_hand_value(self.player_hand)
        dealer_upcard = self.dealer_hand[0]
        dealer_value = self.prob_calc.calculate_hand_value([dealer_upcard])
        
        # Calculate true count
        cards_remaining = self.deck.cards_remaining()
        decks_remaining = cards_remaining / 52
        true_count = self.counter.get_true_count(decks_remaining)
        
        # Get strategy advice
        advice = self.basic_strategy.get_advice(self.player_hand, dealer_upcard)
        
        # Check for blackjack
        is_blackjack = self._is_blackjack(self.player_hand)
        
        # Bust probabilities
        remaining_cards = self._get_remaining_cards()
        player_bust_prob = self.prob_calc.calculate_bust_probability(player_value, remaining_cards)
        dealer_bust_prob = self.prob_calc.calculate_dealer_bust_probability(dealer_upcard.rank, remaining_cards)
        
        return {
            'player_hand': self.player_hand,
            'player_value': player_value,
            'dealer_hand': [self.dealer_hand[0], '??'],
            'dealer_upcard': dealer_upcard,
            'dealer_value': dealer_value,
            'running_count': self.counter.running_count,
            'true_count': round(true_count, 2),
            'cards_remaining': cards_remaining,
            'deck_penetration': round(self.deck.penetration() * 100, 1),
            'player_bust_probability': round(player_bust_prob * 100, 1),
            'dealer_bust_probability': round(dealer_bust_prob * 100, 1),
            'basic_strategy_advice': advice,
            'betting_advice': self._get_betting_advice(true_count),
            'is_blackjack': is_blackjack,
            'can_double': len(self.player_hand) == 2 and not self.is_doubled,
            'can_split': len(self.player_hand) == 2 and self.player_hand[0].rank == self.player_hand[1].rank and not self.is_split
        }
    
    def _get_remaining_cards(self) -> Counter:
        """Get count of remaining cards in deck"""
        remaining = Counter()
        for card in self.deck.cards:
            remaining[card.rank] += 1
        return remaining
    
    def _get_betting_advice(self, true_count: float) -> str:
        """Betting advice based on true count"""
        if true_count >= 5:
            return "MAX BET - Very favorable!"
        elif true_count >= 3:
            return "LARGE BET - Favorable conditions"
        elif true_count >= 1:
            return "MEDIUM BET - Slightly favorable"
        elif true_count >= -1:
            return "MINIMUM BET - Neutral conditions"
        else:
            return "MINIMUM BET - Unfavorable conditions"
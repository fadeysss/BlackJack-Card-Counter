"""
Basic Blackjack Strategy Charts
Complete basic strategy for all possible hands
"""

from typing import List, Tuple
from game.blackjack_game import Card

class BasicStrategy:
    """Complete basic strategy implementation"""
    
    def __init__(self):
        # Hard total strategy table
        self.hard_strategy = self._create_hard_strategy()
        
        # Soft total strategy table  
        self.soft_strategy = self._create_soft_strategy()
        
        # Pair splitting strategy table
        self.pair_strategy = self._create_pair_strategy()
    
    def _create_hard_strategy(self) -> dict:
        """Create hard total strategy table"""
        strategy = {}
        
        # Player hard totals 5-11
        for player_total in range(5, 12):
            for dealer_card in self._get_dealer_cards():
                strategy[(player_total, dealer_card)] = 'HIT'
        
        # Player hard totals 12-16
        hard_totals = [12, 13, 14, 15, 16]
        for total in hard_totals:
            for dealer_card in self._get_dealer_cards():
                if dealer_card in ['2', '3', '4', '5', '6']:
                    strategy[(total, dealer_card)] = 'STAND'
                else:
                    strategy[(total, dealer_card)] = 'HIT'
        
        # Player hard totals 17-21
        for total in range(17, 22):
            for dealer_card in self._get_dealer_cards():
                strategy[(total, dealer_card)] = 'STAND'
        
        return strategy
    
    def _create_soft_strategy(self) -> dict:
        """Create soft total strategy table"""
        strategy = {}
        
        # Soft 13-15
        for total in [13, 14, 15]:
            for dealer_card in self._get_dealer_cards():
                strategy[(total, dealer_card)] = 'HIT'
        
        # Soft 16-18
        for total in [16, 17, 18]:
            for dealer_card in self._get_dealer_cards():
                if dealer_card in ['2', '3', '4', '5', '6']:
                    if total == 18:
                        strategy[(total, dealer_card)] = 'STAND'
                    else:
                        strategy[(total, dealer_card)] = 'DOUBLE'  # Simplified
                else:
                    if total == 18:
                        strategy[(total, dealer_card)] = 'STAND'
                    else:
                        strategy[(total, dealer_card)] = 'HIT'
        
        # Soft 19-21
        for total in [19, 20, 21]:
            for dealer_card in self._get_dealer_cards():
                strategy[(total, dealer_card)] = 'STAND'
        
        return strategy
    
    def _create_pair_strategy(self) -> dict:
        """Create pair splitting strategy table"""
        strategy = {}
        
        for dealer_card in self._get_dealer_cards():
            # Always split aces and eights
            strategy[('A', 'A', dealer_card)] = 'SPLIT'
            strategy[(8, 8, dealer_card)] = 'SPLIT'
            
            # Never split tens and fives
            strategy[(10, 10, dealer_card)] = 'STAND'
            strategy[(5, 5, dealer_card)] = 'DOUBLE'  # Treat as hard 10
            
            # Other pairs
            for pair in [2, 3, 4, 6, 7, 9]:
                if dealer_card in ['2', '3', '4', '5', '6']:
                    strategy[(pair, pair, dealer_card)] = 'SPLIT'
                else:
                    strategy[(pair, pair, dealer_card)] = 'HIT'
        
        return strategy
    
    def _get_dealer_cards(self) -> List[str]:
        """Get all possible dealer upcards"""
        return ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
    
    def get_advice(self, player_hand: List[Card], dealer_upcard: Card) -> str:
        """Get basic strategy advice for any hand"""
        # Check for pairs first
        if len(player_hand) == 2 and player_hand[0].rank == player_hand[1].rank:
            advice = self._get_pair_advice(player_hand, dealer_upcard)
            if advice != 'FOLLOW_HARD_STRATEGY':
                return advice
        
        # Check for soft hands
        if self._has_ace(player_hand):
            advice = self._get_soft_advice(player_hand, dealer_upcard)
            if advice:
                return advice
        
        # Use hard total strategy
        return self._get_hard_advice(player_hand, dealer_upcard)
    
    def _get_hard_advice(self, player_hand: List[Card], dealer_upcard: Card) -> str:
        """Get advice for hard totals"""
        player_value = sum(card.value for card in player_hand)
        
        # Adjust for aces if necessary
        player_value = self._adjust_for_aces(player_value, player_hand)
        
        key = (player_value, dealer_upcard.rank)
        return self.hard_strategy.get(key, 'HIT')
    
    def _get_soft_advice(self, player_hand: List[Card], dealer_upcard: Card) -> str:
        """Get advice for soft totals"""
        # Calculate soft total
        soft_total = self._calculate_soft_total(player_hand)
        key = (soft_total, dealer_upcard.rank)
        
        advice = self.soft_strategy.get(key)
        return advice if advice else self._get_hard_advice(player_hand, dealer_upcard)
    
    def _get_pair_advice(self, player_hand: List[Card], dealer_upcard: Card) -> str:
        """Get advice for pairs"""
        if len(player_hand) != 2:
            return 'FOLLOW_HARD_STRATEGY'
        
        pair_rank = player_hand[0].rank
        dealer_rank = dealer_upcard.rank
        
        # Convert face cards to numeric values for strategy lookup
        if pair_rank in ['J', 'Q', 'K']:
            pair_value = 10
        elif pair_rank == 'A':
            pair_value = 'A'
        else:
            pair_value = int(pair_rank)
        
        key = (pair_value, pair_value, dealer_rank)
        advice = self.pair_strategy.get(key)
        
        if advice == 'SPLIT':
            return "SPLIT"
        elif advice == 'DOUBLE':
            return "DOUBLE DOWN"
        else:
            return 'FOLLOW_HARD_STRATEGY'
    
    def _has_ace(self, hand: List[Card]) -> bool:
        """Check if hand contains an ace"""
        return any(card.rank == 'A' for card in hand)
    
    def _calculate_soft_total(self, hand: List[Card]) -> int:
        """Calculate soft hand total (with ace as 11)"""
        total = 0
        aces = 0
        
        for card in hand:
            if card.rank == 'A':
                total += 11
                aces += 1
            else:
                total += card.value
        
        # If we bust, convert aces to 1
        while total > 21 and aces > 0:
            total -= 10
            aces -= 1
        
        return total if aces > 0 else 0  # Return 0 if not soft hand
    
    def _adjust_for_aces(self, total: int, hand: List[Card]) -> int:
        """Adjust total for aces if necessary"""
        # This is a simplified version - in real implementation
        # you'd properly handle ace valuation
        return total

# Simplified basic strategy for quick reference
class QuickStrategy:
    """Simplified basic strategy for quick decisions"""
    
    @staticmethod
    def get_quick_advice(player_value: int, dealer_upcard: str, is_soft: bool = False) -> str:
        """Get quick basic strategy advice"""
        if is_soft:
            return QuickStrategy._soft_strategy(player_value, dealer_upcard)
        else:
            return QuickStrategy._hard_strategy(player_value, dealer_upcard)
    
    @staticmethod
    def _hard_strategy(player_value: int, dealer_upcard: str) -> str:
        """Hard total strategy"""
        if player_value <= 11:
            return "HIT"
        elif player_value == 12:
            return "STAND" if dealer_upcard in ['4', '5', '6'] else "HIT"
        elif 13 <= player_value <= 16:
            return "STAND" if dealer_upcard in ['2', '3', '4', '5', '6'] else "HIT"
        else:  # 17+
            return "STAND"
    
    @staticmethod
    def _soft_strategy(player_value: int, dealer_upcard: str) -> str:
        """Soft total strategy"""
        if player_value <= 17:
            return "HIT"
        elif player_value == 18:
            return "STAND" if dealer_upcard in ['2', '7', '8'] else "HIT"
        else:  # 19+
            return "STAND"
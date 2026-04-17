"""
Dedicated Card Counting Module
Hi-Lo system with advanced features
"""

from typing import List, Dict
from collections import Counter
from game.card import Card  # Import from separate file

class CardCounter:
    """Advanced Hi-Lo card counting implementation"""
    
    # Hi-Lo card values
    HI_LO_VALUES = {
        '2': 1, '3': 1, '4': 1, '5': 1, '6': 1,
        '7': 0, '8': 0, '9': 0,
        '10': -1, 'J': -1, 'Q': -1, 'K': -1, 'A': -1
    }
    
    def __init__(self):
        self.running_count = 0
        self.cards_seen = []
        self.count_history = []
        self.betting_units = 1
    
    def update_count(self, card: Card):
        """Update running count with new card"""
        self.running_count += self.HI_LO_VALUES[card.rank]
        self.cards_seen.append(card)
        self.count_history.append(self.running_count)
    
    def get_true_count(self, decks_remaining: float) -> float:
        """Calculate true count by normalizing for decks remaining"""
        if decks_remaining <= 0:
            return 0.0
        
        true_count = self.running_count / decks_remaining
        
        # Round to nearest 0.5 for practical use
        return round(true_count * 2) / 2
    
    def get_betting_units(self, true_count: float, min_bet: int = 1) -> int:
        """Calculate betting units based on true count"""
        if true_count <= 1:
            return min_bet
        elif true_count <= 2:
            return min_bet * 2
        elif true_count <= 3:
            return min_bet * 4
        elif true_count <= 4:
            return min_bet * 8
        else:
            return min_bet * 12  # Maximum spread
    
    def reset(self):
        """Reset counter for new shoe"""
        self.running_count = 0
        self.cards_seen = []
        self.count_history = []
        self.betting_units = 1
    
    def get_count_statistics(self) -> Dict:
        """Get detailed counting statistics"""
        if not self.count_history:
            return {}
        
        return {
            'current_running_count': self.running_count,
            'max_count': max(self.count_history),
            'min_count': min(self.count_history),
            'average_count': sum(self.count_history) / len(self.count_history),
            'cards_seen': len(self.cards_seen),
            'positive_counts': sum(1 for count in self.count_history if count > 0),
            'negative_counts': sum(1 for count in self.count_history if count < 0)
        }
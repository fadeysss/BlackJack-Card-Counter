"""
Card class - separate file to avoid circular imports
"""

class Card:
    """Playing card with colored display and enhanced features"""
    RANKS = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']
    SUITS = ['♠', '♥', '♦', '♣']
    RED_SUITS = ['♥', '♦']  # Red suits for coloring
    
    def __init__(self, rank: str, suit: str):
        self.rank = rank
        self.suit = suit
        self.value = self._get_value()
        self.is_red = suit in self.RED_SUITS  # For color coding
    
    def _get_value(self) -> int:
        """Get blackjack value of card"""
        if self.rank in ['J', 'Q', 'K']:
            return 10
        elif self.rank == 'A':
            return 11
        else:
            return int(self.rank)
    
    def __str__(self):
        return f"{self.rank}{self.suit}"
    
    def __repr__(self):
        return f"Card('{self.rank}', '{self.suit}')"
    
    def get_colored_display(self):
        """Get colored display of card"""
        if self.is_red:
            return f"\033[91m{self.rank}{self.suit}\033[0m"  # Red for hearts/diamonds
        else:
            return f"{self.rank}{self.suit}"  # Default color for spades/clubs
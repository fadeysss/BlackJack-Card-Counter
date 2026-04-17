"""
Advanced Probability Calculations for Blackjack
"""

import math
from collections import Counter
from typing import List, Dict, Tuple
from game.card import Card  # Add this import
from game.blackjack_game import Card

class ProbabilityEngine:
    """Advanced probability calculations for blackjack"""
    
    def __init__(self):
        # Dealer bust probabilities (approximate)
        self.dealer_bust_probs = {
            '2': 0.353, '3': 0.374, '4': 0.388, '5': 0.415, '6': 0.420,
            '7': 0.262, '8': 0.238, '9': 0.228, '10': 0.228, 'J': 0.228,
            'Q': 0.228, 'K': 0.228, 'A': 0.173
        }
        
        # Card removal effects (simplified)
        self.removal_effects = self._initialize_removal_effects()
        
    def calculate_hand_value(self, hand: List[Card]) -> int:
        """Calculate optimal hand value considering aces"""
        value = 0
        aces = 0
        
        for card in hand:
            value += card.value
            if card.rank == 'A':
                aces += 1
        
        # Adjust for aces if necessary
        while value > 21 and aces > 0:
            value -= 10
            aces -= 1
        
        return value
    def _initialize_removal_effects(self) -> Dict[str, float]:
        """Initialize card removal effects on probabilities"""
        # Simplified effects - positive means good for player
        effects = {
            '2': -0.005, '3': -0.006, '4': -0.007, '5': -0.008, '6': -0.006,
            '7': -0.002, '8': 0.000, '9': 0.002, '10': 0.005,
            'J': 0.005, 'Q': 0.005, 'K': 0.005, 'A': 0.008
        }
        return effects
    
    def calculate_bust_probability(self, hand_value: int, remaining_cards: Counter) -> float:
        """Calculate exact probability of busting when hitting"""
        if hand_value >= 21:
            return 0.0
        
        total_cards = sum(remaining_cards.values())
        if total_cards == 0:
            return 0.0
        
        # Calculate bust cards
        bust_cards = 0
        bust_threshold = 21 - hand_value
        
        for card_rank, count in remaining_cards.items():
            card_value = self._get_card_value(card_rank)
            if card_value > bust_threshold:
                bust_cards += count
            elif card_value == 11 and bust_threshold < 11:  # Ace case
                # Ace can count as 1 or 11 - only bust if both values bust
                if hand_value + 11 > 21 and hand_value + 1 > 21:
                    bust_cards += count
        
        return bust_cards / total_cards
    
    def calculate_dealer_bust_probability(self, dealer_upcard: str, remaining_cards: Counter) -> float:
        """Calculate dealer bust probability considering remaining cards"""
        base_prob = self.dealer_bust_probs.get(dealer_upcard, 0.228)
        
        # Adjust for card removal effects
        adjustment = 0.0
        for card_rank, count in remaining_cards.items():
            if count > 0:
                effect = self.removal_effects.get(card_rank, 0.0)
                proportion = count / sum(remaining_cards.values())
                adjustment += effect * proportion
        
        return max(0.0, min(1.0, base_prob + adjustment))
    
    def calculate_player_advantage(self, true_count: float) -> float:
        """Calculate player's advantage based on true count"""
        # Simplified advantage calculation
        # Each point of true count is worth about 0.5% advantage
        base_advantage = -0.005  # House edge with basic strategy
        count_advantage = true_count * 0.005
        
        return base_advantage + count_advantage
    
    def calculate_insurance_ev(self, true_count: float) -> float:
        """Calculate expected value of insurance bet"""
        # Insurance is favorable when true count >= 3
        if true_count >= 3:
            # Rough EV calculation
            prob_ten = 0.307 + (true_count * 0.01)  # Approximate
            return (prob_ten * 2) - 1  # 2:1 payout
        else:
            return -0.076  # House edge on insurance
    
    def calculate_expected_value(self, action: str, player_hand: List[Card], 
                               dealer_upcard: Card, remaining_cards: Counter) -> float:
        """Calculate expected value of different actions"""
        player_value = self._calculate_hand_value(player_hand)
        dealer_rank = dealer_upcard.rank
        
        if action == 'stand':
            return self._calculate_stand_ev(player_value, dealer_rank, remaining_cards)
        elif action == 'hit':
            return self._calculate_hit_ev(player_value, dealer_rank, remaining_cards)
        elif action == 'double':
            return self._calculate_double_ev(player_value, dealer_rank, remaining_cards)
        else:
            return 0.0
    
    def _calculate_stand_ev(self, player_value: int, dealer_rank: str, remaining_cards: Counter) -> float:
        """Calculate EV of standing"""
        if player_value > 21:
            return -1.0  # Player loses if busted
        
        dealer_bust_prob = self.calculate_dealer_bust_probability(dealer_rank, remaining_cards)
        
        # Simplified EV calculation
        win_prob = dealer_bust_prob
        lose_prob = 1 - dealer_bust_prob
        push_prob = 0.05  # Approximate push probability
        
        return (win_prob * 1.0) + (push_prob * 0.0) + (lose_prob * -1.0)
    
    def _calculate_hit_ev(self, player_value: int, dealer_rank: str, remaining_cards: Counter) -> float:
        """Calculate EV of hitting (simplified)"""
        bust_prob = self.calculate_bust_probability(player_value, remaining_cards)
        
        if bust_prob > 0.5:
            return -0.5  # Negative EV if high bust probability
        else:
            return 0.1   # Positive EV if low bust probability
    
    def _calculate_double_ev(self, player_value: int, dealer_rank: str, remaining_cards: Counter) -> float:
        """Calculate EV of doubling down"""
        # Simplified - typically 1.5x to 2x the hit EV
        hit_ev = self._calculate_hit_ev(player_value, dealer_rank, remaining_cards)
        return hit_ev * 1.8  # Approximate double down multiplier
    
    def _calculate_hand_value(self, hand: List[Card]) -> int:
        """Calculate optimal hand value"""
        value = 0
        aces = 0
        
        for card in hand:
            value += card.value
            if card.rank == 'A':
                aces += 1
        
        while value > 21 and aces > 0:
            value -= 10
            aces -= 1
        
        return value
    
    def _get_card_value(self, rank: str) -> int:
        """Get blackjack value for card rank"""
        if rank in ['J', 'Q', 'K']:
            return 10
        elif rank == 'A':
            return 11
        else:
            return int(rank)
    
    def calculate_dealer_final_probabilities(self, dealer_upcard: str) -> Dict[int, float]:
        """Calculate probability distribution of dealer's final hand"""
        # Simplified dealer outcome probabilities
        probabilities = {
            17: 0.145, 18: 0.137, 19: 0.134, 20: 0.176, 21: 0.074,
            'bust': 0.284, 'blackjack': 0.048 if dealer_upcard in ['10', 'J', 'Q', 'K', 'A'] else 0.0
        }
        
        # Adjust slightly based on upcard
        if dealer_upcard in ['2', '3', '4', '5', '6']:
            probabilities['bust'] += 0.02
        elif dealer_upcard in ['9', '10', 'J', 'Q', 'K', 'A']:
            probabilities[21] += 0.01
        
        return probabilities
    
    def calculate_card_counting_efficiency(self, remaining_cards: Counter) -> Dict[str, float]:
        """Calculate efficiency metrics for card counting"""
        total_cards = sum(remaining_cards.values())
        
        # Calculate proportions
        high_cards = sum(remaining_cards[rank] for rank in ['10', 'J', 'Q', 'K', 'A'])
        low_cards = sum(remaining_cards[rank] for rank in ['2', '3', '4', '5', '6'])
        neutral_cards = sum(remaining_cards[rank] for rank in ['7', '8', '9'])
        
        return {
            'high_card_ratio': high_cards / total_cards,
            'low_card_ratio': low_cards / total_cards,
            'neutral_card_ratio': neutral_cards / total_cards,
            'penetration': 1 - (total_cards / (52 * 6)),  # Assuming 6 decks
            'betting_correlation': (high_cards - low_cards) / total_cards
        }
    def calculate_hand_value(self, hand: List[Card]) -> int:
        """Calculate optimal hand value considering aces"""
        value = 0
        aces = 0
        
        for card in hand:
            value += card.value
            if card.rank == 'A':
                aces += 1
        
        # Adjust for aces if necessary
        while value > 21 and aces > 0:
            value -= 10
            aces -= 1
        
        return value
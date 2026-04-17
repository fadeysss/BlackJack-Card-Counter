"""
Advanced Blackjack Strategy - Illustrious 18 and Fab 4
"""
from config.settings import AdvancedConfig
from typing import List
from game.blackjack_game import Card

class AdvancedStrategy:
    """Advanced strategy deviations and betting"""
    
    @staticmethod
    def get_deviation_advice(player_hand: List[Card], dealer_upcard: Card, true_count: float) -> str:
        """Get strategy deviation based on true count"""
        player_value = sum(card.value for card in player_hand)
        dealer_rank = dealer_upcard.rank
        
        # Check Illustrious 18 deviations
        deviation = AdvancedStrategy._check_illustrious_18(player_value, dealer_rank, true_count)
        if deviation:
            return deviation
        
        # Check surrender opportunities
        surrender = AdvancedStrategy._check_surrender(player_value, dealer_rank, true_count)
        if surrender:
            return surrender
        
        return "Follow basic strategy"
    
    @staticmethod
    def _check_illustrious_18(player_value: int, dealer_rank: str, true_count: float) -> str:
        """Check for Illustrious 18 deviations"""
        indices = AdvancedConfig.ILLUSTRIOUS_18
        
        # 16 vs 10
        if player_value == 16 and dealer_rank == '10' and true_count >= indices['16_vs_10']:
            return "STAND - 16 vs 10 (Illustrious 18)"
        
        # 15 vs 10  
        if player_value == 15 and dealer_rank == '10' and true_count >= indices['15_vs_10']:
            return "STAND - 15 vs 10 (Illustrious 18)"
        
        # 12 vs 3
        if player_value == 12 and dealer_rank == '3' and true_count >= indices['12_vs_3']:
            return "STAND - 12 vs 3 (Illustrious 18)"
        
        # 12 vs 2
        if player_value == 12 and dealer_rank == '2' and true_count >= indices['12_vs_2']:
            return "STAND - 12 vs 2 (Illustrious 18)"
        
        return ""
    
    @staticmethod
    def _check_surrender(player_value: int, dealer_rank: str, true_count: float) -> str:
        """Check surrender opportunities"""
        surrender_indices = AdvancedConfig.FAB_4_SURRENDER
        
        # 15 vs 10
        if player_value == 15 and dealer_rank == '10' and true_count >= surrender_indices['15_vs_10']:
            return "SURRENDER - 15 vs 10 (Fab 4)"
        
        # 14 vs 10
        if player_value == 14 and dealer_rank == '10' and true_count >= surrender_indices['14_vs_10']:
            return "SURRENDER - 14 vs 10 (Fab 4)"
        
        return ""
    
    @staticmethod
    def calculate_betting_spread(true_count: float, min_bet: int, max_bet: int) -> int:
        """Calculate optimal bet size"""
        if true_count <= 1:
            return min_bet
        elif true_count == 2:
            return min( min_bet * 2, max_bet )
        elif true_count == 3:
            return min( min_bet * 4, max_bet )
        elif true_count == 4:
            return min( min_bet * 8, max_bet )
        else:
            return max_bet
    
    @staticmethod
    def should_take_insurance(true_count: float) -> bool:
        """Determine if insurance is favorable"""
        return true_count >= AdvancedConfig.ILLUSTRIOUS_18['insurance']
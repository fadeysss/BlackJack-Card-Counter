"""
Configuration Settings for Blackjack Card Counter
"""

class BlackjackConfig:
    """Main configuration settings"""
    
    # Game settings
    DEFAULT_DECKS = 6
    MIN_DECKS = 1
    MAX_DECKS = 8
    MIN_BET = 5
    MAX_BET = 500
    STARTING_BANKROLL = 1000
    
    # Betting strategy
    BETTING_SPREAD = {
        'negative_count': 1,    # Minimum bet when count negative
        'neutral_count': 1,     # Minimum bet when count 0-1  
        'positive_count_2': 2,  # 2x minimum when count 2
        'positive_count_3': 4,  # 4x minimum when count 3
        'positive_count_4': 8,  # 8x minimum when count 4+
    }
    
    # Strategy settings
    USE_BASIC_STRATEGY = True
    USE_DEVIATIONS = True
    HIT_SOFT_17 = False  # Dealer stands on soft 17
    
    # Risk management
    STOP_LOSS_PERCENTAGE = 0.20  # Stop when 20% lost
    WIN_GOAL_PERCENTAGE = 0.50   # Stop when 50% profit
    MAX_BET_PERCENTAGE = 0.05    # Max 5% of bankroll per bet

class AdvancedConfig:
    """Advanced strategy settings"""
    
    # Illustrious 18 index numbers
    ILLUSTRIOUS_18 = {
        'insurance': 3,
        '16_vs_10': 0,
        '15_vs_10': 4,
        '12_vs_3': 2,
        '12_vs_2': 3,
        '11_vs_ace': 1,
        '10_vs_10': 4,
        '10_vs_ace': 4,
        '9_vs_7': 3,
        '16_vs_9': 5,
        '13_vs_2': -1,
        '12_vs_4': 0,
        '12_vs_5': -2,
        '12_vs_6': -1,
        '13_vs_3': -2
    }
    
    # Fab 4 surrender indices
    FAB_4_SURRENDER = {
        '14_vs_10': 3,
        '15_vs_10': 0,
        '15_vs_9': 2,
        '15_vs_ace': 1
    }
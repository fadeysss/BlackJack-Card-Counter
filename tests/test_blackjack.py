"""
Complete Test Suite for Blackjack Card Counter
Run with: python -m pytest tests/test_blackjack.py -v
"""

import unittest
import sys
import os

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from game.blackjack_game import Card, Deck, CardCounter, BlackjackGame
from analytics.statistics_tracker import StatisticsTracker
from strategy.advanced_strategy import AdvancedStrategy

class TestBlackjackSystem(unittest.TestCase):
    """Comprehensive tests for the blackjack system"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.game = BlackjackGame(num_decks=1, starting_bankroll=1000)
        self.counter = CardCounter()
        self.stats = StatisticsTracker()
    
    def test_card_creation(self):
        """Test card creation and values"""
        card = Card('A', '♠')
        self.assertEqual(card.rank, 'A')
        self.assertEqual(card.suit, '♠')
        self.assertEqual(card.value, 11)
        
        card = Card('K', '♥')
        self.assertEqual(card.value, 10)
        
        card = Card('5', '♦')
        self.assertEqual(card.value, 5)
    
    def test_deck_functionality(self):
        """Test deck operations"""
        deck = Deck(1)
        self.assertEqual(len(deck.cards), 52)
        
        card = deck.deal()
        self.assertEqual(len(deck.cards), 51)
        self.assertIn(card, deck.discarded)
        
        penetration = deck.penetration()
        self.assertGreater(penetration, 0)
        self.assertLess(penetration, 1)
    
    def test_card_counting(self):
        """Test Hi-Lo card counting"""
        # Test low cards (+1)
        for rank in ['2', '3', '4', '5', '6']:
            self.counter.update_count(Card(rank, '♠'))
        self.assertEqual(self.counter.running_count, 5)
        
        # Test high cards (-1)
        for rank in ['10', 'J', 'Q', 'K', 'A']:
            self.counter.update_count(Card(rank, '♠'))
        self.assertEqual(self.counter.running_count, 0)  # 5 - 5 = 0
        
        # Test true count
        self.counter.update_count(Card('2', '♠'))
        true_count = self.counter.get_true_count(2.0)
        self.assertEqual(true_count, 0.5)  # running count 1 over 2 decks
    
    def test_blackjack_game(self):
        """Test complete game functionality"""
        # Play a round
        game_state = self.game.play_round(bet_amount=10)
        
        # Verify game state
        self.assertIn('player_hand', game_state)
        self.assertIn('dealer_upcard', game_state)
        self.assertIn('player_value', game_state)
        self.assertIn('basic_strategy_advice', game_state)
        self.assertIn('true_count', game_state)
        
        # Verify hand sizes
        self.assertEqual(len(game_state['player_hand']), 2)
        self.assertGreater(game_state['player_value'], 0)
        self.assertLessEqual(game_state['player_value'], 21)
    
    def test_statistics_tracking(self):
        """Test statistics tracking"""
        # Record some hands
        self.stats.record_hand_start(2.5, 20, ["A", "9"], "6", 0.75)
        self.stats.record_hand_result('win', 20, 20, 16)
        
        self.stats.record_hand_start(-1.5, 10, ["10", "6"], "A", 0.80)
        self.stats.record_hand_result('loss', 0, 16, 20)
        
        # Check statistics
        stats = self.stats.get_session_stats()
        self.assertEqual(stats['total_hands'], 2)
        self.assertEqual(stats['win_rate'], 50.0)
        self.assertEqual(stats['net_result'], 10)  # Won 20, lost 10
    
    def test_advanced_strategy(self):
        """Test advanced strategy deviations"""
        # Test 16 vs 10 deviation
        player_hand = [Card('10', '♠'), Card('6', '♥')]  # 16
        dealer_upcard = Card('10', '♦')
        
        # Should stand with high count
        advice = AdvancedStrategy.get_deviation_advice(player_hand, dealer_upcard, 2.0)
        self.assertIn("STAND", advice)
        
        # Should hit with low count
        advice = AdvancedStrategy.get_deviation_advice(player_hand, dealer_upcard, -1.0)
        self.assertEqual(advice, "Follow basic strategy")
    
    def test_betting_spread(self):
        """Test betting spread calculations"""
        min_bet = 10
        max_bet = 100
        
        # Test different counts
        self.assertEqual(AdvancedStrategy.calculate_betting_spread(-2, min_bet, max_bet), 10)
        self.assertEqual(AdvancedStrategy.calculate_betting_spread(2, min_bet, max_bet), 20)
        self.assertEqual(AdvancedStrategy.calculate_betting_spread(4, min_bet, max_bet), 80)
        self.assertEqual(AdvancedStrategy.calculate_betting_spread(10, min_bet, max_bet), 100)

def run_demo():
    """Run a quick demonstration"""
    print("🧪 Running Blackjack System Demo...")
    
    # Create game
    game = BlackjackGame(num_decks=2, starting_bankroll=1000)
    
    # Play a few hands
    for i in range(3):
        print(f"\n--- Hand {i+1} ---")
        game_state = game.play_round(bet_amount=10)
        
        print(f"Your hand: {game_state['player_hand']} = {game_state['player_value']}")
        print(f"Dealer shows: {game_state['dealer_upcard']} = {game_state['dealer_value']}")
        print(f"True count: {game_state['true_count']}")
        print(f"Advice: {game_state['basic_strategy_advice']}")
        
        # Simple strategy
        if 'HIT' in game_state['basic_strategy_advice']:
            game_state
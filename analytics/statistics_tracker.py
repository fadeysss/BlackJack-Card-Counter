"""
Statistics Tracking for Blackjack Performance
"""
import json
from datetime import datetime
from typing import Dict, List
from collections import defaultdict

class StatisticsTracker:
    """Track and analyze blackjack performance"""
    
    def __init__(self, filename: str = "session_data.json"):
        self.filename = filename
        self.session_data = {
            'hands_played': 0,
            'hands_won': 0,
            'hands_lost': 0,
            'hands_pushed': 0,
            'total_bet': 0,
            'total_won': 0,
            'total_lost': 0,
            'bankroll_history': [],
            'true_count_history': [],
            'outcomes_by_count': defaultdict(list),
            'session_start': datetime.now().isoformat()
        }
        self.current_hand = {}
    
    def record_hand_start(self, true_count: float, bet_amount: int, 
                         player_hand: List, dealer_upcard: str, deck_penetration: float):
        """Record hand information at start"""
        self.current_hand = {
            'timestamp': datetime.now().isoformat(),
            'true_count': true_count,
            'bet_amount': bet_amount,
            'player_start': str(player_hand),
            'dealer_upcard': dealer_upcard,
            'deck_penetration': deck_penetration
        }
    
    def record_hand_result(self, outcome: str, amount_won: int = 0, 
                          final_player_value: int = 0, final_dealer_value: int = 0):
        """Record completed hand result"""
        self.session_data['hands_played'] += 1
        self.session_data['total_bet'] += self.current_hand['bet_amount']
        
        if outcome == 'win':
            self.session_data['hands_won'] += 1
            self.session_data['total_won'] += amount_won
        elif outcome == 'loss':
            self.session_data['hands_lost'] += 1
            self.session_data['total_lost'] += self.current_hand['bet_amount']
        elif outcome == 'push':
            self.session_data['hands_pushed'] += 1
        
        # Track by true count
        true_count = round(self.current_hand['true_count'])
        profit = amount_won - self.current_hand['bet_amount'] if outcome == 'loss' else amount_won - self.current_hand['bet_amount']
        self.session_data['outcomes_by_count'][true_count].append(profit)
        self.session_data['true_count_history'].append(self.current_hand['true_count'])
    
    def get_session_stats(self) -> Dict:
        """Get current session statistics"""
        total_hands = self.session_data['hands_played']
        if total_hands == 0:
            return {'error': 'No hands played yet'}
        
        win_rate = self.session_data['hands_won'] / total_hands * 100
        loss_rate = self.session_data['hands_lost'] / total_hands * 100
        push_rate = self.session_data['hands_pushed'] / total_hands * 100
        
        net_result = self.session_data['total_won'] - self.session_data['total_lost']
        total_investment = self.session_data['total_bet']
        roi = (net_result / total_investment * 100) if total_investment > 0 else 0
        
        # Count performance analysis
        count_performance = {}
        for count, outcomes in self.session_data['outcomes_by_count'].items():
            if outcomes:
                count_performance[count] = {
                    'hands': len(outcomes),
                    'avg_profit': sum(outcomes) / len(outcomes),
                    'total_profit': sum(outcomes)
                }
        
        return {
            'total_hands': total_hands,
            'win_rate': round(win_rate, 2),
            'loss_rate': round(loss_rate, 2),
            'push_rate': round(push_rate, 2),
            'net_result': net_result,
            'roi': round(roi, 2),
            'count_performance': count_performance,
            'average_true_count': round(sum(self.session_data['true_count_history']) / len(self.session_data['true_count_history']), 2) if self.session_data['true_count_history'] else 0
        }
    
    def save_session(self):
        """Save session to file"""
        try:
            with open(self.filename, 'w') as f:
                json.dump(self.session_data, f, indent=2, default=str)
            print(f"💾 Session saved to {self.filename}")
        except Exception as e:
            print(f"❌ Error saving session: {e}")

class ChartGenerator:
    """Generate performance charts (placeholder for matplotlib)"""
    def __init__(self):
        self.data = []
    
    def add_data_point(self, bankroll: int, true_count: float):
        """Add data point for charting"""
        self.data.append({
            'timestamp': datetime.now().isoformat(),
            'bankroll': bankroll,
            'true_count': true_count
        })
    
    def generate_charts(self):
        """Generate performance charts"""
        print("📊 Charts would be generated here with matplotlib")
        print(f"Data points collected: {len(self.data)}")
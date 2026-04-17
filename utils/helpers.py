"""
Utility Helper Functions
"""

import os
import json
from datetime import datetime
from typing import Dict, Any

def save_game_state(filename: str, data: Dict[str, Any]) -> bool:
    """Save game state to file"""
    try:
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        return True
    except Exception as e:
        print(f"Error saving game state: {e}")
        return False

def load_game_state(filename: str) -> Dict[str, Any]:
    """Load game state from file"""
    try:
        with open(filename, 'r') as f:
            return json.load(f)
    except FileNotFoundError:
        return {}
    except Exception as e:
        print(f"Error loading game state: {e}")
        return {}

def format_currency(amount: float) -> str:
    """Format amount as currency"""
    return f"${amount:,.2f}"

def calculate_roi(profit: float, investment: float) -> float:
    """Calculate Return on Investment percentage"""
    if investment <= 0:
        return 0.0
    return (profit / investment) * 100

def get_timestamp() -> str:
    """Get current timestamp string"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def validate_bet_amount(bet: int, bankroll: int, min_bet: int = 5, max_bet: int = 500) -> bool:
    """Validate bet amount"""
    if not isinstance(bet, int):
        return False
    if bet < min_bet:
        return False
    if bet > max_bet:
        return False
    if bet > bankroll:
        return False
    return True

def create_project_directories():
    """Create necessary project directories"""
    directories = [
        'data',
        'logs', 
        'reports',
        'backups'
    ]
    
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
    
    return True

def export_session_report(stats_data: Dict, filename: str = None) -> str:
    """Export session statistics to readable report"""
    if not filename:
        filename = f"reports/blackjack_session_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
    
    try:
        with open(filename, 'w') as f:
            f.write("BLACKJACK SESSION REPORT\n")
            f.write("=" * 50 + "\n")
            f.write(f"Generated: {get_timestamp()}\n\n")
            
            f.write("SESSION STATISTICS:\n")
            f.write(f"Total Hands: {stats_data.get('total_hands', 0)}\n")
            f.write(f"Win Rate: {stats_data.get('win_rate', 0)}%\n")
            f.write(f"Net Result: {format_currency(stats_data.get('net_result', 0))}\n")
            f.write(f"ROI: {stats_data.get('roi', 0)}%\n")
            f.write(f"Average True Count: {stats_data.get('average_true_count', 0)}\n")
            
            if 'count_performance' in stats_data:
                f.write("\nPERFORMANCE BY TRUE COUNT:\n")
                for count, perf in stats_data['count_performance'].items():
                    f.write(f"Count {count}: {perf['hands']} hands, "
                           f"avg: {format_currency(perf['avg_profit'])}\n")
        
        return filename
    except Exception as e:
        print(f"Error exporting report: {e}")
        return None
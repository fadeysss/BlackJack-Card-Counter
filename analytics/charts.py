"""
Chart Generation and Visualization
Create performance charts and graphs
"""

import matplotlib.pyplot as plt
import numpy as np
from datetime import datetime
from typing import List, Dict
import os

class ChartGenerator:
    """Generate performance charts and visualizations"""
    
    def __init__(self, save_dir: str = "reports"):
        self.save_dir = save_dir
        os.makedirs(save_dir, exist_ok=True)
        
        # Set matplotlib style
        plt.style.use('seaborn-v0_8-darkgrid')
        
        # Color schemes
        self.colors = {
            'primary': '#2E86AB',
            'secondary': '#A23B72', 
            'success': '#F18F01',
            'danger': '#C73E1D',
            'neutral': '#8B8B8B'
        }
    
    def create_bankroll_chart(self, bankroll_history: List[int], 
                            true_count_history: List[float], 
                            filename: str = None) -> str:
        """Create bankroll progression chart"""
        if not bankroll_history or not true_count_history:
            return None
        
        fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
        
        # Bankroll progression
        hands = list(range(len(bankroll_history)))
        ax1.plot(hands, bankroll_history, color=self.colors['primary'], 
                linewidth=2, label='Bankroll')
        
        # Add starting bankroll line
        start_bankroll = bankroll_history[0] if bankroll_history else 1000
        ax1.axhline(y=start_bankroll, color=self.colors['neutral'], 
                   linestyle='--', alpha=0.7, label='Starting Bankroll')
        
        ax1.set_ylabel('Bankroll ($)')
        ax1.set_title('Bankroll Progression Over Time')
        ax1.legend()
        ax1.grid(True, alpha=0.3)
        
        # True count on second axis
        ax2.plot(hands, true_count_history, color=self.colors['secondary'], 
                linewidth=1.5, alpha=0.7, label='True Count')
        
        # Add zero line
        ax2.axhline(y=0, color='black', linestyle='-', alpha=0.5)
        
        # Color areas based on count
        ax2.fill_between(hands, true_count_history, 0, 
                        where=[x >= 0 for x in true_count_history],
                        color='green', alpha=0.3, label='Positive Count')
        ax2.fill_between(hands, true_count_history, 0,
                        where=[x < 0 for x in true_count_history], 
                        color='red', alpha=0.3, label='Negative Count')
        
        ax2.set_xlabel('Hand Number')
        ax2.set_ylabel('True Count')
        ax2.set_title('True Count Over Time')
        ax2.legend()
        ax2.grid(True, alpha=0.3)
        
        plt.tight_layout()
        
        # Save chart
        if not filename:
            filename = f"bankroll_progression_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        filepath = os.path.join(self.save_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        return filepath
    
    def create_performance_by_count_chart(self, count_performance: Dict, 
                                        filename: str = None) -> str:
        """Create performance analysis by true count"""
        if not count_performance:
            return None
        
        counts = sorted(count_performance.keys())
        hands = [count_performance[count]['hands'] for count in counts]
        avg_profits = [count_performance[count]['avg_profit'] for count in counts]
        
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 6))
        
        # Hands played by count
        bars1 = ax1.bar(counts, hands, color=self.colors['primary'], alpha=0.7)
        ax1.set_xlabel('True Count')
        ax1.set_ylabel('Number of Hands')
        ax1.set_title('Hands Played by True Count')
        ax1.grid(True, alpha=0.3)
        
        # Add value labels on bars
        for bar, value in zip(bars1, hands):
            height = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width()/2., height,
                    f'{int(value)}', ha='center', va='bottom')
        
        # Average profit by count
        colors = [self.colors['success'] if profit > 0 else self.colors['danger'] 
                 for profit in avg_profits]
        
        bars2 = ax2.bar(counts, avg_profits, color=colors, alpha=0.7)
        ax2.set_xlabel('True Count')
        ax2.set_ylabel('Average Profit per Hand ($)')
        ax2.set_title('Average Profit by True Count')
        ax2.axhline(y=0, color='black', linestyle='-', alpha=0.5)
        ax2.grid(True, alpha=0.3)
        
        # Add value labels
        for bar, value in zip(bars2, avg_profits):
            height = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width()/2., height + (0.5 if height >= 0 else -1),
                    f'${value:.1f}', ha='center', va='bottom' if height >= 0 else 'top')
        
        plt.tight_layout()
        
        if not filename:
            filename = f"performance_by_count_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        filepath = os.path.join(self.save_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        return filepath
    
    def create_dealer_probability_chart(self, dealer_upcard: str, 
                                      filename: str = None) -> str:
        """Create dealer outcome probability chart"""
        from game.probability_engine import ProbabilityEngine
        
        engine = ProbabilityEngine()
        probabilities = engine.calculate_dealer_final_probabilities(dealer_upcard)
        
        outcomes = list(probabilities.keys())
        probs = list(probabilities.values())
        
        fig, ax = plt.subplots(figsize=(10, 6))
        
        bars = ax.bar(outcomes, probs, color=self.colors['primary'], alpha=0.7)
        ax.set_xlabel('Dealer Final Outcome')
        ax.set_ylabel('Probability')
        ax.set_title(f'Dealer Outcome Probabilities (Upcard: {dealer_upcard})')
        ax.grid(True, alpha=0.3)
        
        # Add percentage labels
        for bar, prob in zip(bars, probs):
            height = bar.get_height()
            ax.text(bar.get_x() + bar.get_width()/2., height,
                   f'{prob*100:.1f}%', ha='center', va='bottom')
        
        plt.tight_layout()
        
        if not filename:
            filename = f"dealer_probabilities_{dealer_upcard}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        filepath = os.path.join(self.save_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        return filepath
    
    def create_comprehensive_report(self, session_data: Dict) -> str:
        """Create comprehensive performance report with multiple charts"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        report_dir = os.path.join(self.save_dir, f"report_{timestamp}")
        os.makedirs(report_dir, exist_ok=True)
        
        generated_files = []
        
        # 1. Bankroll progression
        if 'bankroll_history' in session_data and 'true_count_history' in session_data:
            bankroll_data = session_data['bankroll_history']
            true_count_data = session_data['true_count_history']
            
            if len(bankroll_data) == len(true_count_data):
                filepath = self.create_bankroll_chart(bankroll_data, true_count_data, 
                                                    f"bankroll_{timestamp}.png")
                if filepath:
                    generated_files.append(filepath)
        
        # 2. Performance by true count
        if 'count_performance' in session_data:
            filepath = self.create_performance_by_count_chart(
                session_data['count_performance'],
                f"performance_by_count_{timestamp}.png"
            )
            if filepath:
                generated_files.append(filepath)
        
        # 3. Sample dealer probabilities for common upcards
        common_upcards = ['2', '6', '10', 'A']
        for upcard in common_upcards:
            filepath = self.create_dealer_probability_chart(
                upcard, f"dealer_probs_{upcard}_{timestamp}.png"
            )
            if filepath:
                generated_files.append(filepath)
        
        return generated_files
    
    def create_session_summary_chart(self, stats: Dict, filename: str = None) -> str:
        """Create a summary chart of key statistics"""
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(12, 10))
        
        # Win/Loss/Push distribution
        categories = ['Wins', 'Losses', 'Pushes']
        values = [stats.get('hands_won', 0), stats.get('hands_lost', 0), stats.get('hands_pushed', 0)]
        colors = [self.colors['success'], self.colors['danger'], self.colors['neutral']]
        
        ax1.pie(values, labels=categories, colors=colors, autopct='%1.1f%%', startangle=90)
        ax1.set_title('Hand Outcomes Distribution')
        
        # Win rate over time (if data available)
        if 'win_rate_history' in stats:
            ax2.plot(stats['win_rate_history'], color=self.colors['primary'], linewidth=2)
            ax2.set_title('Win Rate Over Time')
            ax2.set_ylabel('Win Rate (%)')
            ax2.grid(True, alpha=0.3)
        
        # Bankroll change
        if 'bankroll_change' in stats:
            change = stats['bankroll_change']
            color = self.colors['success'] if change > 0 else self.colors['danger']
            ax3.bar(['Bankroll Change'], [change], color=color)
            ax3.set_title(f'Net Result: ${change:,.2f}')
            ax3.set_ylabel('Amount ($)')
        
        # True count distribution
        if 'true_count_distribution' in stats:
            counts = list(stats['true_count_distribution'].keys())
            frequencies = list(stats['true_count_distribution'].values())
            ax4.bar(counts, frequencies, color=self.colors['secondary'], alpha=0.7)
            ax4.set_title('True Count Distribution')
            ax4.set_xlabel('True Count')
            ax4.set_ylabel('Frequency')
            ax4.grid(True, alpha=0.3)
        
        plt.suptitle('Blackjack Session Summary', fontsize=16)
        plt.tight_layout()
        
        if not filename:
            filename = f"session_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
        
        filepath = os.path.join(self.save_dir, filename)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()
        
        return filepath

# Utility functions for chart creation
def create_simple_bar_chart(data: Dict[str, float], title: str, 
                          save_path: str = "simple_chart.png") -> str:
    """Create a simple bar chart"""
    plt.figure(figsize=(10, 6))
    
    keys = list(data.keys())
    values = list(data.values())
    
    bars = plt.bar(keys, values, color='skyblue', alpha=0.7)
    plt.title(title)
    plt.xlabel('Category')
    plt.ylabel('Value')
    plt.xticks(rotation=45)
    plt.grid(True, alpha=0.3)
    
    # Add value labels
    for bar, value in zip(bars, values):
        height = bar.get_height()
        plt.text(bar.get_x() + bar.get_width()/2., height,
                f'{value:.2f}', ha='center', va='bottom')
    
    plt.tight_layout()
    plt.savefig(save_path, dpi=300, bbox_inches='tight')
    plt.close()
    
    return save_path
#!/usr/bin/env python3
"""
BLACKJACK CARD COUNTER - MAIN ENTRY POINT
Complete version with colors, balance tracking, and all features!
"""

import os
import sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# Color support for Windows and Unix
try:
    import colorama
    colorama.init()
    COLOR_SUPPORT = True
except ImportError:
    COLOR_SUPPORT = False

# Color definitions
class Colors:
    """ANSI color codes"""
    RED = '\033[91m' if COLOR_SUPPORT else ''
    GREEN = '\033[92m' if COLOR_SUPPORT else ''
    YELLOW = '\033[93m' if COLOR_SUPPORT else ''
    BLUE = '\033[94m' if COLOR_SUPPORT else ''
    PURPLE = '\033[95m' if COLOR_SUPPORT else ''
    CYAN = '\033[96m' if COLOR_SUPPORT else ''
    WHITE = '\033[97m' if COLOR_SUPPORT else ''
    BOLD = '\033[1m' if COLOR_SUPPORT else ''
    UNDERLINE = '\033[4m' if COLOR_SUPPORT else ''
    RESET = '\033[0m' if COLOR_SUPPORT else ''

from game.blackjack_game import BlackjackGame
from analytics.statistics_tracker import StatisticsTracker
from config.settings import BlackjackConfig

def main_menu():
    """Main game menu with colors"""
    print(f"\n{Colors.CYAN}{Colors.BOLD}🂡 BLACKJACK CARD COUNTER 🂡{Colors.RESET}")
    print(f"{Colors.CYAN}{'=' * 50}{Colors.RESET}")
    print(f"{Colors.GREEN}1. Start New Game{Colors.RESET}")
    print(f"{Colors.YELLOW}2. Quick Start (6 decks, $1000){Colors.RESET}")
    print(f"{Colors.BLUE}3. Custom Game Settings{Colors.RESET}")
    print(f"{Colors.PURPLE}4. View Statistics{Colors.RESET}")
    print(f"{Colors.WHITE}5. Run Examples{Colors.RESET}")
    print(f"{Colors.RED}6. Exit{Colors.RESET}")
    print(f"{Colors.CYAN}{'=' * 50}{Colors.RESET}")
    
    choice = input(f"{Colors.CYAN}Select option (1-6): {Colors.RESET}").strip()
    return choice

def start_game(num_decks=6, bankroll=1000):
    os.system('cls')
    """Start a new game session with balance tracking"""
    print(f"\n{Colors.GREEN}Starting {num_decks}-deck game with ${bankroll} bankroll...{Colors.RESET}")
    
    game = BlackjackGame(num_decks=num_decks, starting_bankroll=bankroll)
    stats = StatisticsTracker()
    current_bet = 0
    
    while True:

        # Display current balance
        
        print(f"{Colors.CYAN}{'=' * 75}{Colors.RESET}")
        print(f"{Colors.CYAN}Commands:{Colors.RESET} {Colors.GREEN}deal [bet]{Colors.RESET}, {Colors.YELLOW}hit{Colors.RESET}, {Colors.RED}stand{Colors.RESET}, {Colors.BLUE}double{Colors.RESET}, {Colors.PURPLE}split{Colors.RESET}, {Colors.WHITE}status{Colors.RESET}, {Colors.RED}quit{Colors.RESET}")
        print(f"{Colors.CYAN}{'=' * 75}{Colors.RESET}")
        print(f"\n{Colors.BOLD}{Colors.YELLOW}BALANCE: ${game.bankroll:,}{Colors.RESET}")
        
        command = input(f"{Colors.CYAN}Enter command: {Colors.RESET}").strip().lower()
        
        if command.startswith('deal'):
            try:
                bet = int(command.split()[1]) if len(command.split()) > 1 else 10
                if bet > game.bankroll:
                    print(f"{Colors.RED}❌ Insufficient funds! Current balance: ${game.bankroll}{Colors.RESET}")
                    continue
                
                current_bet = bet
                game.bankroll -= current_bet  # Deduct bet amount
                
                # Play hand and track statistics
                game_state = game.play_round(current_bet)
                stats.record_hand_start(
                    true_count=game_state['true_count'],
                    bet_amount=current_bet,
                    player_hand=[str(card) for card in game_state['player_hand']],
                    dealer_upcard=str(game_state['dealer_upcard']),
                    deck_penetration=game_state['deck_penetration']
                )
                
                display_game_state(game_state)
                
            except (ValueError, IndexError):
                print(f"{Colors.RED}❌ Usage: deal [amount]{Colors.RESET}")
        
        elif command == 'hit':
            if not game.player_hand:
                print(f"{Colors.RED}❌ No active hand. Use 'deal' first.{Colors.RESET}")
                continue
            
            game_state = game.hit()
            display_game_state(game_state)
            
            if game_state['player_value'] > 21:
                print(f"{Colors.RED}💥 BUST! You lose ${current_bet}.{Colors.RESET}")
                stats.record_hand_result('loss', 0, game_state['player_value'], 0)
                game.player_hand = []
                current_bet = 0
                os.system('cls')
        
        elif command == 'stand':
            if not game.player_hand:
                print(f"{Colors.RED}❌ No active hand. Use 'deal' first.{Colors.RESET}")
                continue
            
            game_state = game.stand()
            winnings = display_final_result(game, game_state, stats, current_bet)
            game.player_hand = []
            current_bet = 0
        
        elif command == 'double':
            if not game.player_hand:
                print(f"{Colors.RED}❌ No active hand. Use 'deal' first.{Colors.RESET}")
                continue
            
            if current_bet * 2 > game.bankroll:
                print(f"{Colors.RED}❌ Insufficient funds to double down!{Colors.RESET}")
                continue
            
            # Double the bet and take one card
            additional_bet = current_bet
            current_bet *= 2
            game.bankroll -= additional_bet
            
            print(f"{Colors.YELLOW}🎯 DOUBLING DOWN! Additional bet: ${additional_bet}{Colors.RESET}")
            
            game_state = game.double_down()
            display_game_state(game_state)
            
            # Automatically stand after doubling
            game_state = game.stand()
            winnings = display_final_result(game, game_state, stats, current_bet, doubled=True)
            game.player_hand = []
            current_bet = 0
        
        elif command == 'split':
            if not game.player_hand or len(game.player_hand) != 2:
                print(f"{Colors.RED}❌ Cannot split - need exactly 2 cards.{Colors.RESET}")
                continue
            
            if game.player_hand[0].rank != game.player_hand[1].rank:
                print(f"{Colors.RED}❌ Cannot split - cards must be same rank.{Colors.RESET}")
                continue
            
            if current_bet > game.bankroll:
                print(f"{Colors.RED}❌ Insufficient funds to split!{Colors.RESET}")
                continue
            
            # Handle split functionality
            print(f"{Colors.PURPLE}🔄 SPLITTING PAIR!{Colors.RESET}")
            split_results = game.split_pair(current_bet)
            
            for i, (hand, result) in enumerate(split_results):
                print(f"\n{Colors.CYAN}Hand {i+1}:{Colors.RESET}")
                winnings = display_split_result(game, hand, result, stats, current_bet)
            
            game.player_hand = []
            current_bet = 0
        
        elif command == 'status':
            display_status(game, stats)
        
        elif command == 'quit':
            print(f"\n{Colors.GREEN}💰 Final balance: ${game.bankroll:,}{Colors.RESET}")
            stats.save_session()
            print(f"{Colors.CYAN}👋 Thanks for playing!{Colors.RESET}")
            break
        
        else:
            print(f"{Colors.RED}❓ Commands:{Colors.RESET} {Colors.GREEN}deal [bet]{Colors.RESET}, {Colors.YELLOW}hit{Colors.RESET}, {Colors.RED}stand{Colors.RESET}, {Colors.BLUE}double{Colors.RESET}, {Colors.PURPLE}split{Colors.RESET}, {Colors.WHITE}status{Colors.RESET}, {Colors.RED}quit{Colors.RESET}")

def display_colored_card(card):
    """Display card with colored suit"""
    card_str = str(card)
    # Red for hearts and diamonds
    if '♥' in card_str or '♦' in card_str:
        return f"\033[91m{card_str}\033[0m"  # Red
    else:
        return card_str  # Default color

def display_game_state(game_state):
    """Display current game state with colors and formatted cards"""
    print(f"\n> {Colors.BLUE}YOUR HAND:{Colors.RESET} ", end="")
    for card in game_state['player_hand']:
        if card != '??':  # Don't color hidden cards
            print(f"{display_colored_card(card)}", end=" ")
    print(f"{Colors.BLUE}={Colors.RESET} {game_state['player_value']}")
    
    print(f"> {Colors.BLUE}DEALER:{Colors.RESET} {display_colored_card(game_state['dealer_upcard'])} {Colors.BLUE}={Colors.RESET} {game_state['dealer_value']}")
    print(f"> {Colors.BLUE}COUNT:{Colors.RESET} Running{Colors.BLUE} = {Colors.RESET}{game_state['running_count']} {Colors.BLUE}|{Colors.RESET} True{Colors.BLUE} = {Colors.RESET}{game_state['true_count']}")
    
    # Color the advice
    advice = game_state['basic_strategy_advice']
    if 'HIT' in advice:
        advice_colored = f"{Colors.GREEN}{advice}{Colors.RESET}"
    elif 'STAND' in advice:
        advice_colored = f"{Colors.RED}{advice}{Colors.RESET}"
    elif 'DOUBLE' in advice:
        advice_colored = f"{Colors.BLUE}{advice}{Colors.RESET}"
    elif 'SPLIT' in advice:
        advice_colored = f"{Colors.PURPLE}{advice}{Colors.RESET}"
    else:
        advice_colored = advice
    
    print(f"> {Colors.BLUE}ADVICE:{Colors.RESET} {advice_colored}")
    if game_state['player_bust_probability']>=50:
        print(f"> {Colors.BLUE}BUST CHANCE:{Colors.RESET} {Colors.RED}{game_state['player_bust_probability']}%{Colors.RESET} if you hit")
    elif game_state['player_bust_probability']<50:
        print(f"> {Colors.BLUE}BUST CHANCE:{Colors.RESET} {Colors.GREEN}{game_state['player_bust_probability']}%{Colors.RESET} if you hit")

def display_final_result(game, game_state, stats, current_bet, doubled=False):
    """Display final hand result with balance update"""
    player_value = game_state['player_value']
    dealer_value = game.prob_calc.calculate_hand_value(game.dealer_hand)
    print(f"\n{Colors.CYAN}{'=' * 75}{Colors.RESET}")
    print(f"\n  {Colors.BOLD}FINAL RESULTS:{Colors.RESET}\n")
    print("Your hand: ", end="")
    for card in game_state['player_hand']:
        print(f"{display_colored_card(card)}", end=" ")
    print(f"= {player_value}")
    
    print("Dealer hand: ", end="")
    for card in game.dealer_hand:
        print(f"{display_colored_card(card)}", end=" ")
    print(f"= {dealer_value}\n")
    
    # Calculate winnings
    multiplier = 2.5 if doubled else 2  # Double down pays 2:1, normal pays 1:1
    blackjack_multiplier = 2.5  # Blackjack pays 3:2 (1.5:1 + original bet)
    
    if player_value > 21:
        result = "loss"
        winnings = 0
        print(f"{Colors.RED}> You busted! You lose ${current_bet}.{Colors.RESET}")
        
        
    elif dealer_value > 21:
        result = "win"
        # Check for blackjack
        if game_state.get('is_blackjack', False):
            winnings = int(current_bet * 1.5) + current_bet  # 3:2 payout
            print(f"{Colors.GREEN}> BLACKJACK! Dealer busted! You win ${winnings}!{Colors.RESET}")
        else:
            winnings = int(current_bet * multiplier)
            print(f"{Colors.GREEN}> Dealer busted! You win ${winnings}!{Colors.RESET}")
            
        
    elif player_value > dealer_value:
        result = "win"
        # Check for blackjack
        if game_state.get('is_blackjack', False):
            winnings = int(current_bet * 1.5) + current_bet  # 3:2 payout
            print(f"{Colors.GREEN}> BLACKJACK! You win ${winnings}!{Colors.RESET}")
        else:
            winnings = int(current_bet * multiplier)
            print(f"{Colors.GREEN}> You win ${winnings}!{Colors.RESET}")
        
    elif player_value < dealer_value:
        result = "loss"
        winnings = 0
        print(f"{Colors.RED}> Dealer wins. You lose ${current_bet}.{Colors.RESET}")
        
    else:
        result = "push"
        winnings = current_bet
        print(f"{Colors.YELLOW}> Push! You get your ${current_bet} back.{Colors.RESET}")
    
    # Update bankroll
    old_bankroll = game.bankroll
    if result == 'win':
        game.bankroll += winnings
    elif result == 'push':
        game.bankroll += winnings  # Get bet back
    
    #print(f"{Colors.BOLD}{Colors.YELLOW}BALANCE UPDATE: ${old_bankroll:,} → ${game.bankroll:,}{Colors.RESET}")
    input(f"{Colors.CYAN}{'=' * 75}{Colors.RESET}")
    stats.record_hand_result(result, winnings, player_value, dealer_value)
    os.system('cls')
    return winnings
    

def display_split_result(game, hand, result, stats, original_bet):
    """Display split hand result"""
    hand_value = game.prob_calc.calculate_hand_value(hand)
    
    print("Your split hand: ", end="")
    for card in hand:
        print(f"{display_colored_card(card)}", end=" ")
    print(f"= {hand_value}")
    
    if result['outcome'] == 'win':
        winnings = original_bet * 2
        print(f"{Colors.GREEN}🎉 Split hand wins! You win ${winnings}{Colors.RESET}")
    elif result['outcome'] == 'loss':
        winnings = 0
        print(f"{Colors.RED}😞 Split hand loses.{Colors.RESET}")
    else:
        winnings = original_bet
        print(f"{Colors.YELLOW}🤝 Split hand pushes. You get ${original_bet} back{Colors.RESET}")
    
    stats.record_hand_result(result['outcome'], winnings, hand_value, result['dealer_value'])
    return winnings

def display_status(game, stats):
    """Display game status and statistics"""
    print(f"\n{Colors.CYAN}{Colors.BOLD}📈 GAME STATUS:{Colors.RESET}")
    print(f"{Colors.YELLOW}💰 Current Balance: ${game.bankroll:,}{Colors.RESET}")
    print(f"{Colors.WHITE}🎯 Running Count: {game.counter.running_count}{Colors.RESET}")
    
    if game.deck.cards_remaining() > 0:
        decks_remaining = game.deck.cards_remaining() / 52
        true_count = game.counter.get_true_count(decks_remaining)
        print(f"{Colors.BLUE}📊 True Count: {true_count:.2f}{Colors.RESET}")
        print(f"{Colors.PURPLE}🂠 Deck Penetration: {game.deck.penetration()*100:.1f}%{Colors.RESET}")
    
    session_stats = stats.get_session_stats()
    if session_stats['total_hands'] > 0:
        print(f"{Colors.GREEN}🎮 Hands played: {session_stats['total_hands']}{Colors.RESET}")
        print(f"{Colors.CYAN}📈 Win rate: {session_stats['win_rate']}%{Colors.RESET}")
        if session_stats['net_result'] != 0:
            color = Colors.GREEN if session_stats['net_result'] > 0 else Colors.RED
            print(f"{color}💵 Net result: ${session_stats['net_result']}{Colors.RESET}")

def custom_game_setup():
    """Custom game configuration with colors"""
    print(f"\n{Colors.BLUE}{Colors.BOLD}🎛️ CUSTOM GAME SETUP{Colors.RESET}")
    print(f"{Colors.BLUE}{'=' * 30}{Colors.RESET}")
    
    try:
        num_decks = int(input(f"{Colors.CYAN}Number of decks (1-8): {Colors.RESET}") or "6")
        bankroll = int(input(f"{Colors.CYAN}Starting bankroll (default 1000): {Colors.RESET}") or "1000")
        
        if 1 <= num_decks <= 8 and bankroll > 0:
            start_game(num_decks, bankroll)
        else:
            print(f"{Colors.RED}❌ Invalid settings. Using defaults.{Colors.RESET}")
            start_game()
    except ValueError:
        print(f"{Colors.RED}❌ Invalid input. Using defaults.{Colors.RESET}")
        start_game()

def run_examples():
    """Run demonstration examples"""
    print(f"\n{Colors.PURPLE}{Colors.BOLD}🎓 RUNNING EXAMPLES...{Colors.RESET}")
    print(f"Starting demo game with full features...")
    start_game(num_decks=2, bankroll=500)

def main():
    """Main program loop with color support"""
    print(f"\n{Colors.CYAN}{Colors.BOLD}🂡 BLACKJACK CARD COUNTER INITIALIZED 🂡{Colors.RESET}")
    if not COLOR_SUPPORT:
        print(f"{Colors.YELLOW}Note: Install colorama for full color support: pip install colorama{Colors.RESET}")
    
    while True:
        choice = main_menu()
        
        if choice == '1':
            start_game()
        elif choice == '2':
            start_game(num_decks=6, bankroll=1000)
        elif choice == '3':
            custom_game_setup()
        elif choice == '4':
            print(f"\n{Colors.PURPLE}📊 Statistics feature coming soon!{Colors.RESET}")
        elif choice == '5':
            run_examples()
        elif choice == '6':
            print(f"\n{Colors.CYAN}👋 Goodbye!{Colors.RESET}")
            break
        else:
            print(f"{Colors.RED}❌ Invalid choice. Please select 1-6.{Colors.RESET}")

if __name__ == "__main__":
    main()
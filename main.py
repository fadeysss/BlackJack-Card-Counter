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


COMMANDS = (f"{Colors.GREEN}deal [bet]{Colors.RESET}, {Colors.YELLOW}hit{Colors.RESET}, "
            f"{Colors.RED}stand{Colors.RESET}, {Colors.BLUE}double{Colors.RESET}, "
            f"{Colors.PURPLE}split{Colors.RESET}, {Colors.WHITE}status{Colors.RESET}, {Colors.RED}quit{Colors.RESET}")


def start_game(num_decks=6, bankroll=1000):
    """Start a new game session. The game object owns the bankroll and settles every hand."""
    clear_screen()
    print(f"\n{Colors.GREEN}Starting {num_decks}-deck game with ${bankroll} bankroll...{Colors.RESET}")

    game = BlackjackGame(num_decks=num_decks, starting_bankroll=bankroll)
    stats = StatisticsTracker()

    while True:
        print(f"{Colors.CYAN}{'=' * 75}{Colors.RESET}")
        print(f"{Colors.CYAN}Commands:{Colors.RESET} {COMMANDS}")
        print(f"{Colors.CYAN}{'=' * 75}{Colors.RESET}")
        print(f"\n{Colors.BOLD}{Colors.YELLOW}BALANCE: ${game.bankroll:,}{Colors.RESET}")

        command = input(f"{Colors.CYAN}Enter command: {Colors.RESET}").strip().lower()
        in_play = not game.round_over

        if command.startswith('deal'):
            if in_play:
                print(f"{Colors.RED}❌ Finish the current hand first.{Colors.RESET}")
                continue
            try:
                bet = int(command.split()[1]) if len(command.split()) > 1 else 10
            except ValueError:
                print(f"{Colors.RED}❌ Usage: deal [amount]{Colors.RESET}")
                continue
            if bet <= 0 or bet > game.bankroll:
                print(f"{Colors.RED}❌ Bet must be between $1 and your balance (${game.bankroll}).{Colors.RESET}")
                continue
            game_state = game.play_round(bet)
            stats.record_hand_start(
                true_count=game_state['true_count'],
                bet_amount=bet,
                player_hand=[str(card) for card in game_state['player_hand']],
                dealer_upcard=str(game_state['dealer_upcard']),
                deck_penetration=game_state['deck_penetration'],
            )
            if game_state['shuffled']:
                print(f"{Colors.PURPLE}🔀 Cut card reached: new shoe, count reset to 0.{Colors.RESET}")
            display_game_state(game_state)
            if game_state['round_over']:
                display_final_result(game, stats)

        elif command in ('hit', 'stand', 'double', 'split'):
            if not in_play:
                print(f"{Colors.RED}❌ No active hand. Use 'deal' first.{Colors.RESET}")
                continue
            if command == 'hit':
                game_state = game.hit()
                display_game_state(game_state)
            elif command == 'stand':
                game.stand()
            elif command == 'double':
                if not game.can_double():
                    print(f"{Colors.RED}❌ You can only double on two cards, with enough balance.{Colors.RESET}")
                    continue
                print(f"{Colors.YELLOW}🎯 DOUBLING DOWN! Additional bet: ${game.current_bet}{Colors.RESET}")
                game.double_down()
            else:
                if not game.can_split():
                    print(f"{Colors.RED}❌ You can only split two cards of equal value, with enough balance.{Colors.RESET}")
                    continue
                print(f"{Colors.PURPLE}🔄 SPLITTING! Each hand is played by basic strategy.{Colors.RESET}")
                game.split_pair()
            if game.round_over:
                display_final_result(game, stats)

        elif command == 'status':
            display_status(game, stats)

        elif command == 'quit':
            print(f"\n{Colors.GREEN}💰 Final balance: ${game.bankroll:,}{Colors.RESET}")
            stats.save_session()
            print(f"{Colors.CYAN}👋 Thanks for playing!{Colors.RESET}")
            break

        else:
            print(f"{Colors.RED}❓ Commands:{Colors.RESET} {COMMANDS}")


def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')


def display_colored_card(card):
    """Display card with colored suit"""
    card_str = str(card)
    if '♥' in card_str or '♦' in card_str:
        return f"\033[91m{card_str}\033[0m"
    return card_str


ADVICE_COLORS = {'HIT': Colors.GREEN, 'STAND': Colors.RED, 'DOUBLE': Colors.BLUE, 'SPLIT': Colors.PURPLE}


def colour_action(text):
    for key, colour in ADVICE_COLORS.items():
        if key in text:
            return f"{colour}{text}{Colors.RESET}"
    return text


def display_game_state(game_state):
    """Show the hands, the count, and the exact EV of every legal action."""
    soft = " (soft)" if game_state.get('player_soft') and game_state['player_value'] < 21 else ""
    print(f"\n> {Colors.BLUE}YOUR HAND:{Colors.RESET} "
          + " ".join(display_colored_card(c) for c in game_state['player_hand'])
          + f" {Colors.BLUE}={Colors.RESET} {game_state['player_value']}{soft}")
    print(f"> {Colors.BLUE}DEALER:{Colors.RESET} {display_colored_card(game_state['dealer_upcard'])} ??")
    print(f"> {Colors.BLUE}COUNT:{Colors.RESET} Running{Colors.BLUE} = {Colors.RESET}{game_state['running_count']} "
          f"{Colors.BLUE}|{Colors.RESET} True{Colors.BLUE} = {Colors.RESET}{game_state['true_count']} "
          f"{Colors.BLUE}|{Colors.RESET} Shoe {game_state['deck_penetration']}% dealt")
    print(f"> {Colors.BLUE}NEXT BET:{Colors.RESET} {game_state['betting_advice']}")

    if game_state['round_over'] or not game_state['ev']:
        return

    if game_state['insurance_ev'] is not None:
        ins = game_state['insurance_ev']
        verdict = f"{Colors.GREEN}TAKE IT{Colors.RESET}" if ins > 0 else f"{Colors.RED}decline{Colors.RESET}"
        print(f"> {Colors.BLUE}INSURANCE:{Colors.RESET} EV {ins * 100:+.1f}% of the side bet: {verdict} "
              f"(dealer checked: no blackjack)")

    chart = game_state['basic_strategy_advice']
    best = game_state['best_action']
    print(f"> {Colors.BLUE}CHART SAYS:{Colors.RESET} {colour_action(chart)}")
    evs = "  ".join(f"{name} {value * 100:+.1f}%" for name, value in
                    sorted(game_state['ev'].items(), key=lambda kv: -kv[1]))
    print(f"> {Colors.BLUE}EXACT EV:{Colors.RESET} {evs}   (per unit bet, for this exact shoe)")
    if not chart.startswith(best.split()[0][:4]):
        print(f"> {Colors.YELLOW}Composition-dependent deviation: for these exact cards, {best} is better.{Colors.RESET}")
    bust = game_state['player_bust_probability']
    colour = Colors.RED if bust >= 50 else Colors.GREEN
    print(f"> {Colors.BLUE}BUST CHANCE:{Colors.RESET} {colour}{bust}%{Colors.RESET} if you hit "
          f"{Colors.BLUE}|{Colors.RESET} dealer busts {game_state['dealer_bust_probability']}%")


OUTCOME_TEXT = {
    'blackjack': (Colors.GREEN, "BLACKJACK! Paid 3:2"),
    'win': (Colors.GREEN, "You win"),
    'push': (Colors.YELLOW, "Push"),
    'loss': (Colors.RED, "Dealer wins"),
    'bust': (Colors.RED, "Bust"),
}


def display_final_result(game, stats):
    """Show both hands, settle every player hand, and record it."""
    dealer_value = game.prob_calc.calculate_hand_value(game.dealer_hand)
    print(f"\n{Colors.CYAN}{'=' * 75}{Colors.RESET}")
    print(f"\n  {Colors.BOLD}FINAL RESULTS:{Colors.RESET}\n")
    print("Dealer hand: " + " ".join(display_colored_card(c) for c in game.dealer_hand)
          + f" = {dealer_value}" + (" (blackjack)" if len(game.dealer_hand) == 2 and dealer_value == 21 else ""))
    for i, r in enumerate(game.results):
        label = f"Hand {i + 1}" if len(game.results) > 1 else "Your hand"
        print(f"{label}: " + " ".join(display_colored_card(c) for c in r['hand']) + f" = {r['value']}"
              + ("  (doubled)" if r['stake'] > game.base_bet else ""))
        colour, text = OUTCOME_TEXT[r['outcome']]
        money = f"+${r['net']:g}" if r['net'] > 0 else (f"-${-r['net']:g}" if r['net'] < 0 else "$0")
        print(f"{colour}> {text}: {money}{Colors.RESET}")
        record_result(stats, r)
    net = sum(r['net'] for r in game.results)
    print(f"\n{Colors.BOLD}Round: {'+' if net >= 0 else '-'}${abs(net):g}   Balance: ${game.bankroll:,}{Colors.RESET}")
    input(f"{Colors.CYAN}{'=' * 75}{Colors.RESET}")
    clear_screen()


def record_result(stats, result):
    """Map a settled hand onto the tracker (amount_won is profit; a loss costs the stake)."""
    stats.current_hand['bet_amount'] = result['stake']
    if result['net'] > 0:
        stats.record_hand_result('win', result['net'], result['value'], result['dealer_value'])
    elif result['net'] < 0:
        stats.record_hand_result('loss', 0, result['value'], result['dealer_value'])
    else:
        stats.record_hand_result('push', 0, result['value'], result['dealer_value'])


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
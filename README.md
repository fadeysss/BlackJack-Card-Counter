# 🂡 Blackjack Card Counter

Complete Python blackjack card counting system with Hi-Lo strategy, probability calculations, and performance tracking.

## 🚀 Quick Start

1. **Install Python** (3.7+) from python.org
2. **Install dependencies**: `pip install -r requirements.txt`
3. **Run the game**: `python main.py`
4. **Choose option 2** for quick start (6 decks, $1000 bankroll)

## 🎮 How to Play

### Basic Commands:
- `deal [amount]` - Start new hand (e.g., `deal 20`)
- `hit` - Take another card
- `stand` - End your turn
- `status` - View game statistics
- `quit` - Exit game

### What You'll See:
- Your hand and total
- Dealer's upcard
- Running count and true count
- Basic strategy advice
- Bust probability if you hit

## 📊 Features

- **Card Counting**: Hi-Lo system with true count calculation
- **Basic Strategy**: Optimal play recommendations
- **Probability Calculations**: Real-time bust chances
- **Statistics Tracking**: Performance analysis
- **Multi-deck Support**: 1-8 deck games
- **Betting Advice**: Based on true count

## 🎯 Strategy

The system uses:
- **Hi-Lo Count**: +1 (2-6), 0 (7-9), -1 (10-A)
- **Basic Strategy**: Mathematically optimal plays
- **True Count**: Normalized for deck penetration
- **Betting Correlation**: Scale bets with advantage

## 🔧 Configuration

Edit `config/settings.py` to customize:
- Number of decks
- Betting spreads
- Bankroll settings
- Strategy options

## 📈 Statistics

Track your performance:
- Win/loss rates
- Profit by true count
- Betting efficiency
- Session history

## ⚠️ Important

This software is for educational purposes. Card counting may be prohibited in casinos. Use responsibly.

## 🛠️ Files Overview

- `main.py` - Entry point, run this
- `game/` - Core game logic
- `analytics/` - Statistics tracking
- `strategy/` - Advanced strategies
- `config/` - Settings and configuration
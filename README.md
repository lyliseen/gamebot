# Chameleon Discord Bot

A Discord bot hosting "The Chameleon" multiplayer social deduction game with temporary channels, private messaging, and comprehensive game management.

## Features

- **The Chameleon Game**: A social deduction game where players try to identify the chameleon among them
- **Temporary Channels**: Automatic creation and cleanup of game-specific voice and text channels
- **Private Messaging**: Direct message system for sending clues and managing game flow
- **Game Management**: Comprehensive admin tools for managing games and players
- **Leaderboard System**: Track wins, losses, and statistics across games
- **Configurable Settings**: Customizable game parameters and bot behavior

## Game Rules

The Chameleon is a social deduction game where:
1. Players receive a secret topic and a list of related words
2. One player (the Chameleon) only knows the topic but not the specific words
3. Players take turns giving one-word clues related to their word
4. After all clues are given, players vote on who they think is the Chameleon
5. If the Chameleon is caught, they can win by guessing the secret word

## Commands

- `/chameleon start` - Start a new Chameleon game
- `/chameleon join` - Join an ongoing game
- `/chameleon leave` - Leave the current game
- `/chameleon status` - Check current game status
- `/chameleon rules` - Display game rules
- `/leaderboard` - View player statistics
- `/admin` - Admin commands for bot management

## Setup

1. Create a Discord application and bot at https://discord.com/developers/applications
2. Add the bot token to your environment variables as `DISCORD_BOT_TOKEN`
3. Install dependencies: `pip install discord.py`
4. Run the bot: `python main.py`

## Requirements

- Python 3.11+
- discord.py 2.5.2+
- Discord bot permissions: Send Messages, Manage Channels, Use Slash Commands

## Project Structure

- `main.py` - Bot startup and configuration
- `bot.py` - Core bot functionality and event handling
- `cogs/` - Modular bot commands and features
  - `game.py` - Chameleon game logic and commands
  - `admin.py` - Administrative commands
- `game_data/` - Game questions and configuration
- `data/` - Persistent data storage (leaderboard, settings)
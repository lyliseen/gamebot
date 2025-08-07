# Overview

This is a Discord bot that implements "The Chameleon" party game where players try to identify a hidden Chameleon player among them. The bot manages multiplayer game sessions with role assignment, question/answer phases, discussion periods, and voting mechanics. Players receive different information based on their role - innocent players get the actual question while the Chameleon receives only a hint and must blend in without being discovered.

# User Preferences

Preferred communication style: Simple, everyday language.

# Recent Changes

## Deployment Configuration (August 7, 2025)
### Comprehensive Deployment Setup - COMPLETED ✅
- Fixed deployment run command issues with multiple entry points:
  - `main.py`: Primary entry point (recommended)
  - `run.py`: Deployment-focused entry point with path handling
  - `deploy.py`: Production script with environment validation
  - `start.py`: Simple asyncio wrapper
- Updated Procfile from `worker:` to `web:` for proper deployment
- Enhanced pyproject.toml with multiple script entry points
- Created DEPLOYMENT.md with comprehensive deployment guide
- Environment variables DISCORD_TOKEN and SESSION_SECRET are properly configured
- All directory creation and error handling implemented
- Bot successfully running and connected to Discord (verified)

### Package Structure Deployment Fixes - COMPLETED ✅
- Resolved setuptools "multiple top-level packages" error by updating pyproject.toml
- Explicitly defined package structure to exclude problematic directories (data, game_data, attached_assets)
- Configured py-modules list for main bot files (main, bot, config, database)
- Set up proper package discovery to include only cogs directory
- Added MANIFEST.in file for proper data file inclusion during builds
- Created setup.py as alternative deployment configuration
- Simplified entry points to use main.py directly as recommended
- Package structure now deployment-ready for Replit and other platforms

## Enhanced UI/UX System (August 7, 2025)
- Completely redesigned `/help` command with custom Discord embed layout using chameleon and noia emoji branding
- Updated `/play-chameleon` command with new quote-style description formatting and consistent #a6b3c2 color scheme
- Redesigned all game embeds throughout the entire flow including join messages, game start notifications, progress updates, voting phases, elimination results, and final game summaries
- Applied consistent formatting pattern with custom emoji headers and quote-style descriptions across all 15+ embed messages
- Enhanced visual consistency by standardizing all embed colors to #a6b3c2 hex value for unified branding
- Improved readability with structured formatting using Discord markdown features like quote blocks and sub-headers
- Implemented dropdown voting system replacing emoji reactions to prevent multiple votes
- Updated game timers: 20s answer time, 30s discussion, 20s voting for faster gameplay
- Fixed message timing so redirect message appears immediately when game starts
- Enhanced tie handling to continue games instead of random elimination
- Converted all DM messages to professional embeds with consistent styling

## Question Database Expansion (August 7, 2025)
- Added 12 new questions to the game database covering study locations, movie venues, food topics, accessories, drinks, transportation, pets, weekend activities, snacks, social media, school subjects, and animals
- Implemented `/add-questions` admin command allowing server admins to add custom questions during runtime
- Added `/help` command with custom emoji formatting to teach new players how to play the game
- Questions file now contains 43 total questions for varied gameplay
- Total commands increased to 12 with comprehensive game and admin functionality

## UI/UX Redesign (August 7, 2025)
- Updated all embed layouts with custom Discord emoji formatting using noia and chameleon emojis
- Changed all embed colors to #a6b3c2 for consistent visual branding
- Redesigned `/leaderboard` with top 5 ranking format and runners-up section
- Enhanced `/botinfo` with side-by-side stats layout and organized command sections
- Improved admin command responses with quote-style formatting and enhanced readability
- Standardized all success/status messages with new emoji and formatting system

# System Architecture

## Bot Framework
- **Discord.py Library**: Uses the modern discord.py library with slash commands as the primary interface and traditional prefix commands as fallback
- **Cog System**: Modular architecture separating game logic (`cogs/game.py`) from administrative functions (`cogs/admin.py`)
- **Intents Configuration**: Enables message content, guild, and member intents for full bot functionality

## Game State Management
- **Session-Based Architecture**: Each guild can have one active game session stored in `bot.active_games` dictionary
- **GameSession Class**: Encapsulates all game state including players, current phase, answers, votes, and timing
- **State Machine**: Games progress through defined states: setup → collecting_answers → discussion → voting → ended
- **Channel Management**: Automatically creates temporary game channels in administrator-defined categories

## Data Persistence
- **File-Based Storage**: Uses JSON files for lightweight data persistence without database overhead
- **Configuration System**: Guild-specific settings stored in `data/settings.json` for category assignments and admin roles
- **Leaderboard Tracking**: Player statistics maintained in `data/leaderboard.json` for cross-session persistence
- **Game Content**: Questions and hints stored in `game_data/questions.json` for easy content management

## Permission System
- **Role-Based Access**: Administrators can designate specific Discord roles as bot admins
- **Permission Checks**: Commands verify user permissions before execution using Discord's built-in permission system
- **Guild Isolation**: All settings and game data are isolated per Discord server

## Game Flow Architecture
- **Asynchronous Design**: Heavy use of async/await for non-blocking Discord API calls and game timing
- **DM-Based Communication**: Private messaging for role assignments and answer collection to maintain game secrecy
- **Phase Management**: Structured game phases with automatic progression and timing controls
- **Error Handling**: Comprehensive logging and error recovery throughout the game flow

# External Dependencies

## Discord Integration
- **Discord.py**: Primary library for Discord bot functionality and API interaction
- **Discord API**: Real-time communication with Discord servers for messaging, channel management, and user interactions

## Runtime Environment
- **Python 3.x**: Core runtime requiring modern async/await support
- **Environment Variables**: `DISCORD_TOKEN` required for bot authentication
- **File System**: Local file storage for JSON-based data persistence in `data/` directory

## Logging Infrastructure
- **Python Logging**: Built-in logging module for debugging and monitoring
- **File Logging**: Persistent logs written to `bot.log` for troubleshooting
- **Console Output**: Real-time logging to console for development and deployment monitoring
# Chameleon Discord Bot - Deployment Guide

## Overview
This guide provides multiple deployment options for the Chameleon Discord Bot with proper configuration and secret management.

## Prerequisites

### Required Environment Variables
- `DISCORD_TOKEN`: Your Discord bot token from the Discord Developer Portal
- `SESSION_SECRET`: A secure secret key for session management

### Required Dependencies
- Python 3.11+
- discord.py 2.5.2+

## Deployment Options

### 1. Direct Deployment (Recommended)
The simplest deployment method using the main entry point:
```bash
python main.py
```

### 2. Using Deployment Script
For production environments with validation:
```bash
python deploy.py
```
This script:
- ✅ Validates all required environment variables
- ✅ Creates necessary directories (data, game_data, logs)
- ✅ Provides detailed startup feedback
- ✅ Handles errors gracefully

### 3. Using Run Script
Alternative entry point for deployment systems:
```bash
python run.py
```

### 4. Using Start Script
Minimal asyncio wrapper:
```bash
python start.py
```

## Configuration Files

### Procfile
```
web: python main.py
```
For platforms like Heroku or similar deployment systems.

### pyproject.toml
Contains project metadata and entry points:
- `chameleon-bot`: Main application entry
- `start`: Alternative deployment entry

## Directory Structure
The bot automatically creates these directories on startup:
```
├── data/           # Bot settings and leaderboard data
├── game_data/      # Game questions and configuration
├── logs/           # Log files (created by deploy.py)
├── main.py         # Primary entry point
├── run.py          # Deployment entry point
├── deploy.py       # Production deployment script
├── start.py        # Simple asyncio wrapper
└── Procfile        # Platform deployment configuration
```

## Environment Variable Setup

### For Replit
Environment variables are automatically configured in the Replit environment.

### For Other Platforms
Set the following environment variables:
```bash
export DISCORD_TOKEN="your_discord_bot_token_here"
export SESSION_SECRET="your_session_secret_here"
```

## Verification
After deployment, check the logs for these success messages:
- `✅ All required environment variables are present`
- `✅ Directory 'data' ready`
- `✅ Directory 'game_data' ready`  
- `Chameleon#6366 has connected to Discord!`
- `Bot is in X guilds`

## Troubleshooting

### Common Issues
1. **Missing DISCORD_TOKEN**: Ensure the token is set in your deployment environment
2. **Missing SESSION_SECRET**: Add this to your environment variables
3. **Permission errors**: Ensure the bot has proper directory write permissions
4. **Connection issues**: Verify the Discord token is valid and the bot is invited to servers

### Log Files
- Console output shows real-time status
- `bot.log` contains detailed logging information
- Use `deploy.py` for enhanced startup validation

## Platform-Specific Notes

### Replit Deployments
- Uses the configured Procfile: `web: python main.py`
- Environment variables are managed through Replit's secrets system
- Automatic dependency management via pyproject.toml

### Heroku/Similar Platforms
- Procfile is automatically detected
- Set environment variables through platform dashboard
- Uses Python buildpack automatically

### Custom Servers
- Use `deploy.py` for comprehensive startup validation
- Ensure Python 3.11+ is available
- Install dependencies: `pip install discord.py`
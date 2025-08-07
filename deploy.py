#!/usr/bin/env python3
"""
Production deployment script for Chameleon Discord Bot
Validates environment and starts the bot with proper error handling
"""
import os
import sys
import asyncio
import logging

def validate_environment():
    """Validate that all required environment variables are present"""
    required_vars = ['DISCORD_TOKEN', 'SESSION_SECRET']
    missing_vars = []
    
    for var in required_vars:
        if not os.getenv(var):
            missing_vars.append(var)
    
    if missing_vars:
        print(f"❌ Missing required environment variables: {', '.join(missing_vars)}")
        print("Please set these variables in your deployment configuration.")
        return False
    
    print("✅ All required environment variables are present")
    return True

def setup_directories():
    """Create necessary directories for the bot"""
    directories = ['data', 'game_data', 'logs']
    
    for directory in directories:
        try:
            os.makedirs(directory, exist_ok=True)
            print(f"✅ Directory '{directory}' ready")
        except Exception as e:
            print(f"❌ Failed to create directory '{directory}': {e}")
            return False
    
    return True

async def start_bot():
    """Start the Discord bot"""
    try:
        from main import main
        await main()
    except ImportError as e:
        print(f"❌ Failed to import bot modules: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"❌ Bot crashed: {e}")
        sys.exit(1)

def main():
    """Main deployment function"""
    print("🚀 Starting Chameleon Discord Bot deployment...")
    
    # Validate environment
    if not validate_environment():
        sys.exit(1)
    
    # Setup directories
    if not setup_directories():
        sys.exit(1)
    
    # Start the bot
    try:
        asyncio.run(start_bot())
    except KeyboardInterrupt:
        print("🛑 Bot stopped by user")
    except Exception as e:
        print(f"💥 Fatal error during deployment: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
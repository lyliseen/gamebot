#!/usr/bin/env python3
"""
Discord Chameleon Bot - Main Entry Point
Run this file to start the bot
"""
import asyncio
import os
import logging
from bot import ChameleonBot

# Set up logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('bot.log'),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)

async def main():
    """Main function to start the bot"""
    try:
        # Get Discord token from environment variable
        token = os.getenv('DISCORD_TOKEN')
        if not token:
            logger.error("DISCORD_TOKEN environment variable not found!")
            logger.error("Please ensure DISCORD_TOKEN is set in your environment variables")
            return
        
        # Verify session secret is available (for deployment)
        session_secret = os.getenv('SESSION_SECRET')
        if not session_secret:
            logger.warning("SESSION_SECRET environment variable not found - using default")
        
        logger.info("Starting Chameleon Discord Bot...")
        logger.info("Ensuring data directories exist...")
        
        # Ensure data directories exist
        os.makedirs('data', exist_ok=True)
        os.makedirs('game_data', exist_ok=True)
        
        # Create and start the bot
        bot = ChameleonBot()
        await bot.start(token)
        
    except KeyboardInterrupt:
        logger.info("Bot stopped by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        raise

if __name__ == "__main__":
    asyncio.run(main())

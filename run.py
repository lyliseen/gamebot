#!/usr/bin/env python3
"""
Deployment entry point for the Chameleon Discord Bot
This file provides a simple, direct way to start the bot for deployment systems.
"""
import asyncio
import os
import sys
import logging

# Add current directory to path to ensure imports work
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from main import main

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Bot stopped by user")
        sys.exit(0)
    except Exception as e:
        print(f"Fatal error: {e}")
        sys.exit(1)
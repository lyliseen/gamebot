"""
Main bot class and initialization
"""
import discord
from discord.ext import commands
import logging
import json
import os
from database import Database
from config import Config

logger = logging.getLogger(__name__)

class ChameleonBot(commands.Bot):
    def __init__(self):
        # Set up intents
        intents = discord.Intents.default()
        intents.message_content = True
        intents.guilds = True
        intents.members = True
        
        super().__init__(
            command_prefix='!',  # Fallback prefix, mainly using slash commands
            intents=intents,
            help_command=None
        )
        
        # Initialize components
        self.config = Config()
        self.database = Database()
        
        # Game state tracking
        self.active_games = {}  # guild_id -> GameSession
        
    async def setup_hook(self):
        """Load cogs and sync commands when bot starts"""
        try:
            # Load cogs
            await self.load_extension('cogs.game')
            await self.load_extension('cogs.admin')
            
            logger.info("All cogs loaded successfully")
            
            # Sync slash commands
            synced = await self.tree.sync()
            logger.info(f"Synced {len(synced)} command(s)")
            
        except Exception as e:
            logger.error(f"Error in setup_hook: {e}")
    
    async def on_ready(self):
        """Called when bot is ready"""
        logger.info(f'{self.user} has connected to Discord!')
        logger.info(f'Bot is in {len(self.guilds)} guilds')
        
        # Set bot activity
        activity = discord.Game(name="The Chameleon | /play-chameleon")
        await self.change_presence(activity=activity)
    
    async def on_guild_join(self, guild):
        """Initialize guild data when bot joins a new server"""
        logger.info(f"Joined new guild: {guild.name} ({guild.id})")
        self.database.initialize_guild(guild.id)
    
    async def on_guild_remove(self, guild):
        """Clean up when bot leaves a server"""
        logger.info(f"Left guild: {guild.name} ({guild.id})")
        # Clean up any active games
        if guild.id in self.active_games:
            del self.active_games[guild.id]
    
    def get_game_session(self, guild_id):
        """Get the active game session for a guild"""
        return self.active_games.get(guild_id)
    
    def set_game_session(self, guild_id, session):
        """Set the active game session for a guild"""
        self.active_games[guild_id] = session
    
    def remove_game_session(self, guild_id):
        """Remove the active game session for a guild"""
        if guild_id in self.active_games:
            del self.active_games[guild_id]

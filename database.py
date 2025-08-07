"""
Database management for player statistics and game data
"""
import json
import os
import logging

logger = logging.getLogger(__name__)

class Database:
    def __init__(self):
        self.leaderboard_file = "data/leaderboard.json"
        self.ensure_data_directory()
        self.leaderboard = self.load_leaderboard()
    
    def ensure_data_directory(self):
        """Ensure the data directory exists"""
        os.makedirs("data", exist_ok=True)
    
    def load_leaderboard(self):
        """Load leaderboard from file"""
        try:
            with open(self.leaderboard_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.info("Leaderboard file not found, creating new one")
            default_leaderboard = {}
            self.save_leaderboard(default_leaderboard)
            return default_leaderboard
        except json.JSONDecodeError:
            logger.error("Error decoding leaderboard file, using defaults")
            return {}
    
    def save_leaderboard(self, leaderboard=None):
        """Save leaderboard to file"""
        if leaderboard is None:
            leaderboard = self.leaderboard
        
        try:
            with open(self.leaderboard_file, 'w') as f:
                json.dump(leaderboard, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving leaderboard: {e}")
    
    def initialize_guild(self, guild_id):
        """Initialize guild data if it doesn't exist"""
        guild_str = str(guild_id)
        if guild_str not in self.leaderboard:
            self.leaderboard[guild_str] = {}
            self.save_leaderboard()
    
    def get_player_stats(self, guild_id, user_id):
        """Get player statistics"""
        guild_str = str(guild_id)
        user_str = str(user_id)
        
        self.initialize_guild(guild_id)
        
        if user_str not in self.leaderboard[guild_str]:
            self.leaderboard[guild_str][user_str] = {
                'innocent_wins': 0,
                'chameleon_wins': 0,
                'games_played': 0
            }
            self.save_leaderboard()
        
        return self.leaderboard[guild_str][user_str]
    
    def add_win(self, guild_id, user_id, role):
        """Add a win for a player"""
        stats = self.get_player_stats(guild_id, user_id)
        
        if role == 'innocent':
            stats['innocent_wins'] += 1
        elif role == 'chameleon':
            stats['chameleon_wins'] += 1
        
        stats['games_played'] += 1
        self.save_leaderboard()
    
    def add_game_played(self, guild_id, user_id):
        """Add a game played (for losses)"""
        stats = self.get_player_stats(guild_id, user_id)
        stats['games_played'] += 1
        self.save_leaderboard()
    
    def get_guild_leaderboard(self, guild_id, limit=10):
        """Get top players for a guild"""
        guild_str = str(guild_id)
        self.initialize_guild(guild_id)
        
        players = []
        for user_id, stats in self.leaderboard[guild_str].items():
            total_wins = stats['innocent_wins'] + stats['chameleon_wins']
            win_rate = total_wins / stats['games_played'] if stats['games_played'] > 0 else 0
            
            players.append({
                'user_id': int(user_id),
                'innocent_wins': stats['innocent_wins'],
                'chameleon_wins': stats['chameleon_wins'],
                'total_wins': total_wins,
                'games_played': stats['games_played'],
                'win_rate': win_rate
            })
        
        # Sort by total wins, then by win rate
        players.sort(key=lambda x: (x['total_wins'], x['win_rate']), reverse=True)
        return players[:limit]

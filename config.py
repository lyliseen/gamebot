"""
Configuration management for the Chameleon bot
"""
import json
import os
import logging

logger = logging.getLogger(__name__)

class Config:
    def __init__(self):
        self.settings_file = "data/settings.json"
        self.ensure_data_directory()
        self.settings = self.load_settings()
    
    def ensure_data_directory(self):
        """Ensure the data directory exists"""
        os.makedirs("data", exist_ok=True)
    
    def load_settings(self):
        """Load settings from file"""
        try:
            with open(self.settings_file, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.info("Settings file not found, creating new one")
            default_settings = {}
            self.save_settings(default_settings)
            return default_settings
        except json.JSONDecodeError:
            logger.error("Error decoding settings file, using defaults")
            return {}
    
    def save_settings(self, settings=None):
        """Save settings to file"""
        if settings is None:
            settings = self.settings
        
        try:
            with open(self.settings_file, 'w') as f:
                json.dump(settings, f, indent=2)
        except Exception as e:
            logger.error(f"Error saving settings: {e}")
    
    def get_guild_setting(self, guild_id, key, default=None):
        """Get a setting for a specific guild"""
        guild_str = str(guild_id)
        return self.settings.get(guild_str, {}).get(key, default)
    
    def set_guild_setting(self, guild_id, key, value):
        """Set a setting for a specific guild"""
        guild_str = str(guild_id)
        if guild_str not in self.settings:
            self.settings[guild_str] = {}
        
        self.settings[guild_str][key] = value
        self.save_settings()
    
    def get_category_id(self, guild_id):
        """Get the category ID for game channels"""
        return self.get_guild_setting(guild_id, 'game_category_id')
    
    def set_category_id(self, guild_id, category_id):
        """Set the category ID for game channels"""
        self.set_guild_setting(guild_id, 'game_category_id', category_id)
    
    def get_admin_roles(self, guild_id):
        """Get admin roles for a guild"""
        return self.get_guild_setting(guild_id, 'admin_roles', [])
    
    def add_admin_role(self, guild_id, role_id):
        """Add an admin role"""
        roles = self.get_admin_roles(guild_id)
        if role_id not in roles:
            roles.append(role_id)
            self.set_guild_setting(guild_id, 'admin_roles', roles)
    
    def remove_admin_role(self, guild_id, role_id):
        """Remove an admin role"""
        roles = self.get_admin_roles(guild_id)
        if role_id in roles:
            roles.remove(role_id)
            self.set_guild_setting(guild_id, 'admin_roles', roles)
    
    def get_host_roles(self, guild_id):
        """Get host roles for a guild"""
        return self.get_guild_setting(guild_id, 'host_roles', [])
    
    def add_host_role(self, guild_id, role_id):
        """Add a host role"""
        roles = self.get_host_roles(guild_id)
        if role_id not in roles:
            roles.append(role_id)
            self.set_guild_setting(guild_id, 'host_roles', roles)
    
    def remove_host_role(self, guild_id, role_id):
        """Remove a host role"""
        roles = self.get_host_roles(guild_id)
        if role_id in roles:
            roles.remove(role_id)
            self.set_guild_setting(guild_id, 'host_roles', roles)
    
    def can_host(self, guild_id, user_roles):
        """Check if user can host games"""
        host_roles = self.get_host_roles(guild_id)
        if not host_roles:  # If no host roles set, anyone can host
            return True
        
        user_role_ids = [role.id for role in user_roles]
        return any(role_id in user_role_ids for role_id in host_roles)
    
    def is_admin(self, guild_id, user_roles):
        """Check if user has admin permissions"""
        admin_roles = self.get_admin_roles(guild_id)
        if not admin_roles:
            return False
        
        user_role_ids = [role.id for role in user_roles]
        return any(role_id in user_role_ids for role_id in admin_roles)

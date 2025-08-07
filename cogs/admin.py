"""
Admin commands for the Chameleon bot
"""
import discord
from discord.ext import commands
from discord import app_commands
import logging

logger = logging.getLogger(__name__)

class AdminCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
    
    def is_admin_or_manage_guild(self, interaction):
        """Check if user is admin or has manage guild permissions"""
        if not interaction.guild:
            return False
        return (interaction.user.guild_permissions.manage_guild or 
                self.bot.config.is_admin(interaction.guild.id, interaction.user.roles))
    
    @app_commands.command(name="categoryset", description="Set the category for game channels")
    @app_commands.describe(category="The category where game channels will be created")
    async def set_category(self, interaction: discord.Interaction, category: discord.CategoryChannel):
        """Set the category for game channels"""
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
            return
            
        if not self.is_admin_or_manage_guild(interaction):
            await interaction.response.send_message(
                "❌ You need Manage Server permission or admin role to use this command.", 
                ephemeral=True
            )
            return
        
        self.bot.config.set_category_id(interaction.guild.id, category.id)
        
        embed = discord.Embed(
            title="<:noia:1402845367493595147> **Category Set**",
            description=f"> *Game channels will now be created in: {category.mention}*",
            color=0xa6b3c2
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="admin-roles", description="Manage admin roles")
    @app_commands.describe(
        action="Add or remove a role",
        role="The role to add or remove"
    )
    @app_commands.choices(action=[
        app_commands.Choice(name="add", value="add"),
        app_commands.Choice(name="remove", value="remove")
    ])
    async def admin_roles(self, interaction: discord.Interaction, action: str, role: discord.Role):
        """Manage admin roles"""
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
            return
            
        if not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message(
                "❌ You need Manage Server permission to use this command.", 
                ephemeral=True
            )
            return
        
        if action == "add":
            self.bot.config.add_admin_role(interaction.guild.id, role.id)
            embed = discord.Embed(
                title="<:noia:1402845367493595147> **Admin Role Added**",
                description=f"> {role.mention} *can now use admin commands.*",
                color=0xa6b3c2
            )
        else:  # remove
            self.bot.config.remove_admin_role(interaction.guild.id, role.id)
            embed = discord.Embed(
                title="<:noia:1402845367493595147> **Admin Role Removed**",
                description=f"> {role.mention} *can no longer use admin commands.*",
                color=0xa6b3c2
            )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="host-roles", description="Manage host roles")
    @app_commands.describe(
        action="Add or remove a role",
        role="The role to add or remove"
    )
    @app_commands.choices(action=[
        app_commands.Choice(name="add", value="add"),
        app_commands.Choice(name="remove", value="remove")
    ])
    async def host_roles(self, interaction: discord.Interaction, action: str, role: discord.Role):
        """Manage host roles"""
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
            return
            
        if not self.is_admin_or_manage_guild(interaction):
            await interaction.response.send_message(
                "❌ You need Manage Server permission or admin role to use this command.", 
                ephemeral=True
            )
            return
        
        if action == "add":
            self.bot.config.add_host_role(interaction.guild.id, role.id)
            embed = discord.Embed(
                title="<:noia:1402845367493595147> **Host Role Added**",
                description=f"> *{role.mention} can now host games.*",
                color=0xa6b3c2
            )
        else:  # remove
            self.bot.config.remove_host_role(interaction.guild.id, role.id)
            embed = discord.Embed(
                title="<:noia:1402845367493595147> **Host Role Removed**",
                description=f"> *{role.mention} can no longer host games.*",
                color=0xa6b3c2
            )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="game-status", description="Check current game status")
    async def game_status(self, interaction: discord.Interaction):
        """Check the current game status"""
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
            return
            
        session = self.bot.get_game_session(interaction.guild.id)
        
        if not session:
            embed = discord.Embed(
                title="<:chameleon:1402851053736562770> **Game Status**",
                description="> *No active game in this server.*",
                color=0xa6b3c2
            )
        else:
            embed = discord.Embed(
                title="<:chameleon:1402851053736562770> **Game Status**",
                description=f"**State:** {session.state.title()}\n"
                           f"**Host:** {session.host.mention}\n"
                           f"**Players:** {len(session.players)}\n"
                           f"**Channel:** {session.game_channel.mention if session.game_channel else 'Not created'}",
                color=0xa6b3c2
            )
            
            if session.players:
                player_list = "\n".join([f"• {player.mention}" for player in session.players])
                embed.add_field(name="Player List", value=player_list, inline=False)
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="force-end", description="Force end the current game")
    async def force_end(self, interaction: discord.Interaction):
        """Force end the current game"""
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
            return
            
        if not self.is_admin_or_manage_guild(interaction):
            await interaction.response.send_message(
                "❌ You need Manage Server permission or admin role to use this command.", 
                ephemeral=True
            )
            return
        
        session = self.bot.get_game_session(interaction.guild.id)
        
        if not session:
            await interaction.response.send_message(
                "❌ No active game to end.", 
                ephemeral=True
            )
            return
        
        # Clean up game
        try:
            if session.game_channel:
                await session.game_channel.delete()
        except Exception as e:
            logger.error(f"Error deleting game channel: {e}")
        
        self.bot.remove_game_session(interaction.guild.id)
        
        embed = discord.Embed(
            title="<:noia:1402845367493595147> **Game Ended**",
            description="> *The current game has been forcefully ended and cleaned up.*",
            color=0xa6b3c2
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="botinfo", description="Show bot information and settings")
    async def botinfo(self, interaction: discord.Interaction):
        """Show bot information"""
        embed = discord.Embed(
            title="<:chameleon:1402851053736562770> **Chameleon Bot Information**",
            color=0xa6b3c2
        )
        
        # Guild-specific settings
        category_id = self.bot.config.get_category_id(interaction.guild.id)
        category = interaction.guild.get_channel(category_id) if category_id else None
        
        admin_roles = self.bot.config.get_admin_roles(interaction.guild.id)
        host_roles = self.bot.config.get_host_roles(interaction.guild.id)
        
        # Server Stats and Settings side by side
        server_stats = f"`Guilds: {len(self.bot.guilds)}`\n`Users: {len(set(self.bot.get_all_members()))}`"
        server_settings = f"`Admin Roles: {len(admin_roles)} set`\n`Host Roles: {len(host_roles)} set`"
        
        embed.add_field(
            name="゛<:noia:1402845365933182976>  **Server Stats**",
            value=server_stats,
            inline=True
        )
        
        embed.add_field(
            name="゛<:noia:1402845365933182976>  **Server Settings**",
            value=server_settings,
            inline=True
        )
        
        # Add empty field for spacing
        embed.add_field(name="\u200b", value="\u200b", inline=False)
        
        # Commands
        game_commands = "`/help` - Learn how to play\n`/play-chameleon` - Start game setup\n`/join` - Join current game\n`/start-chameleon` - Begin game\n`/leaderboard` - View stats"
        admin_commands = "`/categoryset` - Set game category\n`/admin-roles` - Manage admin roles\n`/host-roles` - Manage host roles\n`/game-status` - Check game status\n`/force-end` - End current game\n`/add-questions` - Add new questions"
        
        embed.add_field(
            name="゛<:noia:1402845374003155046>   **Game Commands**",
            value=game_commands,
            inline=False
        )
        
        embed.add_field(
            name="゛<:noia:1402845369024643243>  **Admin Commands**",
            value=admin_commands,
            inline=False
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="help", description="Learn how to play The Chameleon game")
    async def help_command(self, interaction: discord.Interaction):
        """Show game instructions"""
        help_description = """<:xx_blank:1308798611726794793>
                      <:chameleon:1402851053736562770> ‎‎ ‎ ‎ ‎ ‎ **chameleon**
-# <:xx_blank:1308798611726794793>                                       *how to play :*

‎ <:xx_blank:1308798611726794793>₊‎ ‎ ‎ ‎ ‎ ‎ ‎ ‎ *The Chameleon is a social deduction game where one player is secretly the "Chameleon" trying to blend in with the innocent players!*

**<:noia:1402845374003155046> Game Setup:**
• Use `/play-chameleon` to start a new game
• Other players use `/join` to participate (minimum 3 players)
• Host uses `/start-chameleon` when everyone's ready

**<:noia:1402845370723205283> How It Works:**
• Everyone gets a role via private message
• **Innocent players** receive the same question
• **The Chameleon** only gets a hint about the topic
• Everyone submits their answer privately

**<:noia:1402845365933182976> Discussion Phase:**
• All answers are revealed publicly
• Players discuss and try to spot the Chameleon
• The Chameleon tries to blend in without knowing the exact question!

**<:noia:1402845372023574649> Voting:**
• Vote for who you think is the Chameleon
• If the Chameleon is caught, they get one final guess at the question
• If they guess correctly, the Chameleon wins!
• If not, the innocent players win!

-# *more commands in `/botinfo`*
***Good luck, and watch out for the Chameleon!*** <:noia:1402845375206916196> 
<:xx_blank:1308798611726794793>"""

        embed = discord.Embed(
            description=help_description,
            color=0xa6b3c2
        )
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="add-questions", description="Add a new question to the game")
    @app_commands.describe(
        question="The question that innocent players will see",
        hint="The hint that the chameleon will see"
    )
    async def add_questions(self, interaction: discord.Interaction, question: str, hint: str):
        """Add a new question to the game"""
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
            return
            
        if not self.is_admin_or_manage_guild(interaction):
            await interaction.response.send_message(
                "❌ You need Manage Server permission or admin role to use this command.", 
                ephemeral=True
            )
            return
        
        try:
            # Load current questions
            import json
            import os
            
            questions_file = "game_data/questions.json"
            
            # Ensure game_data directory exists
            os.makedirs("game_data", exist_ok=True)
            
            # Load existing questions
            try:
                with open(questions_file, 'r') as f:
                    questions = json.load(f)
            except FileNotFoundError:
                questions = []
            except json.JSONDecodeError:
                questions = []
            
            # Add new question
            new_question = {
                "question": question,
                "hint": hint
            }
            questions.append(new_question)
            
            # Save back to file
            with open(questions_file, 'w') as f:
                json.dump(questions, f, indent=2)
            
            # Reload questions in the game cog
            game_cog = self.bot.get_cog('GameCog')
            if game_cog:
                game_cog.questions = game_cog.load_questions()
            
            embed = discord.Embed(
                title="<:noia:1402845367493595147>  **Question Added**",
                description=f"> **Question:** {question}\n> **Hint:** {hint}",
                color=0xa6b3c2
            )
            embed.add_field(
                name="**Total Questions**",
                value=f"> {len(questions)} *questions now available*",
                inline=False
            )
            
            await interaction.response.send_message(embed=embed)
            
        except Exception as e:
            logger.error(f"Error adding question: {e}")
            await interaction.response.send_message(
                f"❌ Error adding question: {e}", 
                ephemeral=True
            )

async def setup(bot):
    await bot.add_cog(AdminCog(bot))

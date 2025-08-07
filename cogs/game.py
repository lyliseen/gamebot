"""
Game commands and logic for the Chameleon bot
"""
import discord
from discord.ext import commands
from discord import app_commands
import asyncio
import random
import json
import logging
from collections import defaultdict

logger = logging.getLogger(__name__)

class VotingView(discord.ui.View):
    def __init__(self, session, voting_message, timeout=20):
        super().__init__(timeout=timeout)
        self.session = session
        self.voting_message = voting_message
        self.votes = {}
        
        # Create dropdown with player options
        options = []
        for player in session.players:
            options.append(discord.SelectOption(
                label=player.display_name,
                value=str(player.id),
                description=f"Vote to eliminate {player.display_name}"
            ))
        
        select = VotingSelect(options, self.session, self.votes, self)
        self.add_item(select)
    
    async def on_timeout(self):
        # Process votes when time runs out
        await self.process_votes()
    
    async def update_voting_embed(self):
        # Count current votes
        vote_counts = defaultdict(int)
        for voter, voted_player_id in self.votes.items():
            voted_player = discord.utils.get(self.session.players, id=int(voted_player_id))
            if voted_player:
                vote_counts[voted_player] += 1
        
        # Update embed with current vote counts
        voting_embed = discord.Embed(
            title="<:noia:1402845372023574649> **Voting Phase**",
            description="> *Vote for who you think is the Chameleon!*\n> *Use the dropdown below to vote:*",
            color=0xa6b3c2
        )
        
        vote_text = ""
        for player in self.session.players:
            votes = vote_counts.get(player, 0)
            vote_text += f"> {player.display_name} ({votes})\n"
        
        voting_embed.add_field(name="Candidates", value=vote_text, inline=False)
        voting_embed.add_field(
            name="Time Limit", 
            value="> *20 seconds*", 
            inline=False
        )
        
        await self.voting_message.edit(embed=voting_embed, view=self)
    
    async def process_votes(self):
        # Disable the dropdown
        for item in self.children:
            item.disabled = True
        await self.voting_message.edit(view=self)
        
        if not self.votes:
            # No votes, random elimination
            voted_out = random.choice(self.session.players)
        else:
            # Count votes
            vote_counts = defaultdict(int)
            for voter, voted_player_id in self.votes.items():
                voted_player = discord.utils.get(self.session.players, id=int(voted_player_id))
                if voted_player:
                    vote_counts[voted_player] += 1
            
            # Find who got the most votes
            max_votes = max(vote_counts.values())
            tied_players = [player for player, count in vote_counts.items() if count == max_votes]
            
            if len(tied_players) > 1:
                # Handle tie - continue to next round
                await self.handle_tie_continue(tied_players, vote_counts)
                return
            else:
                voted_out = tied_players[0]
        
        # Process elimination
        game_cog = self.session.bot.get_cog('GameCog')
        await game_cog.handle_elimination(self.session, voted_out)
    
    async def handle_tie_continue(self, tied_players, vote_counts):
        # Create embed showing tie results and continuing
        tie_embed = discord.Embed(
            title="<:noia:1402845372023574649> **Voting Results - Tie!**",
            description="> *Multiple players tied! Starting new round.*",
            color=0xa6b3c2
        )
        
        vote_text = ""
        for player in self.session.players:
            votes = vote_counts.get(player, 0)
            vote_text += f"> {player.display_name} ({votes})\n"
        
        tie_embed.add_field(name="Vote Results", value=vote_text, inline=False)
        await self.session.game_channel.send(embed=tie_embed)
        
        # Continue game with remaining players
        game_cog = self.session.bot.get_cog('GameCog')
        await game_cog.continue_game(self.session, self.session.players)

class VotingSelect(discord.ui.Select):
    def __init__(self, options, session, votes, view):
        super().__init__(placeholder="Choose who to vote out...", options=options)
        self.session = session
        self.votes = votes
        self.voting_view = view
    
    async def callback(self, interaction: discord.Interaction):
        if interaction.user not in self.session.players:
            await interaction.response.send_message("You're not in this game!", ephemeral=True)
            return
        
        self.votes[interaction.user] = self.values[0]
        voted_player = discord.utils.get(self.session.players, id=int(self.values[0]))
        
        await interaction.response.send_message(f"You voted for {voted_player.display_name}!", ephemeral=True)
        
        # Update the voting embed with new counts
        await self.voting_view.update_voting_embed()
        
        # Check if everyone voted
        if len(self.votes) >= len(self.session.players):
            await self.voting_view.process_votes()

class GameSession:
    def __init__(self, guild, host, bot):
        self.guild = guild
        self.host = host
        self.bot = bot
        self.players = [host]
        self.game_channel = None
        self.state = "setup"  # setup, collecting_answers, discussion, voting, ended
        self.chameleon = None
        self.question = None
        self.hint = None
        self.answers = {}
        self.votes = {}
        self.discussion_time = 120  # 2 minutes
        self.voting_time = 60  # 1 minute
    
    def add_player(self, user):
        """Add a player to the game"""
        if user not in self.players and self.state == "setup":
            self.players.append(user)
            return True
        return False
    
    def remove_player(self, user):
        """Remove a player from the game"""
        if user in self.players and self.state == "setup":
            self.players.remove(user)
            return True
        return False
    
    def is_ready_to_start(self):
        """Check if game can start"""
        return len(self.players) >= 3 and self.state == "setup"

class GameCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.questions = self.load_questions()
    
    def load_questions(self):
        """Load questions from file"""
        try:
            with open('game_data/questions.json', 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            logger.error("Questions file not found!")
            return []
        except json.JSONDecodeError:
            logger.error("Error decoding questions file!")
            return []
    
    @app_commands.command(name="play-chameleon", description="Start a new Chameleon game")
    async def play_chameleon(self, interaction: discord.Interaction):
        """Start game setup"""
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
            return
            
        # Check if user can host
        if not self.bot.config.can_host(interaction.guild.id, interaction.user.roles):
            await interaction.response.send_message(
                "❌ You don't have permission to host games in this server.", 
                ephemeral=True
            )
            return
        
        # Check if there's already an active game
        if self.bot.get_game_session(interaction.guild.id):
            await interaction.response.send_message(
                "❌ There's already an active game in this server! Only one game can run at a time.", 
                ephemeral=True
            )
            return
        
        # Create new game session
        session = GameSession(interaction.guild, interaction.user, self.bot)
        self.bot.set_game_session(interaction.guild.id, session)
        
        embed = discord.Embed(
            title="゛<:chameleon:1402851053736562770> **Chameleon Game Setup**",
            description=f"> *Host: {interaction.user.mention}*\n> *Players: 1/20*",
            color=0xa6b3c2
        )
        embed.add_field(
            name="゛<:noia:1402845374003155046> **How to Join**",
            value="> *Use /join to join the game!*\n> *Minimum 3 players needed to start.*",
            inline=False
        )
        embed.add_field(
            name="\u200b",
            value="-# **Host can use /start-chameleon when ready.**",
            inline=False
        )
        
        await interaction.response.send_message(embed=embed)
    
    @app_commands.command(name="join", description="Join the current Chameleon game")
    async def join_game(self, interaction: discord.Interaction):
        """Join the active game"""
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
            return
            
        session = self.bot.get_game_session(interaction.guild.id)
        
        if not session:
            await interaction.response.send_message(
                "❌ No active game to join! Use `/play-chameleon` to start one.", 
                ephemeral=True
            )
            return
        
        if session.state != "setup":
            await interaction.response.send_message(
                "❌ The game has already started! You can't join now.", 
                ephemeral=True
            )
            return
        
        if session.add_player(interaction.user):
            embed = discord.Embed(
                title="<:noia:1402845367493595147> **Joined Game!**",
                description=f"> **Players ({len(session.players)}):**\n" + 
                           "\n".join([f"> • {player.mention}" for player in session.players]),
                color=0xa6b3c2
            )
            
            if len(session.players) >= 3:
                embed.add_field(
                    name="Ready to Start!",
                    value=f"{session.host.mention} can now use `/start-chameleon`",
                    inline=False
                )
            else:
                embed.add_field(
                    name="Need More Players",
                    value=f"Need {3 - len(session.players)} more player(s) to start.",
                    inline=False
                )
            
            await interaction.response.send_message(embed=embed)
        else:
            await interaction.response.send_message(
                "❌ You're already in the game!", 
                ephemeral=True
            )
    
    @app_commands.command(name="start-chameleon", description="Start the Chameleon game")
    async def start_chameleon(self, interaction: discord.Interaction):
        """Start the actual game"""
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
            return
            
        session = self.bot.get_game_session(interaction.guild.id)
        
        if not session:
            await interaction.response.send_message(
                "❌ No active game to start! Use `/play-chameleon` first.", 
                ephemeral=True
            )
            return
        
        if interaction.user != session.host:
            await interaction.response.send_message(
                "❌ Only the host can start the game!", 
                ephemeral=True
            )
            return
        
        if not session.is_ready_to_start():
            await interaction.response.send_message(
                f"❌ Need at least 3 players to start! Current: {len(session.players)}", 
                ephemeral=True
            )
            return
        
        await interaction.response.defer()
        
        try:
            # Create game channel
            category_id = self.bot.config.get_category_id(interaction.guild.id)
            category = None
            if category_id:
                category = interaction.guild.get_channel(category_id)
            
            # Create temporary game channel
            overwrites = {
                interaction.guild.default_role: discord.PermissionOverwrite(read_messages=False),
                interaction.guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True)
            }
            
            # Add permissions for all players
            for player in session.players:
                overwrites[player] = discord.PermissionOverwrite(read_messages=True, send_messages=True)
            
            session.game_channel = await interaction.guild.create_text_channel(
                f"chameleon-game-{random.randint(1000, 9999)}",
                category=category,
                overwrites=overwrites,
                topic="Chameleon game in progress - temporary channel"
            )
            
            # Select random question and assign roles
            if not self.questions:
                await interaction.followup.send("❌ No questions available! Contact an admin.")
                return
            
            question_data = random.choice(self.questions)
            session.question = question_data['question']
            session.hint = question_data['hint']
            session.chameleon = random.choice(session.players)
            session.state = "collecting_answers"
            
            # Send role messages via DM
            await self.send_role_messages(session)
            
            # Notify in original channel
            embed = discord.Embed(
                title="<:noia:1402845374003155046> **Game Started!**",
                description=f"> Game channel created: {session.game_channel.mention}\n"
                           f"> Check your DMs for your role and question!",
                color=0xa6b3c2
            )
            embed.add_field(
                name="Players",
                value="\n".join([f"• {player.mention}" for player in session.players]),
                inline=False
            )
            
            # Welcome message in game channel
            welcome_embed = discord.Embed(
                title="<:chameleon:1402851053736562770> **Welcome to The Chameleon!**",
                description="> *Everyone has been sent their roles via DM. Please check your messages!*",
                color=0xa6b3c2
            )
            await session.game_channel.send(embed=welcome_embed)
            
            # Send DMs and start collecting answers
            await self.send_role_messages(session)
            
            # Immediate message in original channel AFTER everything is set up
            redirect_embed = discord.Embed(
                title="<:noia:1402845374003155046> **Game Started!**",
                description=f"> Check your DMs and answer, then go to {session.game_channel.mention} to proceed",
                color=0xa6b3c2
            )
            await interaction.followup.send(embed=redirect_embed)
            
        except Exception as e:
            logger.error(f"Error starting game: {e}")
            await interaction.followup.send(f"> *go to {session.game_channel.mention} to proceed*")
    
    async def send_role_messages(self, session):
        """Send role assignments and questions to players"""
        for player in session.players:
            try:
                if player == session.chameleon:
                    # Send chameleon embed
                    chameleon_embed = discord.Embed(
                        title="<:chameleon:1402851053736562770> **You are the Chameleon**",
                        description="> *Everyone else will receive the same question. You will not — but you'll get a hint. Try to blend in without getting caught!*",
                        color=0xa6b3c2
                    )
                    chameleon_embed.add_field(
                        name="<:noia:1402845369024643243> **Your Hint**",
                        value=f"> {session.hint}",
                        inline=False
                    )
                    chameleon_embed.add_field(
                        name="<:noia:1402845374003155046> **Enter your answer:**",
                        value="> *Reply to this message with your answer*",
                        inline=False
                    )
                    await player.send(embed=chameleon_embed)
                else:
                    # Send innocent embed
                    innocent_embed = discord.Embed(
                        title="<:noia:1402845367493595147> **You are Innocent**",
                        description="> *You and the other players will all get the same question. Answer wisely — there's a Chameleon among you trying to blend in!*",
                        color=0xa6b3c2
                    )
                    innocent_embed.add_field(
                        name="<:noia:1402845374003155046> **Your Question**",
                        value=f"> {session.question}",
                        inline=False
                    )
                    innocent_embed.add_field(
                        name="<:noia:1402845374003155046> **Enter your answer:**",
                        value="> *Reply to this message with your answer*",
                        inline=False
                    )
                    await player.send(embed=innocent_embed)
                
            except discord.Forbidden:
                logger.warning(f"Couldn't DM {player.name}")
                await session.game_channel.send(
                    f"⚠️ Couldn't send DM to {player.mention}. Please enable DMs from server members!"
                )
        
        # Start collecting answers
        await self.collect_answers(session)
    
    async def collect_answers(self, session):
        """Collect answers from all players"""
        def check(message):
            return (message.author in session.players and 
                   isinstance(message.channel, discord.DMChannel))
        
        timeout_time = 20  # 20 seconds to answer
        start_time = asyncio.get_event_loop().time()
        
        while len(session.answers) < len(session.players):
            remaining_time = timeout_time - (asyncio.get_event_loop().time() - start_time)
            if remaining_time <= 0:
                break
            
            try:
                message = await self.bot.wait_for('message', check=check, timeout=min(remaining_time, 10))
                
                if message.author not in session.answers:
                    session.answers[message.author] = message.content
                    await message.add_reaction("✅")
                    
                    # Tell user to proceed back to game channel
                    proceed_embed = discord.Embed(
                        description=f"> *proceed back to {session.game_channel.mention}*",
                        color=0xa6b3c2
                    )
                    await message.author.send(embed=proceed_embed)
                    
                    # Update progress in game channel
                    progress_embed = discord.Embed(
                        title="<:noia:1402845374003155046> **Answer Collection Progress**",
                        description=f"> Answers received: {len(session.answers)}/{len(session.players)}",
                        color=0xa6b3c2
                    )
                    await session.game_channel.send(embed=progress_embed)
                
            except asyncio.TimeoutError:
                continue
        
        # Proceed to reveal phase
        await self.reveal_answers(session)
    
    async def reveal_answers(self, session):
        """Reveal all answers and start discussion"""
        session.state = "discussion"
        
        # Lock the channel for discussion
        await session.game_channel.set_permissions(
            session.game_channel.guild.default_role,
            send_messages=False
        )
        for player in session.players:
            await session.game_channel.set_permissions(player, send_messages=False)
        
        # Show question and answers
        reveal_embed = discord.Embed(
            title="<:noia:1402845365933182976> **Question & Answers Revealed**",
            description=f"> **Question:** {session.question}",
            color=0xa6b3c2
        )
        
        answer_text = ""
        for i, (player, answer) in enumerate(session.answers.items(), 1):
            answer_text += f"{i}. **{player.display_name}:** {answer}\n"
        
        reveal_embed.add_field(name="Answers", value=answer_text, inline=False)
        reveal_embed.add_field(
            name="Discussion Phase",
            value="> *Discuss for 30 seconds, then vote!*",
            inline=False
        )
        
        await session.game_channel.send(embed=reveal_embed)
        
        # Unlock channel for discussion
        for player in session.players:
            await session.game_channel.set_permissions(player, send_messages=True)
        
        # Wait for discussion time (30 seconds)
        await asyncio.sleep(30)
        
        # Start voting
        await self.start_voting(session)
    
    async def start_voting(self, session):
        """Start the voting phase"""
        session.state = "voting"
        
        # Lock channel again
        for player in session.players:
            await session.game_channel.set_permissions(player, send_messages=False)
        
        # Create voting embed
        voting_embed = discord.Embed(
            title="<:noia:1402845372023574649> **Voting Phase**",
            description="> *Vote for who you think is the Chameleon!*\n> *Use the dropdown below to vote:*",
            color=0xa6b3c2
        )
        
        vote_text = ""
        for player in session.players:
            vote_text += f"> {player.display_name} (0)\n"
        
        voting_embed.add_field(name="Candidates", value=vote_text, inline=False)
        voting_embed.add_field(
            name="Time Limit", 
            value="> *20 seconds*", 
            inline=False
        )
        
        # Send voting message first
        voting_message = await session.game_channel.send(embed=voting_embed)
        
        # Create and attach voting view with dropdown
        view = VotingView(session, voting_message, timeout=20)
        await voting_message.edit(view=view)
    

    
    async def handle_elimination(self, session, voted_out):
        """Handle player elimination and game end conditions"""
        elimination_embed = discord.Embed(
            title="<:noia:1402845372023574649> **Voting Results**",
            description=f"> **{voted_out.display_name}** was voted out!",
            color=0xa6b3c2
        )
        
        if voted_out == session.chameleon:
            elimination_embed.add_field(
                name="<:chameleon:1402851053736562770> **Chameleon Caught!**",
                value="> *The Chameleon has been eliminated! Innocents win!*",
                inline=False
            )
            await session.game_channel.send(embed=elimination_embed)
            await self.end_game(session, None, "innocent")
        else:
            elimination_embed.add_field(
                name="😈 Chameleon Survives!",
                value=f"**{session.chameleon.display_name}** was the Chameleon and wins!",
                inline=False
            )
            await session.game_channel.send(embed=elimination_embed)
            await self.end_game(session, session.chameleon, "chameleon")
    

    
    async def continue_game(self, session, remaining_players):
        """Continue the game with remaining players - for ties only"""
        continue_embed = discord.Embed(
            title="<:noia:1402845374003155046> **No Elimination - Game Continues!**",
            description=f"> *Vote was tied! Same round continues with {len(remaining_players)} players.*",
            color=0xa6b3c2
        )
        await session.game_channel.send(embed=continue_embed)
        
        # Reset only voting state, keep same question and roles
        session.votes = {}
        session.state = "discussion"
        
        await asyncio.sleep(3)
        # Start new voting without changing question/answers
        await self.start_voting(session)
    
    async def end_game(self, session, winner, winning_team):
        """End the game and update statistics"""
        try:
            # Update player statistics
            for player in session.players:
                if winning_team == "chameleon" and player == session.chameleon:
                    self.bot.database.add_win(session.guild.id, player.id, "chameleon")
                elif winning_team == "innocent" and player != session.chameleon:
                    self.bot.database.add_win(session.guild.id, player.id, "innocent")
                else:
                    self.bot.database.add_game_played(session.guild.id, player.id)
            
            # Final game summary
            final_embed = discord.Embed(
                title="<:noia:1402845375206916196> **Game Over!**",
                description=f"> **The Chameleon was:** {session.chameleon.mention}",
                color=0xa6b3c2
            )
            
            if winning_team == "chameleon":
                final_embed.add_field(name="🦎 Winner", value="Chameleon!", inline=True)
            else:
                final_embed.add_field(name="😇 Winners", value="Innocents!", inline=True)
            
            final_embed.add_field(
                name="📊 Question",
                value=session.question,
                inline=False
            )
            
            await session.game_channel.send(embed=final_embed)
            
            # Wait a bit before cleanup
            await asyncio.sleep(10)
            
            # Clean up
            await session.game_channel.delete()
            self.bot.remove_game_session(session.guild.id)
            
        except Exception as e:
            logger.error(f"Error ending game: {e}")
            # Emergency cleanup
            if session.game_channel:
                try:
                    await session.game_channel.delete()
                except:
                    pass
            self.bot.remove_game_session(session.guild.id)
    
    @app_commands.command(name="leaderboard", description="View the server leaderboard")
    async def leaderboard(self, interaction: discord.Interaction):
        """Display server leaderboard"""
        if not interaction.guild:
            await interaction.response.send_message("❌ This command can only be used in a server.", ephemeral=True)
            return
            
        players = self.bot.database.get_guild_leaderboard(interaction.guild.id)
        
        if not players:
            embed = discord.Embed(
                title="゛<:noia:1402846105640898730> ***top 5 lb***",
                description="No games played yet! Use `/play-chameleon` to start.",
                color=0xa6b3c2
            )
            await interaction.response.send_message(embed=embed)
            return
        
        leaderboard_text = ""
        position_names = ["1st", "2nd", "3rd", "4th", "5th"]
        runners_up = []
        
        for i, player in enumerate(players[:5]):
            try:
                user = interaction.guild.get_member(player['user_id'])
                username = user.display_name if user else f"Unknown User ({player['user_id']})"
                
                position = position_names[i] if i < 5 else f"{i+1}th"
                leaderboard_text += (
                    f"{position} : {username}\n"
                    f"<:z_reply:1384503027687362640>innocent wins: {player['innocent_wins']}\n"
                    f"<:z_reply:1384503027687362640>chameleon wins: {player['chameleon_wins']}\n\n"
                )
            except Exception as e:
                logger.error(f"Error formatting leaderboard entry: {e}")
                continue
        
        # Add runners up if there are more than 5 players
        if len(players) > 5:
            for player in players[5:7]:  # Show 2 runners up
                try:
                    user = interaction.guild.get_member(player['user_id'])
                    username = user.display_name if user else f"Unknown User ({player['user_id']})"
                    runners_up.append(username)
                except:
                    continue
        
        if runners_up:
            leaderboard_text += f"-# *runerups : {' & '.join(runners_up)}*"
        
        embed = discord.Embed(
            title="゛<:noia:1402846105640898730> ***top 5 lb***",
            description=leaderboard_text if leaderboard_text else "Error loading leaderboard data.",
            color=0xa6b3c2
        )
        
        await interaction.response.send_message(embed=embed)

async def setup(bot):
    await bot.add_cog(GameCog(bot))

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

logger = logging.getLogger(__name__)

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
            
            await interaction.followup.send(embed=embed)
            
            # Welcome message in game channel
            welcome_embed = discord.Embed(
                title="<:chameleon:1402851053736562770> **Welcome to The Chameleon!**",
                description="> *Everyone has been sent their roles via DM. Please check your messages!*",
                color=0xa6b3c2
            )
            await session.game_channel.send(embed=welcome_embed)
            
        except Exception as e:
            logger.error(f"Error starting game: {e}")
            await interaction.followup.send(f"❌ Error starting game: {e}")
    
    async def send_role_messages(self, session):
        """Send role assignments and questions to players"""
        innocent_message = """゛‿ <:xx_blank:1308798611726794793> *you are 𝗶𝗻𝗻𝗼𝗰𝗲𝗻𝘁* <:xx_blank:1308798611726794793>︵ <:noia:1402845367493595147>
You and the other players will all get the same question. Answer wisely — there's a Chameleon among you trying to blend in!"""
        
        chameleon_message = """゛‿ <:xx_blank:1308798611726794793> *you are the 𝗖𝗵𝗮𝗺𝗲𝗹𝗲𝗼𝗻* <:xx_blank:1308798611726794793>︵ <:noia:1402845369024643243>
Everyone else will receive the same question. You will not — but you'll get a hint. Try to blend in without getting caught!"""
        
        for player in session.players:
            try:
                if player == session.chameleon:
                    # Send chameleon message and hint
                    await player.send(chameleon_message)
                    await player.send(f"**Hint:** {session.hint}")
                else:
                    # Send innocent message and question
                    await player.send(innocent_message)
                    await player.send(f"**Question:** {session.question}")
                
                # Ask for answer
                await player.send("✍️ **Enter your answer:**")
                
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
        
        timeout_time = 300  # 5 minutes to answer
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
            value=f"Discuss for {session.discussion_time} seconds, then vote!",
            inline=False
        )
        
        await session.game_channel.send(embed=reveal_embed)
        
        # Unlock channel for discussion
        for player in session.players:
            await session.game_channel.set_permissions(player, send_messages=True)
        
        # Wait for discussion time
        await asyncio.sleep(session.discussion_time)
        
        # Start voting
        await self.start_voting(session)
    
    async def start_voting(self, session):
        """Start the voting phase"""
        session.state = "voting"
        session.votes = {}
        
        # Lock channel again
        for player in session.players:
            await session.game_channel.set_permissions(player, send_messages=False)
        
        # Create voting embed
        voting_embed = discord.Embed(
            title="<:noia:1402845372023574649> **Voting Phase**",
            description="> *Vote for who you think is the Chameleon!*\n> *React with the corresponding number:*",
            color=0xa6b3c2
        )
        
        vote_text = ""
        for i, player in enumerate(session.players, 1):
            vote_text += f"{i}️⃣ {player.display_name}\n"
        
        voting_embed.add_field(name="Candidates", value=vote_text, inline=False)
        voting_embed.add_field(
            name="Time Limit",
            value=f"{session.voting_time} seconds to vote!",
            inline=False
        )
        
        vote_message = await session.game_channel.send(embed=voting_embed)
        
        # Add number reactions
        number_emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
        for i in range(len(session.players)):
            await vote_message.add_reaction(number_emojis[i])
        
        # Collect votes
        await asyncio.sleep(session.voting_time)
        
        # Process results
        await self.process_voting_results(session, vote_message)
    
    async def process_voting_results(self, session, vote_message):
        """Process voting results and determine winner"""
        # Refresh message to get updated reactions
        vote_message = await session.game_channel.fetch_message(vote_message.id)
        
        vote_counts = {}
        number_emojis = ["1️⃣", "2️⃣", "3️⃣", "4️⃣", "5️⃣", "6️⃣", "7️⃣", "8️⃣", "9️⃣", "🔟"]
        
        for i, player in enumerate(session.players):
            emoji = number_emojis[i]
            reaction = discord.utils.get(vote_message.reactions, emoji=emoji)
            if reaction:
                # Subtract 1 for bot's reaction
                vote_counts[player] = reaction.count - 1
            else:
                vote_counts[player] = 0
        
        # Find player with most votes
        if vote_counts:
            voted_out = max(vote_counts, key=vote_counts.get)
            max_votes = vote_counts[voted_out]
            
            # Check for ties
            tied_players = [p for p, v in vote_counts.items() if v == max_votes]
            
            if len(tied_players) > 1:
                await self.handle_tie(session, tied_players)
                return
        else:
            # No votes, random elimination
            voted_out = random.choice(session.players)
        
        await self.handle_elimination(session, voted_out)
    
    async def handle_tie(self, session, tied_players):
        """Handle voting ties"""
        tie_embed = discord.Embed(
            title="<:noia:1402845372023574649> **Voting Tie!**",
            description=f"> Tied players: {', '.join([p.display_name for p in tied_players])}\n"
                       "> *Randomly selecting one...*",
            color=0xa6b3c2
        )
        await session.game_channel.send(embed=tie_embed)
        
        await asyncio.sleep(3)
        voted_out = random.choice(tied_players)
        await self.handle_elimination(session, voted_out)
    
    async def handle_elimination(self, session, voted_out):
        """Handle player elimination and game end conditions"""
        elimination_embed = discord.Embed(
            title="<:noia:1402845372023574649> **Voting Results**",
            description=f"> **{voted_out.display_name}** was voted out!",
            color=0xa6b3c2
        )
        
        if voted_out == session.chameleon:
            elimination_embed.add_field(
                name="🦎 Chameleon Caught!",
                value="The Chameleon has one chance to guess the original question to win!",
                inline=False
            )
            await session.game_channel.send(embed=elimination_embed)
            await self.chameleon_final_guess(session)
        else:
            elimination_embed.add_field(
                name="😈 Chameleon Survives!",
                value=f"**{session.chameleon.display_name}** was the Chameleon and wins!",
                inline=False
            )
            await session.game_channel.send(embed=elimination_embed)
            await self.end_game(session, session.chameleon, "chameleon")
    
    async def chameleon_final_guess(self, session):
        """Handle Chameleon's final guess attempt"""
        try:
            guess_embed = discord.Embed(
                title="<:chameleon:1402851053736562770> **Chameleon's Final Chance**",
                description=f"> {session.chameleon.mention}, you have 60 seconds to guess the original question!",
                color=0xa6b3c2
            )
            await session.game_channel.send(embed=guess_embed)
            
            def check(message):
                return (message.author == session.chameleon and 
                       message.channel == session.game_channel)
            
            # Temporarily allow chameleon to speak
            await session.game_channel.set_permissions(session.chameleon, send_messages=True)
            
            try:
                guess_message = await self.bot.wait_for('message', check=check, timeout=60)
                guess = guess_message.content.lower().strip()
                correct_answer = session.question.lower().strip()
                
                # Simple similarity check (could be improved)
                if guess in correct_answer or correct_answer in guess:
                    result_embed = discord.Embed(
                        title="<:noia:1402845375206916196> **Chameleon Wins!**",
                        description=f"> **Correct guess:** {guess_message.content}\n"
                                   f"> **Original question:** {session.question}",
                        color=0xa6b3c2
                    )
                    await session.game_channel.send(embed=result_embed)
                    await self.end_game(session, session.chameleon, "chameleon")
                else:
                    result_embed = discord.Embed(
                        title="<:noia:1402845367493595147> **Wrong Guess!**",
                        description=f"> **Guess:** {guess_message.content}\n"
                                   f"> **Correct question:** {session.question}\n"
                                   "> *Innocents win!*",
                        color=0xa6b3c2
                    )
                    await session.game_channel.send(embed=result_embed)
                    
                    # Check if enough players remain for another round
                    remaining_players = [p for p in session.players if p != session.chameleon]
                    if len(remaining_players) >= 3:
                        await self.continue_game(session, remaining_players)
                    else:
                        await self.end_game(session, None, "innocent")
                        
            except asyncio.TimeoutError:
                timeout_embed = discord.Embed(
                    title="<:noia:1402845367493595147> **Time's Up!**",
                    description="> *Chameleon didn't guess in time. Innocents win!*",
                    color=0xa6b3c2
                )
                await session.game_channel.send(embed=timeout_embed)
                await self.end_game(session, None, "innocent")
        
        except Exception as e:
            logger.error(f"Error in chameleon final guess: {e}")
            await self.end_game(session, None, "innocent")
    
    async def continue_game(self, session, remaining_players):
        """Continue the game with remaining players"""
        continue_embed = discord.Embed(
            title="<:noia:1402845374003155046> **Game Continues!**",
            description=f"> *Enough players remain. Starting new round with {len(remaining_players)} players!*",
            color=0xa6b3c2
        )
        await session.game_channel.send(embed=continue_embed)
        
        # Reset game state for new round
        session.players = remaining_players
        session.answers = {}
        session.votes = {}
        session.chameleon = random.choice(session.players)
        session.state = "collecting_answers"
        
        # Select new question
        question_data = random.choice(self.questions)
        session.question = question_data['question']
        session.hint = question_data['hint']
        
        await asyncio.sleep(3)
        await self.send_role_messages(session)
    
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

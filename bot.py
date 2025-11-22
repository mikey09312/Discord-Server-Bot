import discord
from discord.ext import commands
import json
import os
from datetime import timedelta, datetime
import asyncio
import random

CONFIG_FILE = "config.json"
BACKUP_FILE = "server_backup.json"

intents = discord.Intents.all()

bot = commands.Bot(command_prefix='.', intents=intents, help_command=None)

spam_tasks = {}
spam_user_tasks = {}
nuke_task = None
rainbow_task = None
start_time = None

def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r') as f:
            return json.load(f)
    return {"token": None, "allowed_user_ids": [], "prefix": "."}

def save_config(token=None, user_id=None, prefix=None):
    config = load_config()
    if token is not None:
        config["token"] = token
    if user_id is not None:
        if "allowed_user_ids" not in config:
            config["allowed_user_ids"] = []
        if user_id not in config["allowed_user_ids"]:
            config["allowed_user_ids"].append(user_id)
    if prefix is not None:
        config["prefix"] = prefix
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f, indent=4)

def get_allowed_user_ids():
    config = load_config()
    return config.get("allowed_user_ids", [])

def get_token():
    config = load_config()
    return config.get("token")

def get_prefix():
    config = load_config()
    return config.get("prefix", ".")

def is_allowed_user():
    async def predicate(ctx):
        allowed_ids = get_allowed_user_ids()
        if not allowed_ids:
            await ctx.send("❌ No allowed user IDs configured!")
            return False
        if ctx.author.id not in allowed_ids:
            return False
        return True
    return commands.check(predicate)

@bot.event
async def on_ready():
    global start_time
    start_time = datetime.utcnow()
    
    print(f'✅ Bot is online as {bot.user.name} (ID: {bot.user.id})')
    print(f'✅ Allowed User IDs: {get_allowed_user_ids()}')
    print(f'✅ Prefix: {get_prefix()}')
    print(f'✅ Servers: {len(bot.guilds)}')
    print('━' * 50)
    
    allowed_ids = get_allowed_user_ids()
    for allowed_id in allowed_ids:
        try:
            user = await bot.fetch_user(allowed_id)
            embed = discord.Embed(
                title="🟢 Bot Online",
                description=f"**{bot.user.name}** is now online and ready!",
                color=discord.Color.green(),
                timestamp=discord.utils.utcnow()
            )
            embed.add_field(name="Bot Name", value=bot.user.name, inline=True)
            embed.add_field(name="Bot ID", value=bot.user.id, inline=True)
            embed.add_field(name="Servers", value=len(bot.guilds), inline=True)
            embed.add_field(name="Prefix", value=get_prefix(), inline=True)
            embed.set_thumbnail(url=bot.user.display_avatar.url if bot.user.display_avatar else None)
            embed.set_footer(text="Bot Status", icon_url=bot.user.display_avatar.url if bot.user.display_avatar else None)
            
            await user.send(embed=embed)
            print(f"✅ Sent online notification to user {allowed_id}")
        except Exception as e:
            print(f"❌ Failed to send online notification to {allowed_id}: {e}")

@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CheckFailure):
        return
    elif isinstance(error, commands.CommandNotFound):
        return
    else:
        print(f"Error: {error}")

@bot.command(name='help')
@is_allowed_user()
async def help_command(ctx, page: int = 1):
    prefix = get_prefix()
    
    pages = []
    
    page1 = discord.Embed(title="📋 Bot Commands - Page 1/6", color=discord.Color.blue())
    page1.add_field(
        name="🧹 Moderation Commands",
        value=(
            f"`{prefix}clear [amount]` - Delete X messages (max 100)\n"
            f"`{prefix}kick @user [reason]` - Kick a member\n"
            f"`{prefix}ban @user [reason]` - Ban a member\n"
            f"`{prefix}unban [user_id]` - Unban a user by ID\n"
            f"`{prefix}timeout @user [time]` - Timeout user (e.g., 10m, 1h)\n"
            f"`{prefix}massban` - Ban all members\n"
            f"`{prefix}masskick` - Kick all members\n"
            f"`{prefix}prune [days]` - Prune inactive members"
        ),
        inline=False
    )
    page1.set_footer(text=f"Use {prefix}help [page] to navigate • Page 1/6")
    pages.append(page1)
    
    page2 = discord.Embed(title="📋 Bot Commands - Page 2/6", color=discord.Color.blue())
    page2.add_field(
        name="📊 Server Management",
        value=(
            f"`{prefix}serverinfo` - Show server information\n"
            f"`{prefix}membercount` - Show member statistics\n"
            f"`{prefix}renameserver [name]` - Rename the server\n"
            f"`{prefix}changeicon [URL]` - Change server icon\n"
            f"`{prefix}changebanner [URL]` - Change server banner"
        ),
        inline=False
    )
    page2.add_field(
        name="👥 Member Management",
        value=(
            f"`{prefix}nickname @user [name]` - Change user's nickname\n"
            f"`{prefix}massnickname [name]` - Give everyone same nickname\n"
            f"`{prefix}removeallroles @user` - Remove all roles from user\n"
            f"`{prefix}infouser [@user]` - Get user information (DM)"
        ),
        inline=False
    )
    page2.set_footer(text=f"Use {prefix}help [page] to navigate • Page 2/6")
    pages.append(page2)
    
    page3 = discord.Embed(title="📋 Bot Commands - Page 3/6", color=discord.Color.blue())
    page3.add_field(
        name="🔒 Channel Control",
        value=(
            f"`{prefix}lock` - Lock current channel\n"
            f"`{prefix}unlock` - Unlock current channel\n"
            f"`{prefix}lockall` - Lock all channels\n"
            f"`{prefix}unlockall` - Unlock all channels\n"
            f"`{prefix}slowmode [seconds]` - Set slowmode\n"
            f"`{prefix}renameall [name]` - Rename all channels\n"
            f"`{prefix}clone #channel` - Clone a channel"
        ),
        inline=False
    )
    page3.add_field(
        name="💬 Message Commands",
        value=(
            f"`{prefix}say #channel [message]` - Send message to channel\n"
            f"`{prefix}dm @user [message]` - DM a user\n"
            f"`{prefix}announce [message]` - Send to all channels\n"
            f"`{prefix}embed [title] [description]` - Send an embed"
        ),
        inline=False
    )
    page3.set_footer(text=f"Use {prefix}help [page] to navigate • Page 3/6")
    pages.append(page3)
    
    page4 = discord.Embed(title="📋 Bot Commands - Page 4/6", color=discord.Color.blue())
    page4.add_field(
        name="🎭 Role Commands",
        value=(
            f"`{prefix}massrole @role` - Give role to all members\n"
            f"`{prefix}removerole @role` - Remove role from all\n"
            f"`{prefix}rolespam [name] [amount]` - Create colored roles\n"
            f"`{prefix}createroles [name] [amount]` - Create roles (max 50)\n"
            f"`{prefix}deleteall roles` - Delete all roles"
        ),
        inline=False
    )
    page4.add_field(
        name="📱 Channel Commands",
        value=(
            f"`{prefix}createchannels [name] [amount]` - Create channels (max 50)\n"
            f"`{prefix}deleteall channels` - Delete all channels\n"
            f"`{prefix}webhook [name] [message]` - Create webhook spam"
        ),
        inline=False
    )
    page4.set_footer(text=f"Use {prefix}help [page] to navigate • Page 4/6")
    pages.append(page4)
    
    page5 = discord.Embed(title="📋 Bot Commands - Page 5/6", color=discord.Color.blue())
    page5.add_field(
        name="💣 Raid Commands",
        value=(
            f"`{prefix}nuke [name] [invite]` - Nuke the server\n"
            f"`{prefix}endnuke` - Stop nuke process\n"
            f"`{prefix}raidmode [on/off]` - Toggle raid mode\n"
            f"`{prefix}spam [message] [amount]` - Spam messages\n"
            f"`{prefix}spamall [message]` - Spam all channels\n"
            f"`{prefix}spamuser @user` - DM spam user\n"
            f"`{prefix}endspamuser` - Stop all user spam\n"
            f"`{prefix}ghostping @user [amount]` - Ghost ping user\n"
            f"`{prefix}everyonespam [msg] [amount]` - @everyone spam"
        ),
        inline=False
    )
    page5.add_field(
        name="🎨 Fun Commands",
        value=(
            f"`{prefix}rainbow` - Get rainbow color role\n"
            f"`{prefix}avatar [@user]` - Show user's avatar\n"
            f"`{prefix}reaction [emoji] [amount]` - React to last message\n"
            f"`{prefix}movemember @user` - Move user between VC\n"
            f"`{prefix}massmove` - Move all users between VC"
        ),
        inline=False
    )
    page5.set_footer(text=f"Use {prefix}help [page] to navigate • Page 5/6")
    pages.append(page5)
    
    page6 = discord.Embed(title="📋 Bot Commands - Page 6/6", color=discord.Color.blue())
    page6.add_field(
        name="🔧 Config Commands",
        value=(
            f"`{prefix}prefix [new_prefix]` - Change bot prefix\n"
            f"`{prefix}addadmin [user_id]` - Add admin user\n"
            f"`{prefix}removeadmin [user_id]` - Remove admin user\n"
            f"`{prefix}listadmins` - Show all admins\n"
            f"`{prefix}backup` - Create server backup\n"
            f"`{prefix}restore` - Restore from backup"
        ),
        inline=False
    )
    page6.add_field(
        name="ℹ️ Info Commands",
        value=(
            f"`{prefix}ping` - Show bot latency\n"
            f"`{prefix}uptime` - Show bot uptime\n"
            f"`{prefix}botinfo` - Show bot statistics\n"
            f"`{prefix}bans` - Show all banned users\n"
            f"`{prefix}audit` - Show audit log (last 10)\n"
            f"`{prefix}oldest` - Show 10 oldest members\n"
            f"`{prefix}newest` - Show 10 newest members\n"
            f"`{prefix}boostinfo` - Show boost information"
        ),
        inline=False
    )
    page6.add_field(
        name="⚙️ Bot Control",
        value=(
            f"`{prefix}shutdownbot` - Shutdown the bot\n"
            f"`{prefix}help [page]` - Show this help menu"
        ),
        inline=False
    )
    page6.set_footer(text=f"Use {prefix}help [page] to navigate • Page 6/6")
    pages.append(page6)
    
    if page < 1 or page > len(pages):
        page = 1
    
    await ctx.send(embed=pages[page - 1])

@bot.command(name='ping')
@is_allowed_user()
async def ping(ctx):
    latency = round(bot.latency * 1000)
    embed = discord.Embed(title="🏓 Pong!", description=f"Latency: **{latency}ms**", color=discord.Color.green())
    await ctx.send(embed=embed)

@bot.command(name='uptime')
@is_allowed_user()
async def uptime(ctx):
    if start_time:
        delta = datetime.utcnow() - start_time
        hours, remainder = divmod(int(delta.total_seconds()), 3600)
        minutes, seconds = divmod(remainder, 60)
        days, hours = divmod(hours, 24)
        
        uptime_str = f"{days}d {hours}h {minutes}m {seconds}s"
        embed = discord.Embed(title="⏰ Bot Uptime", description=f"**{uptime_str}**", color=discord.Color.blue())
        await ctx.send(embed=embed)

@bot.command(name='botinfo')
@is_allowed_user()
async def botinfo(ctx):
    total_members = sum(guild.member_count for guild in bot.guilds)
    embed = discord.Embed(title="🤖 Bot Information", color=discord.Color.purple())
    embed.add_field(name="Bot Name", value=bot.user.name, inline=True)
    embed.add_field(name="Bot ID", value=bot.user.id, inline=True)
    embed.add_field(name="Servers", value=len(bot.guilds), inline=True)
    embed.add_field(name="Total Users", value=total_members, inline=True)
    embed.add_field(name="Prefix", value=get_prefix(), inline=True)
    embed.add_field(name="Latency", value=f"{round(bot.latency * 1000)}ms", inline=True)
    embed.set_thumbnail(url=bot.user.display_avatar.url if bot.user.display_avatar else None)
    await ctx.send(embed=embed)

@bot.command(name='serverinfo')
@is_allowed_user()
async def serverinfo(ctx):
    guild = ctx.guild
    embed = discord.Embed(title=f"📊 {guild.name}", color=discord.Color.blue())
    embed.set_thumbnail(url=guild.icon.url if guild.icon else None)
    embed.add_field(name="Server ID", value=guild.id, inline=True)
    embed.add_field(name="Owner", value=guild.owner.mention, inline=True)
    embed.add_field(name="Members", value=guild.member_count, inline=True)
    embed.add_field(name="Channels", value=len(guild.channels), inline=True)
    embed.add_field(name="Roles", value=len(guild.roles), inline=True)
    embed.add_field(name="Boosts", value=guild.premium_subscription_count, inline=True)
    embed.add_field(name="Created", value=f"<t:{int(guild.created_at.timestamp())}:F>", inline=False)
    await ctx.send(embed=embed)

@bot.command(name='membercount')
@is_allowed_user()
async def membercount(ctx):
    guild = ctx.guild
    total = guild.member_count
    humans = len([m for m in guild.members if not m.bot])
    bots = len([m for m in guild.members if m.bot])
    online = len([m for m in guild.members if m.status != discord.Status.offline])
    
    embed = discord.Embed(title="👥 Member Count", color=discord.Color.green())
    embed.add_field(name="Total", value=total, inline=True)
    embed.add_field(name="Humans", value=humans, inline=True)
    embed.add_field(name="Bots", value=bots, inline=True)
    embed.add_field(name="Online", value=online, inline=True)
    await ctx.send(embed=embed)

@bot.command(name='renameserver')
@is_allowed_user()
async def renameserver(ctx, *, name: str = None):
    if name is None:
        await ctx.send("❌ Usage: `.renameserver [name]`")
        return
    try:
        await ctx.guild.edit(name=name)
        await ctx.send(f"✅ Server renamed to **{name}**!")
    except:
        await ctx.send("❌ Failed to rename server!")

@bot.command(name='changeicon')
@is_allowed_user()
async def changeicon(ctx, url: str = None):
    if url is None:
        await ctx.send("❌ Usage: `.changeicon [URL]`")
        return
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                image_data = await resp.read()
        await ctx.guild.edit(icon=image_data)
        await ctx.send("✅ Server icon changed!")
    except:
        await ctx.send("❌ Failed to change icon!")

@bot.command(name='changebanner')
@is_allowed_user()
async def changebanner(ctx, url: str = None):
    if url is None:
        await ctx.send("❌ Usage: `.changebanner [URL]`")
        return
    try:
        import aiohttp
        async with aiohttp.ClientSession() as session:
            async with session.get(url) as resp:
                image_data = await resp.read()
        await ctx.guild.edit(banner=image_data)
        await ctx.send("✅ Server banner changed!")
    except:
        await ctx.send("❌ Failed to change banner!")

@bot.command(name='massban')
@is_allowed_user()
async def massban(ctx):
    msg = await ctx.send("💣 Starting mass ban...")
    banned = 0
    for member in ctx.guild.members:
        if member.id != ctx.author.id and member.id != bot.user.id:
            try:
                await member.ban(reason="Mass ban")
                banned += 1
            except:
                pass
    await msg.edit(content=f"✅ Banned {banned} members!")

@bot.command(name='masskick')
@is_allowed_user()
async def masskick(ctx):
    msg = await ctx.send("💣 Starting mass kick...")
    kicked = 0
    for member in ctx.guild.members:
        if member.id != ctx.author.id and member.id != bot.user.id:
            try:
                await member.kick(reason="Mass kick")
                kicked += 1
            except:
                pass
    await msg.edit(content=f"✅ Kicked {kicked} members!")

@bot.command(name='nickname')
@is_allowed_user()
async def nickname(ctx, member: discord.Member = None, *, name: str = None):
    if member is None or name is None:
        await ctx.send("❌ Usage: `.nickname @user [name]`")
        return
    try:
        await member.edit(nick=name)
        await ctx.send(f"✅ Changed {member.mention}'s nickname to **{name}**!")
    except:
        await ctx.send("❌ Failed to change nickname!")

@bot.command(name='massnickname')
@is_allowed_user()
async def massnickname(ctx, *, name: str = None):
    if name is None:
        await ctx.send("❌ Usage: `.massnickname [name]`")
        return
    msg = await ctx.send("🔄 Changing nicknames...")
    changed = 0
    for member in ctx.guild.members:
        try:
            await member.edit(nick=name)
            changed += 1
        except:
            pass
    await msg.edit(content=f"✅ Changed {changed} nicknames!")

@bot.command(name='removeallroles')
@is_allowed_user()
async def removeallroles(ctx, member: discord.Member = None):
    if member is None:
        await ctx.send("❌ Usage: `.removeallroles @user`")
        return
    try:
        await member.edit(roles=[])
        await ctx.send(f"✅ Removed all roles from {member.mention}!")
    except:
        await ctx.send("❌ Failed to remove roles!")

@bot.command(name='say')
@is_allowed_user()
async def say(ctx, channel: discord.TextChannel = None, *, message: str = None):
    if channel is None or message is None:
        await ctx.send("❌ Usage: `.say #channel [message]`")
        return
    try:
        await channel.send(message)
        await ctx.send(f"✅ Message sent to {channel.mention}!")
    except:
        await ctx.send("❌ Failed to send message!")

@bot.command(name='dm')
@is_allowed_user()
async def dm(ctx, member: discord.Member = None, *, message: str = None):
    if member is None or message is None:
        await ctx.send("❌ Usage: `.dm @user [message]`")
        return
    try:
        await member.send(message)
        await ctx.send(f"✅ DM sent to {member.mention}!")
    except:
        await ctx.send("❌ Failed to send DM!")

@bot.command(name='announce')
@is_allowed_user()
async def announce(ctx, *, message: str = None):
    if message is None:
        await ctx.send("❌ Usage: `.announce [message]`")
        return
    msg = await ctx.send("📢 Sending announcement to all channels...")
    sent = 0
    for channel in ctx.guild.text_channels:
        try:
            await channel.send(message)
            sent += 1
        except:
            pass
    await msg.edit(content=f"✅ Announcement sent to {sent} channels!")

@bot.command(name='embed')
@is_allowed_user()
async def embed_cmd(ctx, title: str = None, *, description: str = None):
    if title is None or description is None:
        await ctx.send("❌ Usage: `.embed [title] [description]`")
        return
    embed = discord.Embed(title=title, description=description, color=discord.Color.random())
    await ctx.send(embed=embed)

@bot.command(name='massrole')
@is_allowed_user()
async def massrole(ctx, role: discord.Role = None):
    if role is None:
        await ctx.send("❌ Usage: `.massrole @role`")
        return
    msg = await ctx.send(f"🔄 Giving {role.mention} to all members...")
    added = 0
    for member in ctx.guild.members:
        try:
            await member.add_roles(role)
            added += 1
        except:
            pass
    await msg.edit(content=f"✅ Added role to {added} members!")

@bot.command(name='removerole')
@is_allowed_user()
async def removerole(ctx, role: discord.Role = None):
    if role is None:
        await ctx.send("❌ Usage: `.removerole @role`")
        return
    msg = await ctx.send(f"🔄 Removing {role.mention} from all members...")
    removed = 0
    for member in ctx.guild.members:
        try:
            await member.remove_roles(role)
            removed += 1
        except:
            pass
    await msg.edit(content=f"✅ Removed role from {removed} members!")

@bot.command(name='rolespam')
@is_allowed_user()
async def rolespam(ctx, name: str = None, amount: int = None):
    if name is None or amount is None:
        await ctx.send("❌ Usage: `.rolespam [name] [amount]`")
        return
    if amount > 50:
        await ctx.send("❌ Max 50 roles!")
        return
    msg = await ctx.send(f"🎨 Creating {amount} colorful roles...")
    created = 0
    for i in range(amount):
        try:
            color = discord.Color.random()
            await ctx.guild.create_role(name=f"{name}-{i+1}", color=color)
            created += 1
        except:
            pass
    await msg.edit(content=f"✅ Created {created} roles!")

@bot.command(name='slowmode')
@is_allowed_user()
async def slowmode(ctx, seconds: int = None):
    if seconds is None:
        await ctx.send("❌ Usage: `.slowmode [seconds]`")
        return
    try:
        await ctx.channel.edit(slowmode_delay=seconds)
        await ctx.send(f"✅ Slowmode set to {seconds} seconds!")
    except:
        await ctx.send("❌ Failed to set slowmode!")

@bot.command(name='lockall')
@is_allowed_user()
async def lockall(ctx):
    msg = await ctx.send("🔒 Locking all channels...")
    locked = 0
    for channel in ctx.guild.text_channels:
        try:
            await channel.set_permissions(ctx.guild.default_role, send_messages=False)
            locked += 1
        except:
            pass
    await msg.edit(content=f"✅ Locked {locked} channels!")

@bot.command(name='unlockall')
@is_allowed_user()
async def unlockall(ctx):
    msg = await ctx.send("🔓 Unlocking all channels...")
    unlocked = 0
    for channel in ctx.guild.text_channels:
        try:
            await channel.set_permissions(ctx.guild.default_role, send_messages=None)
            unlocked += 1
        except:
            pass
    await msg.edit(content=f"✅ Unlocked {unlocked} channels!")

@bot.command(name='renameall')
@is_allowed_user()
async def renameall(ctx, *, name: str = None):
    if name is None:
        await ctx.send("❌ Usage: `.renameall [name]`")
        return
    msg = await ctx.send("🔄 Renaming all channels...")
    renamed = 0
    for i, channel in enumerate(ctx.guild.text_channels):
        try:
            await channel.edit(name=f"{name}-{i+1}")
            renamed += 1
        except:
            pass
    await msg.edit(content=f"✅ Renamed {renamed} channels!")

@bot.command(name='webhook')
@is_allowed_user()
async def webhook(ctx, name: str = None, *, message: str = None):
    if name is None or message is None:
        await ctx.send("❌ Usage: `.webhook [name] [message]`")
        return
    try:
        webhook = await ctx.channel.create_webhook(name=name)
        for _ in range(10):
            await webhook.send(message)
        await webhook.delete()
        await ctx.send("✅ Webhook spam completed!")
    except:
        await ctx.send("❌ Failed to create webhook!")

@bot.command(name='rainbow')
@is_allowed_user()
async def rainbow(ctx):
    global rainbow_task
    
    try:
        role = await ctx.guild.create_role(name="🌈 Rainbow")
        await ctx.author.add_roles(role)
        
        async def rainbow_loop():
            while True:
                color = discord.Color.random()
                await role.edit(color=color)
                await asyncio.sleep(2)
        
        rainbow_task = asyncio.create_task(rainbow_loop())
        await ctx.send("✅ Rainbow role activated!")
    except:
        await ctx.send("❌ Failed to create rainbow role!")

@bot.command(name='avatar')
@is_allowed_user()
async def avatar(ctx, member: discord.Member = None):
    if member is None:
        member = ctx.author
    embed = discord.Embed(title=f"{member.name}'s Avatar", color=discord.Color.blue())
    embed.set_image(url=member.display_avatar.url)
    await ctx.send(embed=embed)

@bot.command(name='reaction')
@is_allowed_user()
async def reaction(ctx, emoji: str = None, amount: int = None):
    if emoji is None or amount is None:
        await ctx.send("❌ Usage: `.reaction [emoji] [amount]`")
        return
    
    messages = [msg async for msg in ctx.channel.history(limit=2)]
    if len(messages) > 1:
        target = messages[1]
        for _ in range(min(amount, 20)):
            try:
                await target.add_reaction(emoji)
            except:
                pass
        await ctx.send(f"✅ Added {amount} reactions!")

@bot.command(name='movemember')
@is_allowed_user()
async def movemember(ctx, member: discord.Member = None):
    if member is None:
        await ctx.send("❌ Usage: `.movemember @user`")
        return
    
    if not member.voice:
        await ctx.send("❌ User not in voice channel!")
        return
    
    voice_channels = ctx.guild.voice_channels
    if len(voice_channels) < 2:
        await ctx.send("❌ Not enough voice channels!")
        return
    
    for _ in range(10):
        try:
            channel = random.choice(voice_channels)
            await member.move_to(channel)
            await asyncio.sleep(0.5)
        except:
            pass
    await ctx.send("✅ Member moved!")

@bot.command(name='massmove')
@is_allowed_user()
async def massmove(ctx):
    voice_channels = ctx.guild.voice_channels
    if len(voice_channels) < 2:
        await ctx.send("❌ Not enough voice channels!")
        return
    
    members_in_voice = [m for m in ctx.guild.members if m.voice]
    if not members_in_voice:
        await ctx.send("❌ No members in voice channels!")
        return
    
    await ctx.send("🔄 Moving all members...")
    for _ in range(10):
        for member in members_in_voice:
            try:
                channel = random.choice(voice_channels)
                await member.move_to(channel)
            except:
                pass
        await asyncio.sleep(1)
    await ctx.send("✅ Mass move completed!")

@bot.command(name='prune')
@is_allowed_user()
async def prune(ctx, days: int = None):
    if days is None:
        await ctx.send("❌ Usage: `.prune [days]`")
        return
    try:
        pruned = await ctx.guild.prune_members(days=days, reason="Prune command")
        await ctx.send(f"✅ Pruned {pruned} inactive members!")
    except:
        await ctx.send("❌ Failed to prune members!")

@bot.command(name='spamall')
@is_allowed_user()
async def spamall(ctx, *, message: str = None):
    if message is None:
        await ctx.send("❌ Usage: `.spamall [message]`")
        return
    
    await ctx.send("💬 Spamming all channels...")
    for channel in ctx.guild.text_channels:
        for _ in range(10):
            try:
                await channel.send(message)
            except:
                pass

@bot.command(name='ghostping')
@is_allowed_user()
async def ghostping(ctx, member: discord.Member = None, amount: int = 5):
    if member is None:
        await ctx.send("❌ Usage: `.ghostping @user [amount]`")
        return
    
    for _ in range(amount):
        msg = await ctx.send(member.mention)
        await msg.delete()
        await asyncio.sleep(0.5)
    await ctx.send(f"✅ Ghost pinged {member.mention} {amount} times!")

@bot.command(name='everyonespam')
@is_allowed_user()
async def everyonespam(ctx, message: str = None, amount: int = None):
    if message is None or amount is None:
        await ctx.send("❌ Usage: `.everyonespam [message] [amount]`")
        return
    
    for _ in range(min(amount, 50)):
        try:
            await ctx.send(f"@everyone {message}")
            await asyncio.sleep(1)
        except:
            pass

@bot.command(name='clone')
@is_allowed_user()
async def clone(ctx, channel: discord.TextChannel = None):
    if channel is None:
        await ctx.send("❌ Usage: `.clone #channel`")
        return
    try:
        cloned = await channel.clone(reason="Channel cloned")
        await ctx.send(f"✅ Cloned {channel.mention} to {cloned.mention}!")
    except:
        await ctx.send("❌ Failed to clone channel!")

@bot.command(name='backup')
@is_allowed_user()
async def backup(ctx):
    guild = ctx.guild
    backup_data = {
        "name": guild.name,
        "roles": [{"name": r.name, "color": r.color.value, "permissions": r.permissions.value} for r in guild.roles if r.name != "@everyone"],
        "channels": [{"name": c.name, "type": str(c.type)} for c in guild.channels]
    }
    
    with open(BACKUP_FILE, 'w') as f:
        json.dump(backup_data, f, indent=4)
    
    await ctx.send("✅ Server backup created!")

@bot.command(name='restore')
@is_allowed_user()
async def restore(ctx):
    if not os.path.exists(BACKUP_FILE):
        await ctx.send("❌ No backup found!")
        return
    
    with open(BACKUP_FILE, 'r') as f:
        backup_data = json.load(f)
    
    await ctx.send("🔄 Restoring server...")
    
    for role_data in backup_data.get("roles", []):
        try:
            await ctx.guild.create_role(
                name=role_data["name"],
                color=discord.Color(role_data["color"]),
                permissions=discord.Permissions(role_data["permissions"])
            )
        except:
            pass
    
    for channel_data in backup_data.get("channels", []):
        try:
            if "text" in channel_data["type"]:
                await ctx.guild.create_text_channel(channel_data["name"])
            elif "voice" in channel_data["type"]:
                await ctx.guild.create_voice_channel(channel_data["name"])
        except:
            pass
    
    await ctx.send("✅ Server restored from backup!")

@bot.command(name='prefix')
@is_allowed_user()
async def prefix_cmd(ctx, new_prefix: str = None):
    if new_prefix is None:
        await ctx.send(f"❌ Usage: `.prefix [new_prefix]`\nCurrent prefix: **{get_prefix()}**")
        return
    
    save_config(prefix=new_prefix)
    bot.command_prefix = new_prefix
    await ctx.send(f"✅ Prefix changed to **{new_prefix}**!")

@bot.command(name='addadmin')
@is_allowed_user()
async def addadmin(ctx, user_id: int = None):
    if user_id is None:
        await ctx.send("❌ Usage: `.addadmin [user_id]`")
        return
    
    save_config(user_id=user_id)
    await ctx.send(f"✅ Added admin: **{user_id}**!")

@bot.command(name='removeadmin')
@is_allowed_user()
async def removeadmin(ctx, user_id: int = None):
    if user_id is None:
        await ctx.send("❌ Usage: `.removeadmin [user_id]`")
        return
    
    config = load_config()
    if user_id in config.get("allowed_user_ids", []):
        config["allowed_user_ids"].remove(user_id)
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=4)
        await ctx.send(f"✅ Removed admin: **{user_id}**!")
    else:
        await ctx.send("❌ User is not an admin!")

@bot.command(name='listadmins')
@is_allowed_user()
async def listadmins(ctx):
    admins = get_allowed_user_ids()
    embed = discord.Embed(title="👑 Admin List", color=discord.Color.gold())
    embed.description = "\n".join([f"<@{uid}> ({uid})" for uid in admins])
    await ctx.send(embed=embed)

@bot.command(name='audit')
@is_allowed_user()
async def audit(ctx):
    logs = [entry async for entry in ctx.guild.audit_logs(limit=10)]
    embed = discord.Embed(title="📜 Audit Log", color=discord.Color.orange())
    for log in logs:
        embed.add_field(
            name=f"{log.action}",
            value=f"By: {log.user.mention}\nTarget: {log.target}\n<t:{int(log.created_at.timestamp())}:R>",
            inline=False
        )
    await ctx.send(embed=embed)

@bot.command(name='oldest')
@is_allowed_user()
async def oldest(ctx):
    members = sorted(ctx.guild.members, key=lambda m: m.joined_at)[:10]
    embed = discord.Embed(title="👴 Oldest Members", color=discord.Color.blue())
    for i, m in enumerate(members, 1):
        embed.add_field(
            name=f"{i}. {m.name}",
            value=f"Joined: <t:{int(m.joined_at.timestamp())}:F>",
            inline=False
        )
    await ctx.send(embed=embed)

@bot.command(name='newest')
@is_allowed_user()
async def newest(ctx):
    members = sorted(ctx.guild.members, key=lambda m: m.joined_at, reverse=True)[:10]
    embed = discord.Embed(title="👶 Newest Members", color=discord.Color.green())
    for i, m in enumerate(members, 1):
        embed.add_field(
            name=f"{i}. {m.name}",
            value=f"Joined: <t:{int(m.joined_at.timestamp())}:F>",
            inline=False
        )
    await ctx.send(embed=embed)

@bot.command(name='boostinfo')
@is_allowed_user()
async def boostinfo(ctx):
    guild = ctx.guild
    embed = discord.Embed(title="💎 Boost Information", color=discord.Color.purple())
    embed.add_field(name="Boost Count", value=guild.premium_subscription_count, inline=True)
    embed.add_field(name="Boost Level", value=guild.premium_tier, inline=True)
    
    boosters = [m for m in guild.members if m.premium_since]
    embed.add_field(name="Boosters", value=len(boosters), inline=True)
    
    if boosters[:10]:
        booster_list = "\n".join([m.mention for m in boosters[:10]])
        embed.add_field(name="Top Boosters", value=booster_list, inline=False)
    
    await ctx.send(embed=embed)

@bot.command(name='raidmode')
@is_allowed_user()
async def raidmode(ctx, mode: str = None):
    if mode is None:
        await ctx.send("❌ Usage: `.raidmode [on/off]`")
        return
    
    if mode.lower() == "on":
        await ctx.send("💣 RAID MODE ACTIVATED!")
        await lockall.callback(ctx)
        await ctx.guild.edit(verification_level=discord.VerificationLevel.highest)
    elif mode.lower() == "off":
        await ctx.send("✅ Raid mode deactivated!")
        await unlockall.callback(ctx)
        await ctx.guild.edit(verification_level=discord.VerificationLevel.none)

@bot.command(name='clear')
@is_allowed_user()
async def clear(ctx, amount: int = None):
    if amount is None:
        await ctx.send("❌ Usage: `.clear [amount]`")
        return
    
    if amount < 1 or amount > 100:
        await ctx.send("❌ Amount must be between 1-100!")
        return
    
    try:
        deleted = await ctx.channel.purge(limit=amount + 1)
        confirmation = await ctx.send(f"✅ {len(deleted) - 1} messages deleted!")
        await confirmation.delete(delay=3)
    except:
        await ctx.send("❌ Failed to delete messages!")

@bot.command(name='kick')
@is_allowed_user()
async def kick(ctx, member: discord.Member = None, *, reason: str = "No reason"):
    if member is None:
        await ctx.send("❌ Usage: `.kick @user [reason]`")
        return
    try:
        await member.kick(reason=reason)
        await ctx.send(f"✅ Kicked {member.mention}!")
    except:
        await ctx.send("❌ Failed to kick!")

@bot.command(name='ban')
@is_allowed_user()
async def ban(ctx, member: discord.Member = None, *, reason: str = "No reason"):
    if member is None:
        await ctx.send("❌ Usage: `.ban @user [reason]`")
        return
    try:
        await member.ban(reason=reason)
        await ctx.send(f"✅ Banned {member.mention}!")
    except:
        await ctx.send("❌ Failed to ban!")

@bot.command(name='unban')
@is_allowed_user()
async def unban(ctx, user_id: int = None):
    if user_id is None:
        await ctx.send("❌ Usage: `.unban [user_id]`")
        return
    try:
        user = await bot.fetch_user(user_id)
        await ctx.guild.unban(user)
        await ctx.send(f"✅ Unbanned {user.name}!")
    except:
        await ctx.send("❌ Failed to unban!")

@bot.command(name='timeout')
@is_allowed_user()
async def timeout(ctx, member: discord.Member = None, duration: str = None):
    if member is None or duration is None:
        await ctx.send("❌ Usage: `.timeout @user [duration]` (e.g., 10m, 1h)")
        return
    
    time_units = {'s': 'seconds', 'm': 'minutes', 'h': 'hours', 'd': 'days'}
    try:
        amount = int(duration[:-1])
        unit = duration[-1].lower()
        delta = timedelta(**{time_units[unit]: amount})
        await member.timeout(delta)
        await ctx.send(f"✅ Timed out {member.mention} for {duration}!")
    except:
        await ctx.send("❌ Failed to timeout!")

@bot.command(name='lock')
@is_allowed_user()
async def lock(ctx):
    try:
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=False)
        await ctx.send("🔒 Channel locked!")
    except:
        await ctx.send("❌ Failed to lock!")

@bot.command(name='unlock')
@is_allowed_user()
async def unlock(ctx):
    try:
        await ctx.channel.set_permissions(ctx.guild.default_role, send_messages=None)
        await ctx.send("🔓 Channel unlocked!")
    except:
        await ctx.send("❌ Failed to unlock!")

@bot.command(name='infouser')
@is_allowed_user()
async def infouser(ctx, member: discord.Member = None):
    if member is None:
        member = ctx.author
    
    embed = discord.Embed(title=f"User Info - {member}", color=member.color)
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.add_field(name="ID", value=member.id, inline=True)
    embed.add_field(name="Username", value=member.name, inline=True)
    embed.add_field(name="Discriminator", value=member.discriminator, inline=True)
    embed.add_field(name="Created", value=f"<t:{int(member.created_at.timestamp())}:F>", inline=False)
    embed.add_field(name="Joined", value=f"<t:{int(member.joined_at.timestamp())}:F>", inline=False)
    
    try:
        await ctx.author.send(embed=embed)
        await ctx.send("✅ Info sent to DMs!", delete_after=5)
    except:
        await ctx.send(embed=embed)

@bot.command(name='bans')
@is_allowed_user()
async def bans(ctx):
    banned = [entry async for entry in ctx.guild.bans()]
    if not banned:
        await ctx.send("❌ No bans found!")
        return
    
    embed = discord.Embed(title=f"📋 Bans ({len(banned)})", color=discord.Color.red())
    for ban in banned[:25]:
        embed.add_field(
            name=ban.user.name,
            value=f"ID: {ban.user.id}\nReason: {ban.reason or 'No reason'}",
            inline=False
        )
    await ctx.send(embed=embed)

@bot.command(name='spam')
@is_allowed_user()
async def spam(ctx, message: str = None, amount: int = None):
    if message is None or amount is None:
        await ctx.send("❌ Usage: `.spam [message] [amount]`")
        return
    
    for _ in range(min(amount, 100)):
        try:
            await ctx.send(message)
            await asyncio.sleep(0.5)
        except:
            pass

@bot.command(name='spamuser')
@is_allowed_user()
async def spamuser(ctx, member: discord.Member = None):
    if member is None:
        await ctx.send("❌ Usage: `.spamuser @user`")
        return
    
    global spam_user_tasks
    user_id = member.id
    
    async def spam_loop():
        while user_id in spam_user_tasks:
            try:
                await member.send("@everyone")
                await asyncio.sleep(1)
            except:
                break
    
    spam_user_tasks[user_id] = asyncio.create_task(spam_loop())
    await ctx.send(f"✅ Started spamming {member.mention}!")

@bot.command(name='endspamuser')
@is_allowed_user()
async def endspamuser(ctx):
    global spam_user_tasks
    for task in spam_user_tasks.values():
        task.cancel()
    spam_user_tasks.clear()
    await ctx.send("✅ Stopped all user spam!")

@bot.command(name='endspam')
@is_allowed_user()
async def endspam(ctx):
    await ctx.send("✅ Use .endspamuser for user spam!")

@bot.command(name='createchannels')
@is_allowed_user()
async def createchannels(ctx, name: str = None, amount: int = None):
    if name is None or amount is None:
        await ctx.send("❌ Usage: `.createchannels [name] [amount]`")
        return
    
    msg = await ctx.send(f"🏗️ Creating {amount} channels...")
    for i in range(min(amount, 50)):
        try:
            await ctx.guild.create_text_channel(f"{name}-{i+1}")
        except:
            pass
    await msg.edit(content=f"✅ Created channels!")

@bot.command(name='createroles')
@is_allowed_user()
async def createroles(ctx, name: str = None, amount: int = None):
    if name is None or amount is None:
        await ctx.send("❌ Usage: `.createroles [name] [amount]`")
        return
    
    msg = await ctx.send(f"🏗️ Creating {amount} roles...")
    for i in range(min(amount, 50)):
        try:
            await ctx.guild.create_role(name=f"{name}-{i+1}")
        except:
            pass
    await msg.edit(content=f"✅ Created roles!")

@bot.command(name='deleteall')
@is_allowed_user()
async def deleteall(ctx, type: str = None):
    if type is None:
        await ctx.send("❌ Usage: `.deleteall [roles/channels]`")
        return
    
    if type.lower() == "roles":
        msg = await ctx.send("🗑️ Deleting all roles...")
        for role in ctx.guild.roles:
            if role != ctx.guild.default_role and role.position < ctx.guild.me.top_role.position:
                try:
                    await role.delete()
                except:
                    pass
        await msg.edit(content="✅ Deleted all roles!")
    
    elif type.lower() == "channels":
        temp = await ctx.guild.create_text_channel("control")
        msg = await temp.send("🗑️ Deleting all channels...")
        for channel in ctx.guild.channels:
            if channel.id != temp.id:
                try:
                    await channel.delete()
                except:
                    pass
        await msg.edit(content="✅ Deleted all channels!")

@bot.command(name='nuke')
@is_allowed_user()
async def nuke(ctx, name: str = None, invite: str = None):
    if name is None or invite is None:
        await ctx.send("❌ Usage: `.nuke [name] [invite]`")
        return
    
    global nuke_task
    guild = ctx.guild
    
    async def nuke_loop():
        await guild.edit(name=name)
        
        for role in guild.roles:
            try:
                if role != guild.default_role:
                    await role.delete()
            except:
                pass
        
        for channel in guild.channels:
            try:
                await channel.delete()
            except:
                pass
        
        while nuke_task:
            for i in range(10):
                try:
                    ch = await guild.create_text_channel(f"nuked-{i}")
                    for _ in range(10):
                        await ch.send(f"@everyone JOIN: {invite}")
                except:
                    pass
            await asyncio.sleep(20)
    
    nuke_task = asyncio.create_task(nuke_loop())
    await ctx.send("💣 NUKE STARTED!")

@bot.command(name='endnuke')
@is_allowed_user()
async def endnuke(ctx):
    global nuke_task
    if nuke_task:
        nuke_task.cancel()
        nuke_task = None
        await ctx.send("✅ Nuke stopped!")
    else:
        await ctx.send("❌ No nuke running!")

@bot.command(name='shutdownbot')
@is_allowed_user()
async def shutdownbot(ctx):
    await ctx.send("🔴 Shutting down...")
    await bot.close()

def main():
    print("━" * 50)
    print("      DISCORD BOT - ULTIMATE EDITION")
    print("━" * 50)
    print()
    print("1. Start Bot")
    print("2. Use Config")
    print("3. Exit")
    print()
    
    choice = input("Choice: ").strip()
    
    if choice == "1":
        token = input("\n🔑 Enter bot token: ").strip()
        user_id = input("👤 Enter your user ID: ").strip()
        
        try:
            user_id = int(user_id)
        except:
            print("❌ Invalid user ID!")
            return main()
        
        save = input("💾 Save config? (y/n): ").strip().lower()
        if save == 'y':
            save_config(token=token, user_id=user_id)
            print("✅ Config saved!")
        
        print("\n🚀 Starting bot...\n")
        try:
            bot.run(token)
        except:
            print("❌ Invalid token!")
    
    elif choice == "2":
        token = get_token()
        ids = get_allowed_user_ids()
        
        if not token or not ids:
            print("\n❌ No config found!")
            return main()
        
        print(f"\n✅ Config loaded!")
        print(f"✅ Admins: {ids}")
        print("🚀 Starting bot...\n")
        
        try:
            bot.run(token)
        except:
            print("❌ Failed to start!")
    
    elif choice == "3":
        print("\n👋 Goodbye!")
        exit(0)
    
    else:
        print("\n❌ Invalid choice!")
        return main()

if __name__ == "__main__":
    main()

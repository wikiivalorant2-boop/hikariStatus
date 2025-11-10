import discord
from discord.ext import commands, tasks
from discord import app_commands
import json
import os

# --- CONFIGURATION DU BOT ---
intents = discord.Intents.default()
intents.members = True
intents.presences = True
intents.voice_states = True

bot = commands.Bot(command_prefix="!", intents=intents)
DATA_FILE = "channels.json"


# --- FONCTIONS UTILITAIRES ---

def load_data():
    """Charge les données du fichier JSON"""
    if not os.path.exists(DATA_FILE):
        return {}
    with open(DATA_FILE, "r") as f:
        return json.load(f)

def save_data(data):
    """Sauvegarde les données dans le fichier JSON"""
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=4)

# Charger les canaux connus
channels = load_data()


# --- ÉVÉNEMENTS DU BOT ---

@bot.event
async def on_ready():
    print(f"✅ Connecté en tant que {bot.user}")
    try:
        synced = await bot.tree.sync()
        print(f"🔁 {len(synced)} commandes slash synchronisées.")
    except Exception as e:
        print("Erreur sync :", e)

    update_channels.start()  # Lancer la tâche d’update automatique


# --- COMMANDE /startup ---

@bot.tree.command(name="startup", description="Crée les canaux de statistiques du serveur")
async def startup(interaction: discord.Interaction):
    guild = interaction.guild

    if str(guild.id) in channels:
        await interaction.response.send_message("⚠️ Les canaux existent déjà pour ce serveur.", ephemeral=True)
        return

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(connect=False, speak=False)
    }

    # Créer la catégorie et les canaux
    category = await guild.create_category("📊ㆍStatistiques")
    members_channel = await guild.create_voice_channel("👤ㆍMembres : 0", category=category, overwrites=overwrites)
    online_channel = await guild.create_voice_channel("🌐ㆍEn ligne : 0", category=category, overwrites=overwrites)
    voice_channel = await guild.create_voice_channel("🔉ㆍEn vocal : 0", category=category, overwrites=overwrites)

    # Sauvegarder les IDs
    channels[str(guild.id)] = {
        "members": members_channel.id,
        "online": online_channel.id,
        "voice": voice_channel.id
    }
    save_data(channels)

    await interaction.response.send_message("✅ Canaux de statistiques créés avec succès !", ephemeral=True)


# --- COMMANDE /stop ---

@bot.tree.command(name="stop", description="Supprime les canaux de statistiques du serveur")
async def stop(interaction: discord.Interaction):
    guild = interaction.guild
    data = channels.get(str(guild.id))

    if not data:
        await interaction.response.send_message("❌ Aucun canal de statistiques trouvé.", ephemeral=True)
        return

    for cid in data.values():
        channel = guild.get_channel(cid)
        if channel:
            await channel.delete()

    del channels[str(guild.id)]
    save_data(channels)
    await interaction.response.send_message("🗑️ Canaux de statistiques supprimés.", ephemeral=True)


# --- TÂCHE AUTOMATIQUE ---

@tasks.loop(minutes=1)
async def update_channels():
    for guild_id, data in channels.items():
        guild = bot.get_guild(int(guild_id))
        if not guild:
            continue

        total_members = guild.member_count
        online_members = sum(1 for m in guild.members if m.status != discord.Status.offline)
        voice_members = sum(len(v.members) for v in guild.voice_channels)

        try:
            await guild.get_channel(data["members"]).edit(name=f"Membres : {total_members}")
            await guild.get_channel(data["online"]).edit(name=f"En ligne : {online_members}")
            await guild.get_channel(data["voice"]).edit(name=f"En vocal : {voice_members}")
        except Exception as e:
            print(f"Erreur mise à jour canaux pour {guild.name}: {e}")


# --- LANCEMENT DU BOT ---
bot.run("MTQzNzUyMzc4NjgzNTU2MjY3OQ.GgiH91.bJ-_us3SgtO55SGMZQgqm6TtRDOql35ZGMC7Iw")

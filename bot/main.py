import os

import discord
from discord.ext import commands
from dotenv import load_dotenv


def create_bot() -> commands.Bot:
    intents = discord.Intents.default()
    intents.members = True

    return commands.Bot(command_prefix="!", intents=intents)


def run() -> None:
    load_dotenv()
    token = os.getenv("DISCORD_TOKEN")

    if not token or token == "replace_me":
        raise RuntimeError(
            "DISCORD_TOKEN is missing. Add your bot token to the .env file."
        )

    bot = create_bot()
    bot.run(token)


if __name__ == "__main__":
    run()

"""Event Starter : !starter propose 3 Pokémon tirés au hasard dans json/starters.json.
Le joueur en choisit un (IV aléatoires) qui rejoint son équipe. Réservé aux joueurs sans Pokémon."""
import json
import os
import random

import discord
from discord.ui import View, Button

from new_db import get_new_captures, save_new_capture
from utils import generate_ivs, apply_ivs

STARTER_CHOICES = 3
_json_path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "json", "starters.json")


def load_starters() -> list:
    with open(_json_path, "r", encoding="utf-8") as f:
        return json.load(f)


class StarterButton(Button):
    def __init__(self, poke: dict):
        super().__init__(label=poke["name"], style=discord.ButtonStyle.primary)
        self.poke = poke

    async def callback(self, interaction: discord.Interaction):
        view: StarterView = self.view
        if interaction.user.id != view.user_id:
            await interaction.response.send_message("❌ Ce choix n'est pas pour toi.", ephemeral=True)
            return
        user_id = str(interaction.user.id)
        # Re-vérifié au clic : deux !starter ouverts en parallèle ne doivent pas donner deux Pokémon
        if get_new_captures(user_id):
            await interaction.response.send_message("❌ Tu as déjà un Pokémon.", ephemeral=True)
            return
        ivs = generate_ivs()
        save_new_capture(user_id, self.poke["name"], ivs, apply_ivs(self.poke["stats"], ivs), self.poke)
        for item in view.children:
            item.disabled = True
        view.stop()
        await interaction.response.edit_message(
            content=f"🎉 Tu as choisi **{self.poke['name']}** ! Il rejoint ton équipe.", view=view
        )


class StarterView(View):
    def __init__(self, user_id: int, choices: list):
        super().__init__(timeout=120)
        self.user_id = user_id
        for poke in choices:
            self.add_item(StarterButton(poke))

    async def on_timeout(self):
        for item in self.children:
            item.disabled = True


def setup_starter(bot):
    starters = load_starters()

    @bot.command(name="starter")
    async def starter(ctx):
        """Choisis ton Pokémon de départ parmi 3 au hasard (uniquement si tu n'en as aucun)."""
        if get_new_captures(str(ctx.author.id)):
            await ctx.send(f"❌ {ctx.author.mention}, tu as déjà un Pokémon : `!starter` est réservé aux joueurs sans Pokémon.")
            return
        if not starters:
            await ctx.send("❌ Aucun Pokémon de départ n'est configuré (json/starters.json).")
            return
        choices = random.sample(starters, min(STARTER_CHOICES, len(starters)))
        names = "\n".join(f"• **{p['name']}**" for p in choices)
        await ctx.send(
            f"🎁 {ctx.author.mention}, choisis ton Pokémon de départ :\n{names}",
            view=StarterView(ctx.author.id, choices),
        )

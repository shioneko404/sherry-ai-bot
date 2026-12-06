"""Admin-related Discord Cog"""

# Sherry local patch: slash command names, options and replies are translated to Traditional Chinese

from zoneinfo import available_timezones

import discord
from discord import app_commands
from discord.ext import commands

# Cache timezones at module load for better performance
TIMEZONES = sorted(available_timezones())
TIMEZONES_LOWER = [(tz.lower(), tz) for tz in TIMEZONES]


class AdminCog(commands.Cog):
    def __init__(self, bot: commands.Bot, runtime_config):
        self.bot = bot
        self.runtime_config = runtime_config

    async def _owner_only(self, interaction: discord.Interaction) -> bool:
        # Sherry local patch: these settings are shared by every server, so only the bot owner may change them
        if await self.bot.is_owner(interaction.user):
            return True
        await interaction.response.send_message(
            "\U0001F575\ufe0f 這個設定會影響所有伺服器，只有雪莉的主人能改哦。", ephemeral=True
        )
        return False

    @app_commands.command(
        name="新增頻道", description="讓雪莉在這個頻道不用 @ 也會回話"
    )
    @app_commands.default_permissions(administrator=True)
    async def addchannel(self, interaction: discord.Interaction):
        try:
            if not interaction.guild:
                await interaction.response.send_message(
                    "❌ 這個指令只能在伺服器裡用，不能在私訊用哦。",
                    ephemeral=True,
                )
                return

            channel_id = interaction.channel.id
            server_name = interaction.guild.name if interaction.guild else "DM"
            channel_name = (
                interaction.channel.name
                if hasattr(interaction.channel, "name")
                else "Unknown"
            )
            was_added = self.runtime_config.add_channel(
                channel_id, server_name, channel_name
            )

            if was_added:
                await interaction.response.send_message(
                    f"✅ 收到！之後在 {interaction.channel.mention} 不用 @ 我也會回話～",
                    ephemeral=True,
                )
                print(f"✅ [addchannel] Added channel {channel_id} to allowed list")
            else:
                await interaction.response.send_message(
                    f"ℹ️ {interaction.channel.mention} 本來就是我會回話的頻道了。",
                    ephemeral=True,
                )
                print(f"ℹ️ [addchannel] Channel {channel_id} already in allowed list")
        except Exception as e:
            print(f"❌ [addchannel] Error adding channel: {e}")
            await interaction.response.send_message(
                "❌ 新增頻道失敗了，請稍後再試。", ephemeral=True
            )

    @app_commands.command(
        name="移除頻道",
        description="取消這個頻道的「不用 @ 也會回話」",
    )
    @app_commands.default_permissions(administrator=True)
    async def removechannel(self, interaction: discord.Interaction):
        try:
            if not interaction.guild:
                await interaction.response.send_message(
                    "❌ 這個指令只能在伺服器裡用，不能在私訊用哦。",
                    ephemeral=True,
                )
                return

            channel_id = interaction.channel.id
            was_removed = self.runtime_config.remove_channel(channel_id)

            if was_removed:
                await interaction.response.send_message(
                    f"✅ 好的，之後在 {interaction.channel.mention} 要 @ 我才會回話。",
                    ephemeral=True,
                )
                print(
                    f"✅ [removechannel] Removed channel {channel_id} from allowed list"
                )
            else:
                await interaction.response.send_message(
                    f"ℹ️ {interaction.channel.mention} 本來就不在清單裡。",
                    ephemeral=True,
                )
                print(
                    f"ℹ️ [removechannel] Channel {channel_id} not found in allowed list"
                )
        except Exception as e:
            print(f"❌ [removechannel] Error removing channel: {e}")
            await interaction.response.send_message(
                "❌ 移除頻道失敗了，請稍後再試。", ephemeral=True
            )

    @app_commands.command(
        name="頻道清單",
        description="列出這個伺服器裡，雪莉不用 @ 也會回話的頻道",
    )
    @app_commands.default_permissions(administrator=True)
    async def listchannels(self, interaction: discord.Interaction):
        try:
            if not interaction.guild:
                await interaction.response.send_message(
                    "❌ 這個指令只能在伺服器裡用，不能在私訊用哦。",
                    ephemeral=True,
                )
                return

            allowed = self.runtime_config.allowed_channels
            if not allowed:
                await interaction.response.send_message(
                    "ℹ️ 目前沒有設定任何頻道，雪莉只會在被 @ 時回話。",
                    ephemeral=True,
                )
            else:
                channel_mentions = []
                for channel_id in allowed:
                    channel = self.bot.get_channel(channel_id)
                    if (
                        channel
                        and channel.guild
                        and channel.guild.id == interaction.guild.id
                    ):
                        channel_mentions.append(
                            f"• {channel.mention}（ID：{channel_id}）"
                        )

                if not channel_mentions:
                    await interaction.response.send_message(
                        f"ℹ️ **{interaction.guild.name}** 裡沒有設定任何頻道，雪莉只會在被 @ 時回話。",
                        ephemeral=True,
                    )
                else:
                    message = (
                        f"**{interaction.guild.name} 裡不用 @ 也會回話的頻道：**\n"
                        + "\n".join(channel_mentions)
                    )
                    await interaction.response.send_message(message, ephemeral=True)
                    print(
                        f"✅ [listchannels] Listed {len(channel_mentions)} allowed channels for guild {interaction.guild.id}"
                    )
        except Exception as e:
            print(f"❌ [listchannels] Error listing channels: {e}")
            await interaction.response.send_message(
                "❌ 讀取頻道清單失敗了。", ephemeral=True
            )

    @app_commands.command(name="新增私訊對象", description="允許某位使用者私訊雪莉（只有主人能用）")
    @app_commands.rename(user="使用者")
    @app_commands.describe(user="要允許私訊雪莉的人")
    @app_commands.default_permissions(administrator=True)
    async def adduser(self, interaction: discord.Interaction, user: discord.User):
        if not await self._owner_only(interaction):
            return
        try:
            if not interaction.guild:
                await interaction.response.send_message(
                    "❌ 這個指令只能在伺服器裡用，不能在私訊用哦。",
                    ephemeral=True,
                )
                return

            user_id = user.id
            username = (
                f"{user.name}#{user.discriminator}"
                if user.discriminator != "0"
                else user.name
            )
            was_added = self.runtime_config.add_user(user_id, username)

            if was_added:
                await interaction.response.send_message(
                    f"✅ {user.mention} 現在可以私訊雪莉了。",
                    ephemeral=True,
                )
                print(
                    f"✅ [adduser] Added user {user_id} ({user.name}) to allowed list"
                )
            else:
                await interaction.response.send_message(
                    f"ℹ️ {user.mention} 本來就可以私訊雪莉了。",
                    ephemeral=True,
                )
                print(
                    f"ℹ️ [adduser] User {user_id} ({user.name}) already in allowed list"
                )
        except Exception as e:
            print(f"❌ [adduser] Error adding user: {e}")
            await interaction.response.send_message(
                "❌ 新增私訊對象失敗了。", ephemeral=True
            )

    @app_commands.command(
        name="移除私訊對象", description="取消某位使用者私訊雪莉的權限（只有主人能用）"
    )
    @app_commands.rename(user="使用者")
    @app_commands.describe(user="要取消私訊權限的人")
    @app_commands.default_permissions(administrator=True)
    async def removeuser(self, interaction: discord.Interaction, user: discord.User):
        if not await self._owner_only(interaction):
            return
        try:
            if not interaction.guild:
                await interaction.response.send_message(
                    "❌ 這個指令只能在伺服器裡用，不能在私訊用哦。",
                    ephemeral=True,
                )
                return

            user_id = user.id
            was_removed = self.runtime_config.remove_user(user_id)

            if was_removed:
                await interaction.response.send_message(
                    f"✅ 已取消 {user.mention} 私訊雪莉的權限。",
                    ephemeral=True,
                )
                print(
                    f"✅ [removeuser] Removed user {user_id} ({user.name}) from allowed list"
                )
            else:
                await interaction.response.send_message(
                    f"ℹ️ {user.mention} 本來就不在私訊名單裡。",
                    ephemeral=True,
                )
                print(
                    f"ℹ️ [removeuser] User {user_id} ({user.name}) not found in allowed list"
                )
        except Exception as e:
            print(f"❌ [removeuser] Error removing user: {e}")
            await interaction.response.send_message(
                "❌ 移除私訊對象失敗了。", ephemeral=True
            )

    @app_commands.command(
        name="私訊名單", description="列出所有可以私訊雪莉的人（只有主人能用）"
    )
    @app_commands.default_permissions(administrator=True)
    async def listusers(self, interaction: discord.Interaction):
        if not await self._owner_only(interaction):
            return
        try:
            if not interaction.guild:
                await interaction.response.send_message(
                    "❌ 這個指令只能在伺服器裡用，不能在私訊用哦。",
                    ephemeral=True,
                )
                return

            allowed = self.runtime_config.allowed_users
            if not allowed:
                await interaction.response.send_message(
                    "ℹ️ 私訊名單是空的。",
                    ephemeral=True,
                )
            else:
                user_mentions = []
                for user_id in allowed:
                    user = await self.bot.fetch_user(user_id)
                    if user:
                        user_mentions.append(f"• {user.mention}（ID：{user_id}）")
                    else:
                        user_mentions.append(f"• 未知的使用者（ID：{user_id}）")

                message = "**可以私訊雪莉的人：**\n" + "\n".join(user_mentions)
                await interaction.response.send_message(message, ephemeral=True)
                print(f"✅ [listusers] Listed {len(allowed)} allowed users")
        except Exception as e:
            print(f"❌ [listusers] Error listing users: {e}")
            await interaction.response.send_message(
                "❌ 讀取私訊名單失敗了。", ephemeral=True
            )

    @app_commands.command(
        name="更新名稱紀錄",
        description="重新整理設定檔裡記錄的頻道和使用者名稱（只有主人能用）",
    )
    @app_commands.default_permissions(administrator=True)
    async def refreshmetadata(self, interaction: discord.Interaction):
        if not await self._owner_only(interaction):
            return
        try:
            if not interaction.guild:
                await interaction.response.send_message(
                    "❌ 這個指令只能在伺服器裡用，不能在私訊用哦。",
                    ephemeral=True,
                )
                return

            await interaction.response.defer(ephemeral=True)

            channel_updates = {}
            user_updates = {}

            for channel_id in self.runtime_config.allowed_channels:
                channel = self.bot.get_channel(channel_id)
                if channel and hasattr(channel, "guild"):
                    channel_updates[channel_id] = {
                        "server": channel.guild.name,
                        "channel": channel.name,
                    }

            for user_id in self.runtime_config.allowed_users:
                try:
                    user = await self.bot.fetch_user(user_id)
                    if user:
                        username = (
                            f"{user.name}#{user.discriminator}"
                            if user.discriminator != "0"
                            else user.name
                        )
                        user_updates[user_id] = {"username": username}
                except Exception as e:
                    print(f"⚠️ [refreshmetadata] Could not fetch user {user_id}: {e}")

            self.runtime_config.batch_update_metadata(
                channels=channel_updates if channel_updates else None,
                users=user_updates if user_updates else None,
            )

            await interaction.followup.send(
                f"✅ 已更新 {len(channel_updates)} 個頻道、{len(user_updates)} 位使用者的名稱紀錄。",
                ephemeral=True,
            )
            print(
                f"✅ [refreshmetadata] Updated {len(channel_updates)} channels and {len(user_updates)} users"
            )
        except Exception as e:
            print(f"❌ [refreshmetadata] Error refreshing metadata: {e}")
            try:
                await interaction.followup.send(
                    "❌ 更新名稱紀錄失敗了。", ephemeral=True
                )
            except Exception:
                await interaction.response.send_message(
                    "❌ 更新名稱紀錄失敗了。", ephemeral=True
                )

    @app_commands.command(
        name="對話記憶",
        description="設定雪莉回話時參考幾則之前的訊息（只有主人能用）",
    )
    @app_commands.rename(limit="則數")
    @app_commands.describe(limit="要參考最近幾則訊息")
    @app_commands.default_permissions(administrator=True)
    async def sethistorylimit(self, interaction: discord.Interaction, limit: int):
        if not await self._owner_only(interaction):
            return
        try:
            if not interaction.guild:
                await interaction.response.send_message(
                    "❌ 這個指令只能在伺服器裡用，不能在私訊用哦。",
                    ephemeral=True,
                )
                return

            self.runtime_config.set_history_limit(limit)
            await interaction.response.send_message(
                f"✅ 之後回話會參考最近 {limit} 則訊息。",
                ephemeral=True,
            )
            print(f"✅ [sethistorylimit] History limit updated to {limit}")
        except ValueError as e:
            await interaction.response.send_message(f"❌ {e}", ephemeral=True)
        except Exception as e:
            print(f"❌ [sethistorylimit] Error setting history limit: {e}")
            await interaction.response.send_message(
                "❌ 設定對話記憶失敗了。", ephemeral=True
            )

    @app_commands.command(
        name="狀態文字",
        description="設定雪莉在 Discord 上顯示的狀態（只有主人能用）",
    )
    @app_commands.rename(activity="文字")
    @app_commands.describe(activity="要顯示的狀態文字（最多 128 字）")
    @app_commands.default_permissions(administrator=True)
    async def setactivity(self, interaction: discord.Interaction, activity: str):
        if not await self._owner_only(interaction):
            return
        try:
            if not interaction.guild:
                await interaction.response.send_message(
                    "❌ 這個指令只能在伺服器裡用，不能在私訊用哦。",
                    ephemeral=True,
                )
                return

            if len(activity) > 128:
                await interaction.response.send_message(
                    "❌ 狀態文字太長了（最多 128 個字）。",
                    ephemeral=True,
                )
                return

            self.runtime_config.set_discord_activity(activity)

            custom_activity = discord.CustomActivity(name=activity)
            await self.bot.change_presence(
                activity=custom_activity, status=discord.Status.online
            )

            await interaction.response.send_message(
                f"✅ 狀態已改成：{activity}\n（重新啟動後也會保留）",
                ephemeral=True,
            )
            print(f"✅ [setactivity] Activity updated to: {activity}")
        except Exception as e:
            print(f"❌ [setactivity] Error setting activity: {e}")
            await interaction.response.send_message(
                "❌ 設定狀態失敗了。", ephemeral=True
            )

    @app_commands.command(
        name="時區",
        description="設定雪莉使用的時區（只有主人能用）",
    )
    @app_commands.rename(timezone="時區")
    @app_commands.describe(timezone="要設定的時區（例如 Asia/Taipei）")
    @app_commands.default_permissions(administrator=True)
    async def settimezone(self, interaction: discord.Interaction, timezone: str):
        if not await self._owner_only(interaction):
            return
        try:
            if not interaction.guild:
                await interaction.response.send_message(
                    "❌ 這個指令只能在伺服器裡用，不能在私訊用哦。",
                    ephemeral=True,
                )
                return

            if timezone not in available_timezones():
                await interaction.response.send_message(
                    f"❌ 找不到這個時區：{timezone}",
                    ephemeral=True,
                )
                return

            self.runtime_config.set_timezone(timezone)
            await interaction.response.send_message(
                f"✅ 時區已設定為：{timezone}",
                ephemeral=True,
            )
            print(f"✅ [settimezone] Timezone updated to: {timezone}")
        except Exception as e:
            print(f"❌ [settimezone] Error setting timezone: {e}")
            await interaction.response.send_message(
                "❌ 設定時區失敗了。", ephemeral=True
            )

    @settimezone.autocomplete("timezone")
    async def timezone_autocomplete(
        self, interaction: discord.Interaction, current: str
    ) -> list[app_commands.Choice[str]]:
        print(f"🔍 [timezone_autocomplete] Called with: '{current}'")
        try:
            if not current:
                results = [
                    app_commands.Choice(name=tz, value=tz)
                    for tz in TIMEZONES[:25]
                ]
                print(
                    f"🔍 [timezone_autocomplete] Returning {len(results)} default results"
                )
                return results

            query = current.lower()
            filtered = [tz for tz_lower, tz in TIMEZONES_LOWER if query in tz_lower][
                :25
            ]
            results = [
                app_commands.Choice(name=tz, value=tz) for tz in filtered
            ]
            print(
                f"🔍 [timezone_autocomplete] Query '{current}' returned {len(results)} results"
            )
            return results
        except Exception as e:
            print(f"❌ [timezone_autocomplete] Error: {e}")
            return []

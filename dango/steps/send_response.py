"""
Send the LLM response (text + table images + table files) to Discord.
"""

import os

import discord
from agno.workflow import StepInput, StepOutput

from ..utils.discord_helpers import split_message


async def send_discord_response(step_input: StepInput, _bot=None) -> StepOutput:
    """Send text and image attachments to the Discord channel."""
    data = step_input.previous_step_content
    message_data = data["message_data"]
    bot = message_data["_bot"]

    channel_id = message_data["channel_id"]
    message_id = message_data.get("message_id")

    if data.get("error"):
        # Sherry local patch: default error message in Chinese
        response_text = data.get("error_message", "嗚……調查途中出了點問題，請稍後再試一次。")
        table_images = []
        extracted_tables_files = []
    else:
        response_text = data.get("response_text") or data.get("llm_response", "No response generated")
        table_images = data.get("table_images", [])
        extracted_tables_files = data.get("extracted_tables_files", [])

    print(f"📤 [send_discord_response] Sending to channel {channel_id}, {len(table_images)} images")

    channel = bot.get_channel(channel_id)
    if not channel:
        try:
            channel = await bot.fetch_channel(channel_id)
        except (discord.NotFound, discord.Forbidden) as e:
            print(f"❌ [send_discord_response] Cannot access channel: {e}")
            return StepOutput(content="failed")

    try:
        files = []
        for img_data in table_images:
            files.append(discord.File(img_data["buffer"], filename=img_data["filename"]))
        for table_file in extracted_tables_files:
            if os.path.exists(table_file):
                files.append(discord.File(table_file, filename=os.path.basename(table_file)))

        message_chunks = split_message(response_text)

        original_message = None
        if message_id:
            try:
                original_message = await channel.fetch_message(message_id)
            except (discord.NotFound, discord.Forbidden):
                pass

        send = original_message.reply if original_message else channel.send

        if message_chunks:
            for chunk in message_chunks[:-1]:
                await send(content=chunk)
            await send(content=message_chunks[-1], files=files)
        elif files:
            await send(files=files)

        fallback_sysinfo = data.get("fallback_sysinfo")
        if fallback_sysinfo:
            await channel.send(fallback_sysinfo)

        # Clean up temp table files
        for table_file in extracted_tables_files:
            try:
                if os.path.exists(table_file):
                    os.remove(table_file)
            except Exception:
                pass

        print("✅ [send_discord_response] Message sent successfully")
        return StepOutput(content="sent")

    except (discord.Forbidden, discord.HTTPException) as e:
        print(f"❌ [send_discord_response] Failed to send message: {e}")
        return StepOutput(content="failed")

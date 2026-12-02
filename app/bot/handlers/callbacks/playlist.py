"""Playlist-related callback handlers."""

import os

from telethon import events
from telethon.tl import types

from app.bot.decorators import setup_handler
from app.bot.views.playlist_view import render_playlist_message
from app.database import get_session
from app.database.models import Account, Setting
from app.database.repository import SettingRepository
from app.services.file_index import file_index
from app.services.sonicbit import AsyncSonicBit
from app.utils.language import Translator
from app.utils.playlist import generate_file_playlist, generate_folder_playlist


@setup_handler(require_auth=True)
async def playlist_callback(
    event: events.CallbackQuery.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
    account: Account,
):
    """Handle playlist generation callback, e.g. "playlist_m3u_file_3f2a9c1d0b7e4a56"."""
    parts = event.data.decode().split("_")
    playlist_type = parts[1]
    media_type = parts[2]
    media_id_str = "_".join(parts[3:])

    entry = file_index.get(account.id, media_id_str)
    if entry is None:
        await event.answer(translator.get("listExpired"), alert=True)
        return

    async with get_session() as session:
        await SettingRepository(session).update(event, user_settings.chat_id, playlist_format=playlist_type)

    if media_type == "file":
        playlist_result = generate_file_playlist(entry, playlist_type)
    else:
        playlist_result = await generate_folder_playlist(
            sonicbit_client, account.id, media_id_str, entry, playlist_type
        )

    if playlist_result and os.path.exists(playlist_result.file_path):
        playlist_file, desired_filename = playlist_result
        thumbnail_file_path = f"images/{playlist_type}.jpg"

        try:
            view = render_playlist_message(playlist_type, media_type, media_id_str, translator)
            with open(playlist_file, "rb") as f, open(thumbnail_file_path, "rb") as thumbnail_f:
                await event.edit(
                    view.message,
                    file=f,
                    attributes=[types.DocumentAttributeFilename(file_name=desired_filename)],
                    thumb=thumbnail_f,
                    buttons=view.buttons,
                )
        finally:
            os.remove(playlist_file)
    else:
        await event.answer(translator.get("noPlayableMedia"), alert=True)

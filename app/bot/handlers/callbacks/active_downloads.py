"""Callback handlers for active downloads."""

from telethon import events

from app.bot.decorators import setup_handler
from app.bot.views.active_downloads_view import render_download_status
from app.database.models import Setting
from app.services.sonicbit import AsyncSonicBit
from app.utils.language import Translator


@setup_handler(require_auth=True)
async def active_download_callback(
    event: events.CallbackQuery.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
):
    """Show the progress of one download."""
    torrent_hash = event.data.decode().removeprefix("active_")

    torrents = await sonicbit_client.list_torrents()
    active_download = next((t for t in torrents if t.hash == torrent_hash and not t.deleted), None)

    if active_download:
        view = render_download_status(active_download, translator)
        await event.edit(view.message, buttons=view.buttons)
        return

    await event.answer(translator.get("downloadNotFound"), alert=True)


@setup_handler(require_auth=True)
async def cancel_download_callback(
    event: events.CallbackQuery.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
):
    """Cancel a download and remove its partial data."""
    torrent_hash = event.data.decode().removeprefix("cancel_download_")

    if await sonicbit_client.delete_torrent(torrent_hash, with_file=True):
        await event.edit(translator.get("downloadCancelled"))
    else:
        await event.answer(translator.get("somethingWrong"), alert=True)

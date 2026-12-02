"""Callback handlers for active downloads."""

from telethon import events

from app.bot.decorators import setup_handler
from app.bot.views.active_downloads_view import is_active, render_download_status
from app.database.models import Account, Setting
from app.services.sonicbit import AsyncSonicBit
from app.utils.language import Translator


def _parse(data: bytes, prefix: str) -> tuple[int | None, str]:
    """Split "<prefix><account_id>_<hash>" callback data."""
    account_id, _, torrent_hash = data.decode().removeprefix(prefix).partition("_")
    return (int(account_id) if account_id.isdigit() else None), torrent_hash


async def _find_active(sonicbit_client: AsyncSonicBit, torrent_hash: str):
    torrents = await sonicbit_client.list_torrents()
    return next((t for t in torrents if t.hash == torrent_hash and is_active(t)), None)


@setup_handler(require_auth=True)
async def active_download_callback(
    event: events.CallbackQuery.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
    account: Account,
):
    """Show the progress of one download, e.g. "active_12_<hash>"."""
    account_id, torrent_hash = _parse(event.data, "active_")
    if account_id != account.id:
        await event.answer(translator.get("downloadNotFound"), alert=True)
        return

    active_download = await _find_active(sonicbit_client, torrent_hash)
    if active_download:
        view = render_download_status(active_download, account.id, translator)
        await event.edit(view.message, buttons=view.buttons)
        return

    await event.answer(translator.get("downloadNotFound"), alert=True)


@setup_handler(require_auth=True)
async def cancel_download_callback(
    event: events.CallbackQuery.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
    account: Account,
):
    """Cancel an unfinished download and remove its partial data, e.g. "cancel_dl_12_<hash>"."""
    account_id, torrent_hash = _parse(event.data, "cancel_dl_")
    # Buttons from another account, or for a download that has finished since, must not delete anything.
    if account_id != account.id or not await _find_active(sonicbit_client, torrent_hash):
        await event.answer(translator.get("downloadNotFound"), alert=True)
        return

    if await sonicbit_client.delete_torrent(torrent_hash, with_file=True):
        await event.edit(translator.get("downloadCancelled"))
    else:
        await event.answer(translator.get("somethingWrong"), alert=True)

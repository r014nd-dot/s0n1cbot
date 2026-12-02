"""Handler for adding torrents via magnet links or torrent files."""

from urllib.parse import parse_qs, urlparse

from sonicbit.errors import SonicBitError
from structlog import get_logger
from telethon import events

from app.bot.decorators import setup_handler
from app.bot.views.add_torrent_view import (
    render_add_torrent_failed,
    render_add_torrent_success,
    render_file_too_large_message,
    render_invalid_magnet_message,
    render_item_already_in_queue,
)
from app.bot.views.shared_view import render_processing_message
from app.config import settings
from app.database.models import Setting
from app.services.sonicbit import AsyncSonicBit
from app.utils import extract_magnet_from_text, format_size
from app.utils.language import Translator

logger = get_logger(__name__)


def _magnet_title(magnet_link: str) -> str:
    names = parse_qs(urlparse(magnet_link).query).get("dn")
    return names[0] if names else ""


@setup_handler(require_auth=True)
async def add_torrent_handler(
    event: events.NewMessage.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
    magnet_link: str | None = None,
    **kwargs,
):
    """Handle adding torrent from magnet link."""
    if not magnet_link:
        magnet_link = extract_magnet_from_text(event.message.raw_text or "")
    if not magnet_link:
        view = render_invalid_magnet_message(translator)
        await event.respond(view.message, buttons=view.buttons)
        return

    view = render_processing_message(translator)
    status_message = await event.respond(view.message, buttons=view.buttons)

    try:
        added = await sonicbit_client.add_torrent(magnet_link)
    except SonicBitError as err:
        logger.warning(f"Failed to add torrent: {err}")
        view = render_add_torrent_failed(translator)
    else:
        if added:
            view = render_add_torrent_success(translator, _magnet_title(magnet_link))
        else:
            view = render_item_already_in_queue(translator)
    await status_message.edit(view.message, buttons=view.buttons)


@setup_handler(require_auth=True)
async def handle_torrent_file(
    event: events.NewMessage.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
):
    """Handle torrent file upload."""
    if event.message.file.size > settings.max_torrent_file_size:
        view = render_file_too_large_message(format_size(settings.max_torrent_file_size), translator)
        await event.respond(view.message, buttons=view.buttons)
        return

    view = render_processing_message(translator)
    status_message = await event.respond(view.message, buttons=view.buttons)

    file_name = event.message.file.name or "upload.torrent"
    file_bytes = await event.message.download_media(bytes)

    try:
        await sonicbit_client.add_torrent_file(file_bytes, file_name)
    except SonicBitError as err:
        logger.warning(f"Failed to add torrent file: {err}")
        view = render_add_torrent_failed(translator)
    else:
        view = render_add_torrent_success(translator, file_name.removesuffix(".torrent"))
    await status_message.edit(view.message, buttons=view.buttons)

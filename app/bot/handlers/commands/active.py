"""Active downloads command handler."""

from telethon import events

from app.bot.decorators import setup_handler
from app.bot.views.active_downloads_view import (
    render_download_menu,
    render_download_status,
    render_no_downloads_message,
)
from app.bot.views.shared_view import render_processing_message
from app.database.models import Setting
from app.services.sonicbit import AsyncSonicBit
from app.utils.language import Translator


@setup_handler(require_auth=True)
async def active_handler(
    event: events.NewMessage.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
):
    processing_view = render_processing_message(translator)
    status_message = await event.respond(processing_view.message)

    torrents = await sonicbit_client.list_torrents()
    active_downloads = [t for t in torrents if t.progress < 100 and not t.deleted]

    if not active_downloads:
        view = render_no_downloads_message(translator)
    elif len(active_downloads) > 1:
        view = render_download_menu(active_downloads, translator)
    else:
        view = render_download_status(active_downloads[0], translator)

    await status_message.edit(view.message, buttons=view.buttons)

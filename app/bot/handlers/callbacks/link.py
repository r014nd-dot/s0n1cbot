"""Download link callback handlers."""

from telethon import events

from app.bot.decorators import setup_handler
from app.bot.views.link_view import render_file_link_message
from app.bot.views.status_view import render_error_fetching_link_message
from app.database.models import Account, Setting
from app.services.file_index import file_index
from app.utils.language import Translator


@setup_handler(require_auth=True)
async def file_link_callback(
    event: events.CallbackQuery.Event, user_settings: Setting, translator: Translator, account: Account
):
    """Show the download link of a file."""
    file_id = event.data.decode().removeprefix("file_link_")
    entry = file_index.get(account.id, file_id)
    if entry is None:
        await event.answer(translator.get("listExpired"), alert=True)
        return

    if entry.download_url:
        view = render_file_link_message(entry.name, entry.download_url, translator)
        await event.edit(view.message, buttons=view.buttons, link_preview=False)
    else:
        view = render_error_fetching_link_message(translator)
        await event.edit(view.message, buttons=view.buttons)

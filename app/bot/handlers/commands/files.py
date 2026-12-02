"""File browser handler."""

from telethon import events

from app.bot.decorators import setup_handler
from app.bot.views.navigation_view import render_folder_contents_message
from app.bot.views.shared_view import render_processing_message
from app.bot.views.status_view import render_no_files_message
from app.database.models import Account, Setting
from app.services.file_index import ROOT, ROOT_ID
from app.services.files import list_folder
from app.services.sonicbit import AsyncSonicBit
from app.utils.language import Translator


@setup_handler(require_auth=True)
async def files_handler(
    event: events.NewMessage.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
    account: Account,
):
    processing_view = render_processing_message(translator)
    status_message = await event.respond(processing_view.message)

    items = await list_folder(sonicbit_client, account.id, ROOT_ID, ROOT)

    if not items:
        view = render_no_files_message(translator)
        await status_message.edit(view.message, buttons=view.buttons)
        return

    view = render_folder_contents_message(ROOT, ROOT_ID, items, page=1, translator=translator)
    await status_message.edit(view.message, buttons=view.buttons)

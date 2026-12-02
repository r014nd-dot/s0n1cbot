"""File and folder navigation callback handlers."""

from telethon import events

from app.bot.decorators import setup_handler
from app.bot.views.navigation_view import (
    render_file_details_message,
    render_folder_contents_message,
)
from app.bot.views.status_view import render_no_files_message
from app.database.models import Account, Setting
from app.services.file_index import file_index
from app.services.files import list_folder
from app.services.sonicbit import AsyncSonicBit
from app.utils.language import Translator
from app.utils.validators import parse_callback_data


@setup_handler(require_auth=True)
async def folder_callback(
    event: events.CallbackQuery.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
    account: Account,
):
    """
    Handle folder navigation callback.

    Example callback data: "folder_3f2a9c1d0b7e4a56_page_2"
    """
    params = parse_callback_data(event.data.decode())
    folder_id = params.get("folder", "")
    page = int(params.get("page", 1))

    folder = file_index.get(account.id, folder_id)
    if folder is None or not folder.is_directory:
        await event.answer(translator.get("listExpired"), alert=True)
        return

    items = await list_folder(sonicbit_client, account.id, folder_id, folder)
    if not items and folder_id == "0":
        view = render_no_files_message(translator)
    else:
        view = render_folder_contents_message(folder, folder_id, items, page, translator)
    await event.edit(view.message, buttons=view.buttons)


@setup_handler(require_auth=True)
async def file_callback(
    event: events.CallbackQuery.Event, user_settings: Setting, translator: Translator, account: Account
):
    """
    Handle file view callback.

    Example callback data: "file_3f2a9c1d0b7e4a56"
    """
    file_id = event.data.decode().removeprefix("file_")
    entry = file_index.get(account.id, file_id)

    if entry is None or entry.is_directory:
        await event.answer(translator.get("listExpired"), alert=True)
        return

    view = render_file_details_message(file_id, entry, user_settings.playlist_format or "m3u", translator)
    await event.edit(view.message, link_preview=False, buttons=view.buttons)

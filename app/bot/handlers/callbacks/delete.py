"""File and folder deletion callback handlers."""

from telethon import events

from app.bot.decorators import setup_handler
from app.bot.views.status_view import (
    render_deleted_successfully_message,
    render_failed_to_delete_file_message,
    render_failed_to_delete_folder_message,
)
from app.database.models import Account, Setting
from app.services.file_index import ROOT_ID, file_index
from app.services.sonicbit import AsyncSonicBit
from app.utils.language import Translator


async def _delete(
    event: events.CallbackQuery.Event,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
    account: Account,
    entry_id: str,
    is_directory: bool,
):
    entry = file_index.get(account.id, entry_id)
    if entry is None or entry_id == ROOT_ID or entry.is_directory != is_directory:
        await event.answer(translator.get("listExpired"), alert=True)
        return

    if await sonicbit_client.delete_file(entry.path_info, is_directory=is_directory):
        file_index.forget(account.id, entry_id)
        view = render_deleted_successfully_message(translator)
    elif is_directory:
        view = render_failed_to_delete_folder_message(translator)
    else:
        view = render_failed_to_delete_file_message(translator)
    await event.edit(view.message, buttons=view.buttons)


@setup_handler(require_auth=True)
async def delete_file_callback(
    event: events.CallbackQuery.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
    account: Account,
):
    """Handle file deletion callback."""
    file_id = event.data.decode().removeprefix("delete_file_")
    await _delete(event, translator, sonicbit_client, account, file_id, is_directory=False)


@setup_handler(require_auth=True)
async def delete_folder_callback(
    event: events.CallbackQuery.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
    account: Account,
):
    """Handle folder deletion callback."""
    folder_id = event.data.decode().removeprefix("delete_folder_")
    await _delete(event, translator, sonicbit_client, account, folder_id, is_directory=True)

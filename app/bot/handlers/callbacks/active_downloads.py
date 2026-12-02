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
    callback_data = event.data.decode()  
    torrent_hash = callback_data.replace("active_", "")  # hash, not int  
  
    torrents = await sonicbit_client.list_torrents()  
    active_download = next((t for t in torrents if t.hash == torrent_hash), None)  # TODO: verify field  
  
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
    """Handle cancelling an active download."""  
    torrent_hash = event.data.decode().replace("cancel_download_", "")  
  
    await sonicbit_client.delete_torrent(torrent_hash)  
  
    await event.edit(translator.get("downloadCancelled"))

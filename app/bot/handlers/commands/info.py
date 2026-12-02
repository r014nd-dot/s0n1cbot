"""Account info handler."""

import asyncio

from telethon import events

from app.bot.decorators import setup_handler
from app.bot.views.info_view import render_account_info
from app.bot.views.shared_view import render_processing_message
from app.database.models import Setting
from app.services.sonicbit import AsyncSonicBit
from app.utils.language import Translator


@setup_handler(require_auth=True)
async def info_handler(
    event: events.NewMessage.Event,
    user_settings: Setting,
    translator: Translator,
    sonicbit_client: AsyncSonicBit,
):
    processing_view = render_processing_message(translator)
    status_message = await event.respond(processing_view.message)

    user, storage = await asyncio.gather(sonicbit_client.get_user_details(), sonicbit_client.get_storage_details())

    view = render_account_info(user, storage, translator, show_email=event.is_private)
    await status_message.edit(view.message, buttons=view.buttons)

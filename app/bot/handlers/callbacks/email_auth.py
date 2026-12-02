"""Email and password authentication callback handlers."""

from sonicbit.errors import AuthError
from telethon import events

from app.bot.client import bot
from app.bot.decorators import setup_handler
from app.bot.utils.conversation import ask
from app.bot.views import ViewResponse
from app.bot.views.login_view import (
    render_enter_email,
    render_enter_password_for,
    render_incorrect_password,
    render_logged_in,
    render_logging_in,
)
from app.database import get_session
from app.database.models import Setting
from app.database.repository import AccountRepository, SettingRepository
from app.services.sonicbit import AsyncSonicBit, is_app_blocked
from app.utils.language import Translator


@setup_handler()
async def login_email_callback(event: events.CallbackQuery.Event, user_settings: Setting, translator: Translator):
    """Handle email/password login callback."""
    has_accounts = bool(user_settings.default_account_id)
    status_message = None
    try:
        async with bot.conversation(user_settings.chat_id, timeout=300) as conv:
            await event.delete()
            email = await ask(conv, render_enter_email(translator), translator, has_accounts)
            password = await ask(
                conv,
                render_enter_password_for(email, translator),
                translator,
                has_accounts,
                delete_input=True,
            )

            view = render_logging_in(translator)
            status_message = await conv.send_message(view.message, buttons=view.buttons)

            # SonicBit tokens can only be renewed with the password, so it is always stored (encrypted).
            sonicbit_client = await AsyncSonicBit.connect(email, password)
            try:
                user = await sonicbit_client.get_user_details()
            finally:
                await sonicbit_client.close()

            username = user.username or user.name or user.email
            async with get_session() as session:
                account = await AccountRepository(session).create(
                    chat_id=user_settings.chat_id,
                    sonicbit_account_id=str(user.id),
                    token=sonicbit_client.token,
                    username=username,
                    email=email,
                    password=password,
                    is_premium=user.is_premium,
                )
                await SettingRepository(session).update(event, user_settings.chat_id, default_account_id=account.id)

            view = render_logged_in(username, translator)
            await status_message.edit(view.message, buttons=view.buttons)

    except TimeoutError:
        await event.respond(translator.get("conversationTimeout"))
    except AuthError as err:
        if is_app_blocked(err):
            view = ViewResponse(message=translator.get("sonicbitBlocked"))
        else:
            view = render_incorrect_password(translator, has_accounts=has_accounts)
        if status_message:
            await status_message.edit(view.message, buttons=view.buttons)
        else:
            await event.respond(view.message, buttons=view.buttons)

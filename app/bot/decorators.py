"""Custom decorators for handlers."""

import functools
import inspect
from collections.abc import Callable, Coroutine
from typing import Any

from sonicbit.errors import AuthError, SonicBitError
from structlog import get_logger
from telethon import errors, events
from telethon.tl import types as tl_types

from app.bot.views import ViewResponse
from app.bot.views.accounts_view import render_no_account
from app.database import get_session
from app.database.models import Setting
from app.database.repository import AccountRepository, ChatRepository, SettingRepository
from app.exceptions import NoAccountError
from app.services.sonicbit import AsyncSonicBit, is_app_blocked, save_refreshed_token
from app.utils.language import Translator, get_language_service

logger = get_logger(__name__)
language_service = get_language_service()


async def _inject_dependencies(
    func: Callable[..., Coroutine],
    event: events.NewMessage.Event | events.CallbackQuery.Event,
    user_settings: Setting,
    translator: Translator,
    require_auth: bool,
) -> dict:
    """Injects dependencies, including the SonicBit client if required."""
    dependencies: dict[str, Any] = {
        "event": event,
        "user_settings": user_settings,
        "translator": translator,
        "client": event.client,
    }

    if require_auth:
        if not user_settings.default_account_id:
            raise NoAccountError()

        async with get_session() as session:
            account = await AccountRepository(session).get_by_id(
                user_settings.default_account_id, user_settings.chat_id
            )

        if not account:
            raise NoAccountError()

        dependencies["account"] = account
        # Connecting logs in over the network, so only do it for handlers that use the client.
        if "sonicbit_client" in inspect.signature(func).parameters:
            dependencies["sonicbit_client"] = await AsyncSonicBit.for_account(account)

    return dependencies


async def _handle_exception(
    event: events.NewMessage.Event | events.CallbackQuery.Event,
    translator: Translator,
    exception: Exception,
):
    """Handle exceptions, log them, and send an appropriate response to the user."""
    if isinstance(exception, events.StopPropagation):
        raise exception

    view = None

    if isinstance(exception, NoAccountError):
        view = render_no_account(translator)

    elif isinstance(exception, AuthError):
        view = ViewResponse(message=translator.get("sonicbitBlocked" if is_app_blocked(exception) else "tokenExpired"))
        logger.warning(f"SonicBit authentication failed: {exception}")

    elif isinstance(exception, SonicBitError):
        view = ViewResponse(message=translator.get("somethingWrong"))
        logger.error(f"SonicBitError: {exception}", exc_info=True)

    elif isinstance(exception, errors.AlreadyInConversationError):
        pass

    # Any other unhandled exceptions
    else:
        view = ViewResponse(message=translator.get("somethingWrong"))
        logger.error(f"Unhandled exception: {exception}", exc_info=True)

    if view:
        if isinstance(event, events.CallbackQuery.Event):
            await event.edit(view.message, buttons=view.buttons)
        else:
            await event.respond(view.message, buttons=view.buttons)

    raise events.StopPropagation()


def setup_handler(require_auth: bool = False):
    """
    Primary decorator for handlers. It provides dependency injection and centralized exception handling.
    """

    def decorator(func):
        @functools.wraps(func)
        async def wrapper(event: events.NewMessage.Event | events.CallbackQuery.Event, *args: Any, **kwargs: Any):
            translator = None
            sonicbit_client: AsyncSonicBit | None = None
            account = None
            try:
                user_settings = kwargs.get("user_settings")
                if not user_settings:
                    sender = event.sender if isinstance(event.sender, tl_types.User) else None
                    async with get_session() as session:
                        # Keep the person's chat row current: profile, last active, reachable.
                        await ChatRepository(session).upsert(event.sender_id, sender)
                        user_settings = await SettingRepository(session).get_or_create(event.sender_id)

                translator = language_service.get_translator(user_settings.language)

                dependencies = await _inject_dependencies(func, event, user_settings, translator, require_auth)
                # Kept outside the handler's kwargs so a refreshed token is saved even if it doesn't take `account`.
                sonicbit_client = dependencies.get("sonicbit_client")
                account = dependencies.get("account")
                handler_parameters = inspect.signature(func).parameters
                injected_kwargs = {key: value for key, value in dependencies.items() if key in handler_parameters}

                # Merge original kwargs with injected dependencies (injected takes precedence)
                final_kwargs = {**kwargs, **injected_kwargs}

                return await func(*args, **final_kwargs)
            except Exception as err:
                translator = language_service.get_translator() if translator is None else translator
                await _handle_exception(event, translator, err)

            finally:
                if sonicbit_client:
                    if account is not None:
                        await save_refreshed_token(sonicbit_client, account)
                    await sonicbit_client.close()

        return wrapper

    return decorator

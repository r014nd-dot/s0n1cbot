"""Dependency-injection decorators: resolve an account, build a client, yield it."""

from __future__ import annotations

import functools
import logging
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

from sonicbit import SonicBit

from app.db import session_scope
from app.models import Account
from app.services.sonicbit_token import AccountTokenHandler

log = logging.getLogger(__name__)
T = TypeVar("T")


class AccountAuthError(Exception):
    """Injected account can no longer authenticate."""


def build_client(account: Account) -> SonicBit:
    if not account.password:
        raise AccountAuthError(f"account {account.id} has no password")
    return SonicBit(
        email=account.email,
        password=account.password,
        token_handler=AccountTokenHandler(account.id),
    )


def invalidate_token(account_id: int) -> None:
    with session_scope() as db:
        acct = db.get(Account, account_id)
        if acct is not None:
            acct.sonicbit_token = None


def _looks_like_auth_failure(exc: Exception) -> bool:
    text = str(exc).lower()
    return any(k in text for k in ("unauthor", "unauth", "401", "forbidden", "login", "token"))


def with_client(fn: Callable[..., Awaitable[T]]) -> Callable[..., Awaitable[T]]:
    """Inject an authenticated client for the active account as ``client=``."""

    @functools.wraps(fn)
    async def wrapper(*args: Any, account: Account, **kwargs: Any) -> T:
        client = build_client(account)
        try:
            return await fn(*args, account=account, client=client, **kwargs)
        except Exception as exc:
            if _looks_like_auth_failure(exc):
                log.warning("auth failed for account %s: %s", account.id, exc)
                invalidate_token(account.id)
                raise AccountAuthError(str(exc)) from exc
            raise

    return wrapper

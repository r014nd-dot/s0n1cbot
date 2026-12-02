"""Async wrapper around the synchronous SonicBit SDK."""

import asyncio
import functools
import os
import tempfile
from collections.abc import Callable
from typing import Any, TypeVar

from sonicbit import SonicBit
from sonicbit.enums import TorrentCommand
from sonicbit.errors import InvalidResponseError, SonicBitError
from sonicbit.handlers import TokenHandler
from sonicbit.models import AuthResponse, File, PathInfo, StorageDetails, Torrent, UserDetails

from app.database import get_session
from app.database.models import Account
from app.database.repository import AccountRepository

T = TypeVar("T")


def is_app_blocked(exc: Exception) -> bool:
    """SonicBit refuses logins from unofficial clients with "This app isn't supported" (HTTP 403)."""
    return "app isn't supported" in str(exc).lower()


class AccountTokenHandler(TokenHandler):
    """Holds an account's token in memory so a refreshed token can be saved to the database afterwards."""

    def __init__(self, token: str | None = None):
        self.token = token
        self.changed = False

    def read(self, email: str) -> str | None:
        return self.token

    def write(self, email: str, auth: AuthResponse) -> None:
        self.token = auth.token
        self.changed = True


class AsyncSonicBit:
    """Runs SonicBit SDK calls in a worker thread so they don't block the event loop."""

    def __init__(self, client: SonicBit, token_handler: AccountTokenHandler):
        self._client = client
        self._token_handler = token_handler

    @classmethod
    async def connect(cls, email: str, password: str, token: str | None = None) -> "AsyncSonicBit":
        """Create a client, logging in with email and password when there is no usable token."""
        handler = AccountTokenHandler(token)
        client = await asyncio.to_thread(SonicBit, email=email, password=password, token_handler=handler)
        return cls(client, handler)

    @classmethod
    async def for_account(cls, account: Account) -> "AsyncSonicBit":
        return await cls.connect(account.email or "", account.password or "", account.token)

    @property
    def token(self) -> str | None:
        return self._token_handler.token

    @property
    def token_changed(self) -> bool:
        return self._token_handler.changed

    async def _run(self, func: Callable[..., T], *args: Any, **kwargs: Any) -> T:
        return await asyncio.to_thread(functools.partial(func, *args, **kwargs))

    async def get_user_details(self) -> UserDetails:
        return await self._run(self._client.get_user_details)

    async def get_storage_details(self) -> StorageDetails:
        return await self._run(self._client.get_storage_details)

    async def list_files(self, path: PathInfo | None = None) -> list[File]:
        file_list = await self._run(self._client.list_files, path or PathInfo.root())
        return file_list.items

    async def delete_file(self, path: PathInfo, is_directory: bool) -> bool:
        return await self._run(self._client.delete_file, path, is_directory)

    async def list_torrents(self) -> list[Torrent]:
        torrent_list = await self._run(self._client.list_torrents)
        return list(torrent_list.torrents.values())

    async def add_torrent(self, uri: str) -> list[str]:
        """Add a magnet/torrent URL. Returns the URIs SonicBit accepted (empty if it already had them)."""
        return await self._run(self._client.add_torrent, uri)

    async def add_torrent_file(self, data: bytes, filename: str) -> bool:
        filename = os.path.basename(filename) or "upload.torrent"
        with tempfile.TemporaryDirectory() as tmp_dir:
            local_path = os.path.join(tmp_dir, filename)
            with open(local_path, "wb") as f:
                f.write(data)
            return await self._run(self._client.add_torrent_file, local_path)

    async def delete_torrent(self, torrent_hash: str, with_file: bool = True) -> bool:
        return await self._run(self._delete_torrent, torrent_hash, with_file)

    def _delete_torrent(self, torrent_hash: str, with_file: bool) -> bool:
        # SonicBit.delete_torrent (0.3.2) checks `key in hash` against the builtin and always raises.
        params = {
            "command": TorrentCommand.DELETE_TORRENT,
            "hash_list[]": [torrent_hash],
            "with_file": 1 if with_file else 0,
            **self._client.get_time_params(),
        }
        response = self._client._request(
            method="POST", url=self._client.url("/app/seedbox/torrent/delete"), params=params
        )
        try:
            json_data = response.json()
        except ValueError:
            raise InvalidResponseError.from_response(response) from None
        if "message" in json_data:
            raise SonicBitError(f"Failed to delete torrent: {json_data['message']}")
        return bool(json_data.get(torrent_hash))

    async def close(self) -> None:
        await asyncio.to_thread(self._client.session.close)


async def save_refreshed_token(client: AsyncSonicBit, account: Account) -> None:
    """Persist the account's token if the SDK logged in again during this request."""
    if not client.token_changed or not client.token:
        return
    async with get_session() as session:
        repo = AccountRepository(session)
        current = await repo.get_by_id(account.id, account.chat_id)
        # The row may have been deleted and its id reused by another login while the request ran.
        if current and current.sonicbit_account_id == account.sonicbit_account_id:
            await repo.update_token(account.id, account.chat_id, client.token)

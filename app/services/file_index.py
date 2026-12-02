"""Short ids for SonicBit file-manager paths, so they fit in Telegram's 64-byte callback data."""

import hashlib
import json
from collections import OrderedDict
from dataclasses import dataclass, field
from datetime import datetime

from sonicbit.models import File, PathInfo

ROOT_ID = "0"
MAX_ENTRIES = 20_000


@dataclass(frozen=True)
class Entry:
    name: str
    path: list[dict] = field(default_factory=list)
    is_directory: bool = True
    parent_id: str | None = None
    size: int = 0
    download_url: str = ""
    date_modified: datetime | None = None

    @property
    def path_info(self) -> PathInfo:
        return PathInfo.from_list(self.path) if self.path else PathInfo.root()


ROOT = Entry(name="")


def _entry_id(path: list[dict]) -> str:
    keys = json.dumps([item.get("key") for item in path])
    return hashlib.sha1(keys.encode(), usedforsecurity=False).hexdigest()[:16]


class FileIndex:
    """In-memory LRU map of (account, short id) -> Entry. Ids are lost on restart; users reopen /files."""

    def __init__(self, max_entries: int = MAX_ENTRIES):
        self._entries: OrderedDict[tuple[int, str], Entry] = OrderedDict()
        self._max_entries = max_entries

    def register(self, account_id: int, file: File, parent_id: str) -> tuple[str, Entry]:
        path = list(file.path_info.serialized)
        entry = Entry(
            name=file.name,
            path=path,
            is_directory=file.is_directory,
            parent_id=parent_id,
            size=file.size,
            download_url=file.download_url,
            date_modified=file.date_modified,
        )
        entry_id = _entry_id(path)
        key = (account_id, entry_id)
        self._entries[key] = entry
        self._entries.move_to_end(key)
        while len(self._entries) > self._max_entries:
            self._entries.popitem(last=False)
        return entry_id, entry

    def get(self, account_id: int, entry_id: str) -> Entry | None:
        if entry_id == ROOT_ID:
            return ROOT
        entry = self._entries.get((account_id, entry_id))
        if entry is not None:
            self._entries.move_to_end((account_id, entry_id))
        return entry

    def forget(self, account_id: int, entry_id: str) -> None:
        self._entries.pop((account_id, entry_id), None)


file_index = FileIndex()

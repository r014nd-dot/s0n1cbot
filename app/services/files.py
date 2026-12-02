"""Listing SonicBit folders through the short-id file index."""

from app.services.file_index import Entry, file_index
from app.services.sonicbit import AsyncSonicBit


async def list_folder(client: AsyncSonicBit, account_id: int, folder_id: str, folder: Entry) -> list[tuple[str, Entry]]:
    """List a folder, register its children and return them as (id, entry), folders first, by name."""
    files = await client.list_files(folder.path_info)
    items = [file_index.register(account_id, file, folder_id) for file in files]
    return sorted(items, key=lambda item: (not item[1].is_directory, item[1].name.lower()))

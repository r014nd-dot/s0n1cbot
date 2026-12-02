"""Views for navigating folders and files."""

from textwrap import dedent

from telethon import Button

from app.bot.views import ViewResponse
from app.config import settings
from app.services.file_index import ROOT_ID, Entry
from app.utils import format_date, format_size
from app.utils.language import Translator
from app.utils.media import is_audio, is_playable, is_video


def _file_emoji(name: str, translator: Translator) -> str:
    if is_video(name):
        return translator.get("videoEmoji")
    if is_audio(name):
        return translator.get("audioEmoji")
    return translator.get("fileEmoji")


def _build_folder_header(
    folder: Entry, folder_id: str, items: list[tuple[str, Entry]], page: int, total_pages: int, translator: Translator
) -> str:
    """Builds the text header for the folder contents message."""
    if folder_id == ROOT_ID:
        name = f"{translator.get('fileManagerBtn')} - {translator.get('rootLabel')}"
    else:
        name = f"{translator.get('folderEmoji')} {folder.name}"

    folders = [entry for _, entry in items if entry.is_directory]
    files = [entry for _, entry in items if not entry.is_directory]
    total_size = sum(entry.size for _, entry in items)
    dates = [entry.date_modified for _, entry in items if entry.date_modified]
    last_update = max(dates) if dates else folder.date_modified

    message_prefix = dedent(f"""
        <b>{name}</b>

        <i>{translator.get("foldersLabel")} {len(folders)}
        {translator.get("filesLabel")} {len(files)}
        {translator.get("sizeLabel")} {format_size(total_size)}
        {translator.get("lastUpdatedLabel")} {format_date(last_update)}</i>
    """)

    message_pagination = ""
    if total_pages > 1:
        message_pagination = f"\n{translator.get('pageLabel')} {page}/{total_pages}"

    return f"{message_prefix.strip()}{message_pagination}"


def _build_item_buttons(items: list[tuple[str, Entry]], translator: Translator) -> list:
    """Builds the list of buttons for files and folders."""
    buttons = []
    for entry_id, entry in items:
        if entry.is_directory:
            label = f"{translator.get('folderEmoji')} {entry.name}"
            data = f"folder_{entry_id}_page_1"
        else:
            label = f"{_file_emoji(entry.name, translator)} {entry.name}"
            data = f"file_{entry_id}"
        buttons.append([Button.inline(label, data.encode())])
    return buttons


def _build_pagination_buttons(folder_id: str, page: int, total_pages: int, translator: Translator) -> list:
    """Builds the pagination buttons (Previous/Next)."""
    buttons = []
    if page > 1:
        buttons.append(Button.inline(translator.get("previousBtn"), f"folder_{folder_id}_page_{page - 1}".encode()))
    if page < total_pages:
        buttons.append(Button.inline(translator.get("nextBtn"), f"folder_{folder_id}_page_{page + 1}".encode()))
    return buttons


def _build_action_buttons(folder_id: str, parent_id: str, translator: Translator) -> list:
    """Builds the action buttons (Delete, Play, Back)."""
    return [
        [
            Button.inline(translator.get("deleteBtn"), f"delete_folder_{folder_id}".encode()),
            Button.inline(translator.get("playlistBtn"), f"playlist_m3u_folder_{folder_id}".encode()),
        ],
        [Button.inline(translator.get("backBtn"), f"folder_{parent_id}_page_1".encode())],
    ]


def render_folder_contents_message(
    folder: Entry, folder_id: str, items: list[tuple[str, Entry]], page: int, translator: Translator
) -> ViewResponse:
    """Render the folder contents message and buttons with pagination.

    `items` must already be sorted (folders first)."""
    total_pages = max(1, (len(items) + settings.page_size - 1) // settings.page_size)
    page = min(max(page, 1), total_pages)
    start_index = (page - 1) * settings.page_size
    page_items = items[start_index : start_index + settings.page_size]

    message = _build_folder_header(folder, folder_id, items, page, total_pages, translator)
    buttons = _build_item_buttons(page_items, translator)

    pagination_row = _build_pagination_buttons(folder_id, page, total_pages, translator)
    if pagination_row:
        buttons.append(pagination_row)

    if folder_id != ROOT_ID:
        buttons.extend(_build_action_buttons(folder_id, folder.parent_id or ROOT_ID, translator))

    return ViewResponse(message=message.strip(), buttons=buttons or None)


def render_file_details_message(
    file_id: str,
    entry: Entry,
    playlist_format: str,
    translator: Translator,
) -> ViewResponse:
    """Render the file details message and buttons."""
    message = dedent(f"""
        <b>{_file_emoji(entry.name, translator)} {entry.name}</b>

        <i>{translator.get("sizeLabel")} {format_size(entry.size)}
        {translator.get("lastUpdatedLabel")} {format_date(entry.date_modified)}</i>
    """)

    buttons = [
        [
            Button.inline(translator.get("deleteBtn"), f"delete_file_{file_id}".encode()),
            Button.inline(translator.get("getLinkBtn"), f"file_link_{file_id}".encode()),
        ]
    ]
    if is_playable(entry.name):
        buttons.append(
            [Button.inline(translator.get("playlistBtn"), f"playlist_{playlist_format}_file_{file_id}".encode())]
        )

    buttons.append([Button.inline(translator.get("backBtn"), f"folder_{entry.parent_id or ROOT_ID}_page_1".encode())])

    return ViewResponse(message=message.strip(), buttons=buttons)

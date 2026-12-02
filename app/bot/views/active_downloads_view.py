"""Views for active downloads."""

from textwrap import dedent

from sonicbit.models import Torrent
from telethon import Button

from app.bot.views import ViewResponse
from app.utils import format_date, format_size, progress_bar
from app.utils.language import Translator


def is_paused(download: Torrent) -> bool:
    return any(word in status.lower() for status in download.status for word in ("pause", "stop"))


def render_download_status(download: Torrent, account_id: int, translator: Translator) -> ViewResponse:
    """Renders the detailed progress message for a single download."""
    progress = min(max(download.progress, 0), 100)
    title = download.name.strip()
    downloaded_bytes = (progress / 100) * download.size if download.size else 0
    status = ", ".join(download.status) or "N/A"

    message = dedent(f"""
        <b>{translator.get("activeDownloadsBtn")}</b>

        <b>{title}</b>
        <b>{translator.get("statusLabel")}</b> {status}
        <b>{translator.get("speedLabel")}</b> {download.download_rate_value} {download.download_rate_unit}
        <b>{translator.get("seedersLabel")}</b> {download.seeds_status}
        <b>{translator.get("peersLabel")}</b> {download.peers_status}
        <b>{translator.get("addedLabel")}</b> {format_date(download.date_added)}

        <b>{translator.get("progressLabel")}</b> {format_size(downloaded_bytes)} / {format_size(download.size)} ({float(progress):.1f}%)
        {progress_bar(progress, translator)}

        <b>{translator.get("pausedDownloadWarning") if is_paused(download) else ""}</b>
    """).strip()

    buttons = [[Button.inline(translator.get("cancelBtn"), f"cancel_dl_{account_id}_{download.hash}".encode())]]

    return ViewResponse(message=message, buttons=buttons)


def render_download_menu(active_downloads: list[Torrent], account_id: int, translator: Translator) -> ViewResponse:
    """Render a menu of buttons for multiple active downloads."""
    message = dedent(f"""
        <b>{translator.get("activeDownloadsBtn")}</b>

        {translator.get("selectDownload")}
    """)
    buttons = []
    for download in active_downloads:
        name = f"{download.name[:30]}..." if len(download.name) > 30 else download.name
        buttons.append(
            [Button.inline(f"{name} ({download.progress}%)", f"active_{account_id}_{download.hash}".encode())]
        )
    return ViewResponse(message=message.strip(), buttons=buttons)


def is_active(download: Torrent) -> bool:
    return download.progress < 100 and not download.deleted


def render_no_downloads_message(translator: Translator) -> ViewResponse:
    """Render the message when there are no active downloads."""
    return ViewResponse(message=translator.get("noActiveDownloads"))

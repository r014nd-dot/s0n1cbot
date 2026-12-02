"""Views for file download links."""

from textwrap import dedent

from telethon import Button

from app.bot.views import ViewResponse
from app.utils.language import Translator


def render_file_link_message(name: str, url: str, translator: Translator) -> ViewResponse:
    """Render the file download link message."""
    message = dedent(f"""
        <b>{translator.get("fileEmoji")} {name}</b>

        <b>{translator.get("downloadLinkLabel")}</b>:
        <code>{url}</code>
    """)
    buttons = [[Button.url(translator.get("downloadFileBtn"), url)]]
    return ViewResponse(message=message.strip(), buttons=buttons)

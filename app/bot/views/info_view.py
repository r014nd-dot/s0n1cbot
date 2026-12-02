"""Views for account information."""

from textwrap import dedent

from sonicbit.models import StorageDetails, UserDetails
from telethon import Button

from app.bot.views import ViewResponse
from app.utils import format_date, format_size, progress_bar
from app.utils.language import Translator

UPGRADE_URL = "https://my.sonicbit.net/upgrade"


def render_account_info(
    user: UserDetails, storage: StorageDetails, translator: Translator, show_email: bool = True
) -> ViewResponse:
    space_used = storage.size_byte_total
    space_max = storage.size_byte_limit
    progress = min(max(storage.percent, 0), 100)

    message = dedent(f"""
        <b>{translator.get("accountInfoBtn")}</b>

        <b>{translator.get("usernameLabel")}</b> <code>{user.username or user.name}</code>
        <b>{translator.get("emailLabel")}</b> <code>{user.email if show_email else "hidden"}</code>
        <b>{translator.get("planLabel")}</b> {user.plan_name}
        <b>{translator.get("daysLeftLabel")}</b> {user.days_left or "N/A"}
        <b>{translator.get("parallelDownloadsLabel")}</b> {storage.max_parallel}
        <b>{translator.get("memberSinceLabel")}</b> {format_date(user.member_since)}

        <b>{translator.get("storageLabel")}</b> {format_size(space_used)} / {format_size(space_max)}
        {progress_bar(progress, translator)}
    """)

    buttons = []
    if not user.is_premium:
        buttons.append([Button.url(translator.get("upgradeToPremiumBtn"), UPGRADE_URL)])

    return ViewResponse(message=message.strip(), buttons=buttons or None)

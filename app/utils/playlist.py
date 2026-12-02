"""Playlist generation utilities for M3U and XSPF formats."""

import tempfile
from typing import NamedTuple
from urllib.parse import quote

import xspf_lib as xspf

from app.services.file_index import Entry
from app.services.files import list_folder
from app.services.sonicbit import AsyncSonicBit
from app.utils.media import is_playable


class PlaylistResult(NamedTuple):
    file_path: str
    filename: str


def generate_playlist_content(tracks: list[dict], playlist_type: str, playlist_title: str) -> bytes:
    """Generates the content of the playlist file."""
    if playlist_type == "xspf":
        track_list = [xspf.Track(location=t["location"], title=t["title"]) for t in tracks]
        playlist = xspf.Playlist(title=playlist_title, trackList=track_list)
        return playlist.xml_string().encode()

    # Default to M3U
    playlist_content = ["#EXTM3U"]
    for track in tracks:
        playlist_content.append(f"#EXTINF:-1,{track['title']}")
        playlist_content.append(track["location"])
    return "\n".join(playlist_content).encode()


def _track(entry: Entry) -> dict:
    return {"location": quote(entry.download_url, safe="/:&?=%"), "title": entry.name}


def _write_playlist(tracks: list[dict], playlist_type: str, title: str) -> PlaylistResult:
    playlist_content = generate_playlist_content(tracks, playlist_type, title)
    # "vlc" is an M3U playlist; VLC doesn't open files with a .vlc extension.
    extension = "xspf" if playlist_type == "xspf" else "m3u"
    with tempfile.NamedTemporaryFile(mode="wb", delete=False, suffix=f".{extension}") as temp_f:
        temp_f.write(playlist_content)
        return PlaylistResult(file_path=temp_f.name, filename=f"{title}.{extension}")


async def _recursive_get_tracks(client: AsyncSonicBit, account_id: int, folder_id: str, folder: Entry) -> list[dict]:
    """Recursively fetches all playable tracks in a folder."""
    tracks = []
    items = await list_folder(client, account_id, folder_id, folder)
    for _, entry in items:
        if not entry.is_directory and entry.download_url and is_playable(entry.name):
            tracks.append(_track(entry))
    for entry_id, entry in items:
        if entry.is_directory:
            tracks.extend(await _recursive_get_tracks(client, account_id, entry_id, entry))
    return tracks


def generate_file_playlist(entry: Entry, playlist_type: str = "m3u") -> PlaylistResult | None:
    """Generate playlist for a single file."""
    if not entry.download_url:
        return None
    return _write_playlist([_track(entry)], playlist_type, entry.name)


async def generate_folder_playlist(
    client: AsyncSonicBit,
    account_id: int,
    folder_id: str,
    folder: Entry,
    playlist_type: str = "m3u",
) -> PlaylistResult | None:
    """Generate playlist for a folder."""
    tracks = await _recursive_get_tracks(client, account_id, folder_id, folder)
    if not tracks:
        return None
    return _write_playlist(tracks, playlist_type, folder.name or "SonicBit")

"""Media type detection by file extension."""

import os

VIDEO_EXTENSIONS = {
    ".3gp",
    ".avi",
    ".flv",
    ".m2ts",
    ".m4v",
    ".mkv",
    ".mov",
    ".mp4",
    ".mpeg",
    ".mpg",
    ".ogv",
    ".ts",
    ".webm",
    ".wmv",
}
AUDIO_EXTENSIONS = {".aac", ".alac", ".flac", ".m4a", ".mp3", ".ogg", ".opus", ".wav", ".wma"}


def _extension(name: str) -> str:
    return os.path.splitext(name)[1].lower()


def is_video(name: str) -> bool:
    return _extension(name) in VIDEO_EXTENSIONS


def is_audio(name: str) -> bool:
    return _extension(name) in AUDIO_EXTENSIONS


def is_playable(name: str) -> bool:
    return is_video(name) or is_audio(name)

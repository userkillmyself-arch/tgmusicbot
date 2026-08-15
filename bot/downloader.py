"""Fetches a single audio track from a URL and returns the local file path.

All downloads ultimately go through yt-dlp against YouTube. For Spotify links
specifically, Spotify's own Web API now requires the app owner's account to
have an active Premium subscription just to read track metadata (a policy
change independent of this bot), and even without that, the shared default
API key spotdl uses gets rate-limited across all of its users. To sidestep
both problems, we never call the Spotify API at all: we read the track title
and artist off the public, unauthenticated track page, then search and
download that from YouTube like any other request.
"""
from __future__ import annotations

import asyncio
import html as html_module
import logging
import re
import shlex
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Optional

from config import DOWNLOAD_DIR, AUDIO_BITRATE

log = logging.getLogger("downloader")

_SOURCE_PATTERNS = {
    "spotify": re.compile(r"open\.spotify\.com"),
    "soundcloud": re.compile(r"soundcloud\.com"),
    "youtube": re.compile(r"youtube\.com|youtu\.be"),
}

# Matches Spotify's <title> tag, e.g. "Bohemian Rhapsody - song by Queen | Spotify"
_SPOTIFY_TITLE_RE = re.compile(r"<title>(.*?)\s*\|\s*Spotify</title>", re.IGNORECASE | re.DOTALL)


class DownloadError(RuntimeError):
    pass


def identify_source(url: str) -> str:
    for name, pattern in _SOURCE_PATTERNS.items():
        if pattern.search(url):
            return name
    return "generic"


@dataclass
class DownloadResult:
    path: Path
    title: str


async def fetch(url: str, on_progress: Optional[Callable[[str], None]] = None) -> DownloadResult:
    """Download a track and return its local path. Raises DownloadError on failure."""
    source = identify_source(url)
    log.info("source=%s url=%s", source, url)

    if source == "spotify":
        query = await _spotify_url_to_search_query(url)
        log.info("resolved spotify link to search query: %s", query)
        if on_progress:
            on_progress(f"Found track: {query}. Searching on YouTube...")
        return await _fetch_via_ytdlp(f"ytsearch1:{query}", on_progress)

    return await _fetch_via_ytdlp(url, on_progress)


async def _spotify_url_to_search_query(url: str) -> str:
    """Read title/artist off the public Spotify track page - no API, no auth, no premium needed."""
    loop = asyncio.get_event_loop()

    def _fetch_html() -> str:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            return resp.read().decode("utf-8", errors="ignore")

    try:
        html = await loop.run_in_executor(None, _fetch_html)
    except Exception as e:
        raise DownloadError(f"Could not open the Spotify page: {e}") from e

    match = _SPOTIFY_TITLE_RE.search(html)
    if not match:
        raise DownloadError(
            "Could not read the track title off the Spotify page "
            "(maybe this isn't a track link, or the page format changed)."
        )

    raw_title = html_module.unescape(match.group(1).strip())
    # "Song Name - song by Artist" / "Song Name - song and lyrics by Artist" -> "Song Name Artist"
    query = re.sub(r"\s*-\s*song(?:\s+and\s+lyrics)?\s+by\s*", " ", raw_title, flags=re.IGNORECASE)
    return query.strip()


async def _run_subprocess(cmd: list[str], on_progress: Optional[Callable[[str], None]]) -> str:
    """Run a subprocess, streaming its combined output line-by-line as it arrives."""
    log.info("exec: %s", shlex.join(cmd))
    proc = await asyncio.create_subprocess_exec(
        *cmd,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.STDOUT,
    )

    output_lines: list[str] = []
    assert proc.stdout is not None
    async for raw_line in proc.stdout:
        line = raw_line.decode(errors="replace").rstrip()
        if not line:
            continue
        output_lines.append(line)
        log.info(line)
        if on_progress:
            on_progress(line)

    returncode = await proc.wait()
    full_output = "\n".join(output_lines)

    if returncode != 0:
        raise DownloadError(f"exit code {returncode}: {full_output[-800:]}")
    return full_output


async def _fetch_via_ytdlp(query_or_url: str, on_progress: Optional[Callable[[str], None]]) -> DownloadResult:
    before = {p.name for p in DOWNLOAD_DIR.glob("*.mp3")}

    cmd = [
        "yt-dlp",
        query_or_url,
        "--no-playlist",
        "-x", "--audio-format", "mp3", "--audio-quality", AUDIO_BITRATE,
        "--embed-thumbnail", "--add-metadata",
        "-o", str(DOWNLOAD_DIR / "%(title)s.%(ext)s"),
        "--newline",
        "--retries", "5",
        "--socket-timeout", "60",
    ]
    await _run_subprocess(cmd, on_progress)

    after = {p for p in DOWNLOAD_DIR.glob("*.mp3")}
    new_files = [p for p in after if p.name not in before]
    if not new_files:
        raise DownloadError("yt-dlp reported success but produced no new mp3 file")

    result_path = max(new_files, key=lambda p: p.stat().st_ctime)
    return DownloadResult(path=result_path, title=result_path.stem)

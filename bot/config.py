"""Runtime configuration, loaded entirely from environment variables."""
import os
from pathlib import Path

BOT_TOKEN = os.environ.get("BOT_TOKEN", "")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is missing")

DOWNLOAD_DIR = Path(os.environ.get("DOWNLOAD_DIR", "downloads"))
DOWNLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Telegram bot API caps audio uploads at 50 MB for bot uploads.
MAX_UPLOAD_BYTES = 50 * 1024 * 1024

AUDIO_BITRATE = os.environ.get("AUDIO_BITRATE", "320k")

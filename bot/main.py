import asyncio
import logging
import sys
import time

from aiogram import Bot, Dispatcher, F
from aiogram.filters import CommandStart
from aiogram.types import Message, FSInputFile

from config import BOT_TOKEN, MAX_UPLOAD_BYTES
from downloader import fetch, DownloadError

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    stream=sys.stdout,
)
log = logging.getLogger("bot")

bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Only edit the "status" message at most once a second so downloads with
# heavy progress output don't hit Telegram's rate limits.
_MIN_EDIT_INTERVAL = 1.0


@dp.message(CommandStart())
async def on_start(message: Message) -> None:
    await message.answer(
        "Send me a link to a track from YouTube, SoundCloud, or Spotify — I'll return an mp3."
    )


@dp.message(F.text.startswith("http"))
async def on_link(message: Message) -> None:
    url = message.text.strip()
    status = await message.answer("Got the link, starting the download...")

    last_edit = 0.0

    async def report(line: str) -> None:
        nonlocal last_edit
        now = time.monotonic()
        if now - last_edit < _MIN_EDIT_INTERVAL:
            return
        last_edit = now
        short = line[:200]
        try:
            await status.edit_text(f"Downloading...\n`{short}`", parse_mode="Markdown")
        except Exception:
            pass  # edits can fail (e.g. identical text, rate limit) - not fatal

    def progress_callback(line: str) -> None:
        # downloader runs the callback from an async context already,
        # so just schedule the coroutine on the running loop.
        asyncio.create_task(report(line))

    # Source services (YouTube/SoundCloud/Spotify) sometimes drop the connection
    # mid-request; retrying a couple of times usually succeeds without the user
    # having to resend the link themselves.
    MAX_ATTEMPTS = 3
    result = None
    last_error: Exception | None = None

    for attempt in range(1, MAX_ATTEMPTS + 1):
        try:
            result = await fetch(url, on_progress=progress_callback)
            break
        except DownloadError as e:
            last_error = e
            log.warning("download attempt %d/%d failed for %s: %s", attempt, MAX_ATTEMPTS, url, e)
        except Exception as e:
            last_error = e
            log.exception("unexpected error on attempt %d/%d for %s", attempt, MAX_ATTEMPTS, url)

        if attempt < MAX_ATTEMPTS:
            try:
                await status.edit_text(f"Attempt {attempt} failed, retrying ({attempt + 1}/{MAX_ATTEMPTS})...")
            except Exception:
                pass

    if result is None:
        if isinstance(last_error, DownloadError):
            await status.edit_text(f"Download failed after {MAX_ATTEMPTS} attempts: {last_error}")
        else:
            await status.edit_text(f"Unexpected error after {MAX_ATTEMPTS} attempts: {last_error}")
        return

    size = result.path.stat().st_size
    if size > MAX_UPLOAD_BYTES:
        await status.edit_text(
            f"The file is {size // (1024*1024)} MB, which exceeds Telegram's "
            f"bot upload limit (50 MB). Can't send it."
        )
        result.path.unlink(missing_ok=True)
        return

    try:
        await status.edit_text("Uploading file to Telegram...")
        await message.answer_audio(
            FSInputFile(result.path, filename=f"{result.title}.mp3"),
            title=result.title,
        )
        await status.edit_text("Done.")
    finally:
        result.path.unlink(missing_ok=True)


async def main() -> None:
    log.info("starting polling")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())

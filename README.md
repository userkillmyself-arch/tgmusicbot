# Telegram Music Downloader Bot

A self-hosted Telegram bot that downloads audio tracks from **YouTube**, **SoundCloud**, and **Spotify** links and sends them back as MP3 files, right in the chat.

> Rus version: [README.ru.md](README.ru.md)

## How it works

- **YouTube / SoundCloud** links are downloaded directly via [yt-dlp](https://github.com/yt-dlp/yt-dlp).
- **Spotify** links don't go through the Spotify API at all (it now requires a Premium account just to read metadata, and shared API keys get rate-limited). Instead, the bot reads the track title and artist off the public track page and searches for the same track on YouTube.
- Everything runs in Docker — Python, [aiogram](https://github.com/aiogram/aiogram), `yt-dlp`, `ffmpeg`, and [Deno](https://deno.com/) (needed by `yt-dlp` to solve YouTube's signature challenges) are all bundled in the image.

## Requirements

- Docker and Docker Compose (Docker Desktop on macOS/Windows, or Docker Engine + the `compose` plugin on Linux)
- A Telegram bot token from [@BotFather](https://t.me/BotFather)

## Setup

```bash
git clone <this-repo-url>
cd <repo-folder>
chmod +x setup.sh
./setup.sh
```

The script will:
1. Check that Docker is installed and running.
2. Ask for your bot token (saved locally to `.env`, never committed).
3. Build the Docker image and start the container.

Once it's running, open your bot in Telegram and send it a link.

## Usage

- `/start` — shows a short help message.
- Send any `https://` link from YouTube, SoundCloud, or Spotify — the bot downloads it, converts it to a 320kbps MP3, and sends it back as an audio file.

**Limits:**
- Telegram bots can't upload files larger than **50 MB**; longer tracks may not fit.
- Spotify tracks are matched by searching YouTube for the title/artist, so occasionally the closest match may be a cover or live version rather than the original studio recording.

## Managing the bot

```bash
docker compose logs -f     # follow logs
docker compose down        # stop
docker compose up -d       # start again (no rebuild)
docker compose build       # rebuild after code changes
```

## Project structure

```
.
├── setup.sh              # one-command installer/deploy script
├── Dockerfile
├── docker-compose.yml
└── bot/
    ├── main.py            # Telegram bot entrypoint (aiogram)
    ├── downloader.py       # download logic (yt-dlp + Spotify page resolution)
    ├── config.py           # environment-based configuration
    └── requirements.txt
```

## Platform compatibility

Works on **macOS, Linux, and Windows** — the bot itself runs entirely inside a Docker container, so the host OS doesn't matter much. See the note in the Russian README / chat history for details, or just: any machine with Docker installed and running will work, including Linux servers (a common way to keep the bot running 24/7 instead of on a laptop).

## Legal note

Downloading and redistributing copyrighted music may violate the terms of service of YouTube, SoundCloud, and Spotify, as well as copyright law in your jurisdiction, depending on how you use this bot.


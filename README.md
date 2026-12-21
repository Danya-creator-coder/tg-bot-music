<div align="center">

# 🎵 Nova Music

**A Telegram bot with a full web-style interface (Telegram Mini App) for finding and playing music.**

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![aiogram](https://img.shields.io/badge/aiogram-3-2CA5E0?logo=telegram&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![Render](https://img.shields.io/badge/Deployed_on-Render-46E3B7?logo=render&logoColor=white)

[**Open the bot in Telegram**](https://t.me/NovaMusicTGBot)

</div>

---

## About

Nova Music is more than a chat bot. Press **Open search** in the chat and a full-screen app opens inside Telegram: type a song or an artist, get five suggestions with album covers, and play the track right there with a real player.

## Features

- **Mini App interface**: a custom HTML/CSS/JS page that opens inside Telegram and follows the app's look.
- **Live search**: results appear as you type, with the five best matches and no duplicates (remasters and re-releases are merged).
- **Built-in player**: play and pause, seek bar, next and previous track, volume and mute, album art, and an equalizer animation on the playing track.
- **Full-length songs** through the official embedded YouTube player, with an automatic fallback to 30-second previews.
- **Several music sources**: Deezer first, iTunes Search as a fallback when a source is unavailable.
- **Webhook mode** for serverless-style hosting, long polling for local development.

## Tech stack

| Layer | Technologies |
|---|---|
| Bot | Python 3.13, aiogram 3 |
| Backend | FastAPI, uvicorn, httpx, Pydantic |
| Frontend | Vanilla JavaScript, HTML, CSS, Telegram Web Apps SDK, YouTube IFrame API |
| Music data | Deezer API, iTunes Search API, YouTube Data API v3 |
| Infrastructure | Docker, Docker Compose, Cloudflare Tunnel, Render |
| Quality | pytest, Ruff, multi-stage Docker build with tests |

## How it works

```
                  ┌────────────────────────────┐
  Telegram  ────► │  FastAPI service           │
  (webhook)       │  • /telegram/webhook (bot) │
                  │  • /api/search             │ ──► Deezer / iTunes
  Mini App  ────► │  • /api/video              │ ──► YouTube Data API
  (browser)       │  • static Mini App         │
                  └────────────────────────────┘
```

In production, one container serves the Mini App, the API and the Telegram webhook. For local development, Docker Compose runs the bot (long polling), the API and a Cloudflare Tunnel that gives the Mini App the HTTPS address Telegram requires. The bot discovers the tunnel address on its own and keeps its menu button up to date.

## Engineering notes

- **Security**: webhook requests are accepted only with Telegram's secret token (constant-time comparison), a strict Content Security Policy, and all external data is rendered with `textContent` to prevent XSS. Secrets live in `.env` and are never committed.
- **Hardened containers**: non-root user, read-only filesystem, all Linux capabilities dropped, memory and process limits, log rotation.
- **Reproducible builds**: all dependencies are pinned, and the Docker `test` stage runs Ruff and pytest.
- **Resilience**: the search chain falls back to another provider on failure, YouTube lookups are cached to save API quota, and the player recovers from playback errors.
- **Health checks**: the Docker image reports its health, and the API exposes `/healthz`.

## Run locally

Requirements: Docker and a bot token from [@BotFather](https://t.me/BotFather).

```bash
git clone https://github.com/Danya-creator-coder/tg-bot-music.git
cd tg-bot-music
cp .env.example .env        # then set BOT_TOKEN (and optionally YOUTUBE_API_KEY)
docker compose up -d --build
```

Send `/start` to your bot. Stop everything with `docker compose down`.

Run tests and the linter:

```bash
docker build --target test .
```

### Environment variables

| Variable | Required | Description |
|---|---|---|
| `BOT_TOKEN` | yes | Token from @BotFather |
| `YOUTUBE_API_KEY` | no | Enables full-length songs; without it the app plays 30-second previews |
| `LOG_LEVEL` | no | `DEBUG`, `INFO`, `WARNING` or `ERROR` (default `INFO`) |
| `WEBAPP_URL` | no | Fixed public URL of the Mini App instead of the tunnel address |

## Deploy to Render

The repository contains a `render.yaml` blueprint.

1. In Render choose **New → Blueprint** and select this repository.
2. Set `BOT_TOKEN` and `YOUTUBE_API_KEY`.
3. After the first deploy the service registers its own webhook, and the bot is ready.

On the free plan the service sleeps after 15 minutes of inactivity, so the first reply after a pause can take about a minute.

## Project structure

```
app/
├── api/          FastAPI app and Telegram webhook
├── bot/          aiogram handlers, polling entry point, health check
├── providers/    Deezer, iTunes and YouTube clients, fallback chain
├── config.py     typed settings from environment variables
└── logging.py
webapp/           Mini App (index.html, style.css, app.js)
tests/            pytest suite
Dockerfile        multi-stage build (builder, test, runtime)
docker-compose.yml
render.yaml
```

## Roadmap

- [ ] Typo-tolerant search (keyboard layout fix, transliteration, fuzzy ranking)
- [ ] PostgreSQL: search history and favorites per user
- [ ] Redis: search cache and rate limiting
- [ ] Verification of Telegram `initData` on API requests

## Notes

The app does not download or redistribute music. Songs play through the official YouTube embedded player, and previews come from the public Deezer and iTunes APIs.

---

<div align="center">

### 🎧 Try it

**[t.me/NovaMusicTGBot](https://t.me/NovaMusicTGBot)**

</div>

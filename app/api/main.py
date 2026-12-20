import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.staticfiles import StaticFiles

from app.logging import setup_logging
from app.providers.base import Provider, ProviderError, Track
from app.providers.deezer import DeezerProvider
from app.providers.youtube import YouTubeVideos

WEBAPP_DIR = Path(__file__).resolve().parents[2] / "webapp"
RESULTS_LIMIT = 5

SECURITY_HEADERS = {
    "Content-Security-Policy": (
        "default-src 'self'; script-src 'self' https://telegram.org https://www.youtube.com; "
        "frame-src https://www.youtube.com; "
        "img-src 'self' https://*.dzcdn.net; media-src https://*.dzcdn.net; "
        "style-src 'self'; object-src 'none'; base-uri 'none'; "
        "frame-ancestors 'self' https://web.telegram.org"
    ),
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "strict-origin-when-cross-origin",
}

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    setup_logging(os.getenv("LOG_LEVEL", "INFO"))
    logging.getLogger("httpx").setLevel(logging.WARNING)
    async with httpx.AsyncClient(timeout=8) as client:
        app.state.provider = DeezerProvider(client)
        app.state.videos = YouTubeVideos(client, os.getenv("YOUTUBE_API_KEY", ""))
        yield


app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)


def get_provider(request: Request) -> Provider:
    return request.app.state.provider


def get_videos(request: Request) -> YouTubeVideos:
    return request.app.state.videos


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.update(SECURITY_HEADERS)
    return response


@app.get("/healthz")
async def healthz() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/search")
async def search(
    q: Annotated[str, Query(min_length=1, max_length=100)],
    provider: Annotated[Provider, Depends(get_provider)],
) -> list[Track]:
    query = q.strip()
    if not query:
        return []
    try:
        return await provider.search(query, RESULTS_LIMIT)
    except ProviderError as error:
        logger.warning("Search failed: %s", error)
        raise HTTPException(502, "Music service is unavailable") from error


@app.get("/api/video")
async def video(
    q: Annotated[str, Query(min_length=1, max_length=200)],
    videos: Annotated[YouTubeVideos, Depends(get_videos)],
) -> dict[str, str | None]:
    try:
        return {"video_id": await videos.find(q.strip())}
    except ProviderError as error:
        logger.warning("Video lookup failed: %s", error)
        raise HTTPException(502, "Video service is unavailable") from error


app.mount("/", StaticFiles(directory=WEBAPP_DIR, html=True), name="webapp")

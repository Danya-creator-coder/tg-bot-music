import httpx
import pytest

from app.providers.base import ProviderError
from app.providers.deezer import DeezerProvider
from app.providers.fallback import FallbackProvider
from app.providers.itunes import ITunesProvider

ITUNES = {
    "results": [
        {
            "trackId": 7,
            "trackName": "Song",
            "artistName": "Artist",
            "artworkUrl100": "https://x.mzstatic.com/100x100bb.jpg",
            "trackViewUrl": "https://music.apple.com/x",
            "trackTimeMillis": 61000,
        }
    ]
}


def client(payload, status=200):
    transport = httpx.MockTransport(lambda request: httpx.Response(status, json=payload))
    return httpx.AsyncClient(transport=transport)


async def test_itunes_answers_when_deezer_fails():
    provider = FallbackProvider(
        DeezerProvider(client({"error": {"code": 4, "message": "Quota limit exceeded"}})),
        ITunesProvider(client(ITUNES)),
    )
    [track] = await provider.search("song", 5)
    assert (track.source, track.duration) == ("itunes", 61)
    assert track.cover_url.endswith("300x300bb.jpg")


async def test_error_when_every_provider_fails():
    provider = FallbackProvider(
        DeezerProvider(client({"error": {"code": 4, "message": "Quota limit exceeded"}})),
        ITunesProvider(client({}, 403)),
    )
    with pytest.raises(ProviderError, match="Quota limit exceeded.*iTunes"):
        await provider.search("song", 5)

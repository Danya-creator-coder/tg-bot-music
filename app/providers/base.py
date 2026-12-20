from typing import Protocol

from pydantic import BaseModel


class Track(BaseModel):
    id: str
    title: str
    artist: str
    album: str = ""
    cover_url: str = ""
    preview_url: str = ""
    link: str
    duration: int = 0
    source: str


class ProviderError(Exception):
    pass


class Provider(Protocol):
    async def search(self, query: str, limit: int) -> list[Track]: ...


def unique_tracks(tracks: list[Track], limit: int) -> list[Track]:
    unique: dict[tuple[str, str], Track] = {}
    for track in tracks:
        title = track.title.casefold().split("(")[0].strip()
        unique.setdefault((track.artist.casefold(), title), track)
    return list(unique.values())[:limit]

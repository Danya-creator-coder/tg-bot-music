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

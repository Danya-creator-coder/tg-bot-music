import httpx

from app.providers.base import ProviderError, Track

API_URL = "https://api.deezer.com/search"


def _key(track: Track) -> tuple[str, str]:
    title = track.title.casefold().split("(")[0].strip()
    return track.artist.casefold(), title


class DeezerProvider:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def search(self, query: str, limit: int) -> list[Track]:
        try:
            response = await self._client.get(API_URL, params={"q": query, "limit": limit * 5})
            response.raise_for_status()
            payload = response.json()
            if "error" in payload:
                raise ProviderError("Deezer returned an error")
            tracks = [self._parse(item) for item in payload["data"]]
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            raise ProviderError(type(error).__name__) from error

        unique: dict[tuple[str, str], Track] = {}
        for track in tracks:
            unique.setdefault(_key(track), track)
        return list(unique.values())[:limit]

    @staticmethod
    def _parse(item: dict) -> Track:
        album = item.get("album") or {}
        return Track(
            id=str(item["id"]),
            title=item["title"],
            artist=item["artist"]["name"],
            album=album.get("title") or "",
            cover_url=album.get("cover_medium") or "",
            preview_url=item.get("preview") or "",
            link=item["link"],
            duration=item.get("duration") or 0,
            source="deezer",
        )

import httpx

from app.providers.base import ProviderError, Track, unique_tracks

API_URL = "https://itunes.apple.com/search"


class ITunesProvider:
    def __init__(self, client: httpx.AsyncClient) -> None:
        self._client = client

    async def search(self, query: str, limit: int) -> list[Track]:
        try:
            response = await self._client.get(
                API_URL, params={"term": query, "entity": "song", "limit": limit * 5}
            )
            response.raise_for_status()
            tracks = [self._parse(item) for item in response.json()["results"]]
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            raise ProviderError(f"iTunes: {type(error).__name__}") from error
        return unique_tracks(tracks, limit)

    @staticmethod
    def _parse(item: dict) -> Track:
        return Track(
            id=str(item["trackId"]),
            title=item["trackName"],
            artist=item["artistName"],
            album=item.get("collectionName") or "",
            cover_url=(item.get("artworkUrl100") or "").replace("100x100", "300x300"),
            preview_url=item.get("previewUrl") or "",
            link=item["trackViewUrl"],
            duration=(item.get("trackTimeMillis") or 0) // 1000,
            source="itunes",
        )

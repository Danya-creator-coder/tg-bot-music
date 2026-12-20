from collections import OrderedDict

import httpx

from app.providers.base import ProviderError

API_URL = "https://www.googleapis.com/youtube/v3/search"
CACHE_SIZE = 1000


class YouTubeVideos:
    def __init__(self, client: httpx.AsyncClient, api_key: str = "") -> None:
        self._client = client
        self._key = api_key.strip()
        self._cache: OrderedDict[str, str | None] = OrderedDict()

    async def find(self, query: str) -> str | None:
        if not self._key:
            return None
        cache_key = query.casefold()
        if cache_key in self._cache:
            self._cache.move_to_end(cache_key)
            return self._cache[cache_key]
        try:
            response = await self._client.get(
                API_URL,
                params={
                    "part": "id",
                    "q": query,
                    "type": "video",
                    "videoEmbeddable": "true",
                    "videoCategoryId": "10",
                    "maxResults": 1,
                },
                headers={"X-goog-api-key": self._key},
            )
            response.raise_for_status()
            items = response.json()["items"]
            video_id = items[0]["id"]["videoId"] if items else None
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as error:
            raise ProviderError(type(error).__name__) from error

        self._cache[cache_key] = video_id
        if len(self._cache) > CACHE_SIZE:
            self._cache.popitem(last=False)
        return video_id

import logging

from app.providers.base import Provider, ProviderError, Track

logger = logging.getLogger(__name__)


class FallbackProvider:
    def __init__(self, *providers: Provider) -> None:
        self._providers = providers

    async def search(self, query: str, limit: int) -> list[Track]:
        errors = []
        for provider in self._providers:
            try:
                return await provider.search(query, limit)
            except ProviderError as error:
                logger.warning("%s failed: %s", type(provider).__name__, error)
                errors.append(str(error))
        raise ProviderError("; ".join(errors))

import httpx
from fastapi.testclient import TestClient

from app.api.main import app, get_videos
from app.providers.youtube import YouTubeVideos


def videos(handler, key="test-key"):
    return YouTubeVideos(httpx.AsyncClient(transport=httpx.MockTransport(handler)), key)


def get(service):
    app.dependency_overrides[get_videos] = lambda: service
    try:
        return TestClient(app).get("/api/video", params={"q": "Artist Song"})
    finally:
        app.dependency_overrides.clear()


def test_video_is_found_once_and_cached():
    calls = []

    def handler(request):
        calls.append(request)
        return httpx.Response(200, json={"items": [{"id": {"videoId": "abc"}}]})

    service = videos(handler)
    assert get(service).json() == {"video_id": "abc"}
    assert get(service).json() == {"video_id": "abc"}
    assert len(calls) == 1
    assert "test-key" not in str(calls[0].url)


def test_without_key_nothing_is_requested():
    assert get(videos(lambda request: 1 / 0, key="")).json() == {"video_id": None}


def test_quota_error_is_502():
    assert get(videos(lambda request: httpx.Response(403, json={}))).status_code == 502

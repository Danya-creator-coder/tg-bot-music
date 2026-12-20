import httpx
import pytest
from fastapi.testclient import TestClient

from app.api.main import app, get_provider
from app.providers.deezer import DeezerProvider


def item(track_id, title, artist="Artist"):
    return {
        "id": track_id,
        "title": title,
        "artist": {"name": artist},
        "album": {"title": "Album", "cover_medium": "https://x.dzcdn.net/c.jpg"},
        "preview": "",
        "link": f"https://www.deezer.com/track/{track_id}",
        "duration": 100,
    }


def client_with(payload, status=200):
    transport = httpx.MockTransport(lambda request: httpx.Response(status, json=payload))
    provider = DeezerProvider(httpx.AsyncClient(transport=transport))
    app.dependency_overrides[get_provider] = lambda: provider
    return TestClient(app)


@pytest.fixture(autouse=True)
def clear_overrides():
    yield
    app.dependency_overrides.clear()


def test_returns_five_tracks_without_duplicates():
    data = [item(1, "Song"), item(2, "Song (Remastered)")]
    data += [item(n, f"Other {n}") for n in range(3, 10)]
    response = client_with({"data": data}).get("/api/search", params={"q": "song"})
    assert response.status_code == 200
    assert [t["id"] for t in response.json()] == ["1", "3", "4", "5", "6"]


@pytest.mark.parametrize(
    ("payload", "status"), [({"error": {"code": 4}}, 200), ({}, 500), ({"data": [{}]}, 200)]
)
def test_provider_failure_is_502(payload, status):
    assert client_with(payload, status).get("/api/search?q=a").status_code == 502


@pytest.mark.parametrize("query", ["", "a" * 101])
def test_query_length_is_validated(query):
    assert client_with({"data": []}).get("/api/search", params={"q": query}).status_code == 422


def test_page_is_served_with_security_headers():
    response = client_with({"data": []}).get("/")
    assert "Content-Security-Policy" in response.headers
    assert "app.js" in response.text


def test_page_is_always_revalidated():
    assert client_with({"data": []}).get("/").headers["Cache-Control"] == "no-cache"

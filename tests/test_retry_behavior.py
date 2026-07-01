from __future__ import annotations

import httpx

from wordpress_audit.wordpress_client import WordPressClient


def test_retryable_status_succeeds_after_retry(monkeypatch):
    responses = [
        httpx.Response(503, request=httpx.Request("GET", "https://example.com/wp-json/wp/v2/posts")),
        httpx.Response(200, json=[], request=httpx.Request("GET", "https://example.com/wp-json/wp/v2/posts")),
    ]

    class FakeClient:
        def __init__(self, *args, **kwargs):
            pass
        def __enter__(self):
            return self
        def __exit__(self, *args):
            return None
        def get(self, url, params=None):
            return responses.pop(0)

    monkeypatch.setattr("wordpress_audit.wordpress_client.httpx.Client", FakeClient)
    monkeypatch.setattr("wordpress_audit.wordpress_client.time.sleep", lambda _: None)
    monkeypatch.setattr("wordpress_audit.wordpress_client.random.uniform", lambda a, b: 0)
    client = WordPressClient("https://example.com", max_retries=2)
    response = client.get("/wp-json/wp/v2/posts")
    assert response.status_code == 200
    assert client.total_requests == 2

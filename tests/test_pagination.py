from __future__ import annotations

import httpx

from wordpress_audit.collector import collect_posts
from wordpress_audit.config import RuntimeConfig


def make_post(post_id: int) -> dict:
    return {"id": post_id, "date": "2024-01-01", "modified": "2024-01-02", "link": f"https://example.com/{post_id}", "title": {"rendered": f"Post {post_id}"}, "content": {"rendered": ""}, "excerpt": {"rendered": ""}}


def test_pagination_uses_total_pages_and_collects_more_than_100(monkeypatch, tmp_path):
    calls = []
    def fake_get(self, path, params=None):
        page = params["page"]
        calls.append(page)
        posts = [make_post(i) for i in range((page - 1) * 100 + 1, min(page * 100, 205) + 1)]
        return httpx.Response(200, headers={"x-wp-total": "205", "X-WP-TotalPages": "3"}, json=posts, request=httpx.Request("GET", "https://example.com"))
    monkeypatch.setattr("wordpress_audit.wordpress_client.WordPressClient.get", fake_get)
    posts = collect_posts(RuntimeConfig("https://example.com", tmp_path))
    assert calls == [1, 2, 3]
    assert len(posts) == 205


def test_missing_headers_stops_on_empty_page(monkeypatch, tmp_path):
    def fake_get(self, path, params=None):
        page = params["page"]
        posts = [make_post(1)] if page == 1 else []
        return httpx.Response(200, json=posts, request=httpx.Request("GET", "https://example.com"))
    monkeypatch.setattr("wordpress_audit.wordpress_client.WordPressClient.get", fake_get)
    assert len(collect_posts(RuntimeConfig("https://example.com", tmp_path))) == 1


def test_duplicate_post_ids_are_deduplicated(monkeypatch, tmp_path):
    def fake_get(self, path, params=None):
        page = params["page"]
        posts = [make_post(1), make_post(1)] if page == 1 else [make_post(2)]
        return httpx.Response(200, headers={"X-WP-TotalPages": "2"}, json=posts, request=httpx.Request("GET", "https://example.com"))
    monkeypatch.setattr("wordpress_audit.wordpress_client.WordPressClient.get", fake_get)
    assert [p["id"] for p in collect_posts(RuntimeConfig("https://example.com", tmp_path))] == [1, 2]

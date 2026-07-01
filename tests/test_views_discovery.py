from __future__ import annotations

import httpx

from wordpress_audit.io_utils import write_json
from wordpress_audit.views.discovery import discover_views
from wordpress_audit.views.post_meta import find_view_field


def test_view_field_discovery():
    assert find_view_field({"meta": {"post_views_count": 12}}) == ("meta.post_views_count", 12)


def test_discover_views_selects_none_without_fields(monkeypatch, tmp_path):
    write_json(tmp_path / "raw" / "posts.json", [{"id": 1, "meta": {}}])
    def fake_get(self, path, params=None):
        return httpx.Response(200, json={"namespaces": ["wp/v2"]}, request=httpx.Request("GET", "https://example.com"))
    monkeypatch.setattr("wordpress_audit.wordpress_client.WordPressClient.get", fake_get)
    report = discover_views("https://example.com", tmp_path)
    assert report["selected_provider"] == "none"


def test_ambiguous_view_fields_are_not_selected():
    assert find_view_field({"views": 1, "meta": {"pageviews": 2}}) is None

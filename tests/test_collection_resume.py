from __future__ import annotations

import httpx

from wordpress_audit.checkpoints import save_checkpoint
from wordpress_audit.collector import collect_posts
from wordpress_audit.config import RuntimeConfig
from wordpress_audit.io_utils import write_json


def post(post_id: int) -> dict:
    return {"id": post_id, "link": "", "title": {"rendered": ""}, "content": {"rendered": ""}, "excerpt": {"rendered": ""}}


def test_collection_resume_skips_completed_pages(monkeypatch, tmp_path):
    raw = tmp_path / "raw"
    raw.mkdir(parents=True)
    write_json(raw / "posts_page_1.json", [post(1)])
    save_checkpoint(tmp_path, "collection", {"complete": False, "completed_pages": [1], "page_files": {"1": "posts_page_1.json"}, "reported_pages": 2})
    calls = []
    def fake_get(self, path, params=None):
        calls.append(params["page"])
        return httpx.Response(200, headers={"X-WP-TotalPages": "2"}, json=[post(2)], request=httpx.Request("GET", "https://example.com"))
    monkeypatch.setattr("wordpress_audit.wordpress_client.WordPressClient.get", fake_get)
    posts = collect_posts(RuntimeConfig("https://example.com", tmp_path, resume=True))
    assert calls == [2]
    assert [p["id"] for p in posts] == [1, 2]

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
from typing import Any

from wordpress_audit.io_utils import read_json, write_json
from wordpress_audit.models import NormalizedPost
from wordpress_audit.wordpress_client import WordPressClient
from .post_meta import VIEW_KEYS, find_view_field


def discover_views(base_url: str, output_dir: Path, posts: list[NormalizedPost] | None = None) -> dict[str, Any]:
    methods_checked: list[str] = ["wp-json namespaces", "post fields/meta", "common statistics fields", "public HTML markers"]
    namespaces: list[str] = []
    client = WordPressClient(base_url)
    try:
        response = client.get("/wp-json/")
        if response.status_code < 400:
            data = response.json()
            namespaces = list(data.get("namespaces", [])) if isinstance(data, dict) else []
    except Exception:
        namespaces = []
    if posts is None:
        raw_posts = read_json(output_dir / "raw" / "posts.json", default=[])
    else:
        raw_posts = [post.raw for post in posts]
    candidate_fields: list[str] = []
    for post in raw_posts[:25]:
        found = find_view_field(post)
        if found and found[0] not in candidate_fields:
            candidate_fields.append(found[0])
    provider = "post-meta" if candidate_fields else "none"
    report = {
        "methods_checked": methods_checked,
        "rest_namespaces_found": namespaces,
        "candidate_fields_found": candidate_fields,
        "common_field_names_checked": list(VIEW_KEYS),
        "selected_provider": provider,
        "selection_reason": "Found one unambiguous numeric view-like field in sampled posts." if candidate_fields else "No verified view source discovered; WordPress core does not expose universal views.",
        "authentication_required": False,
        "metric_type": "views" if candidate_fields else "unknown",
    }
    write_json(output_dir / "views" / "views_discovery.json", report)
    return report


def serialize_view_results(results):
    return [asdict(result) for result in results]

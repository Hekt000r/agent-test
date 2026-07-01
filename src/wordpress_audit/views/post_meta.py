from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from wordpress_audit.models import NormalizedPost, ViewResult
from .base import empty_result

VIEW_KEYS = ("views", "view_count", "post_views", "post_views_count", "views_count", "pageviews", "page_views", "hits", "visit_count", "entry_views")


def find_view_field(data: dict[str, Any]) -> tuple[str, int | float] | None:
    candidates: list[tuple[str, int | float]] = []
    def walk(obj: Any, prefix: str = "") -> None:
        if isinstance(obj, dict):
            for key, value in obj.items():
                name = f"{prefix}.{key}" if prefix else str(key)
                if str(key).lower() in VIEW_KEYS and isinstance(value, (int, float)):
                    candidates.append((name, value))
                elif isinstance(value, (dict, list)):
                    walk(value, name)
        elif isinstance(obj, list):
            for idx, value in enumerate(obj):
                walk(value, f"{prefix}[{idx}]")
    walk(data)
    if len(candidates) == 1:
        return candidates[0]
    return None


class PostMetaViewsProvider:
    name = "post-meta"

    def get_views(self, post: NormalizedPost) -> ViewResult:
        found = find_view_field(post.raw)
        if not found:
            return empty_result(post, self.name, "not_available", "No unambiguous numeric view field found in post REST data.")
        field, value = found
        return ViewResult(post.post_id, post.url, post.title, self.name, field.split(".")[-1], value, "all-time", None, None, datetime.now(timezone.utc).isoformat(), field, "success", notes="Value read from WordPress REST post field/meta.")

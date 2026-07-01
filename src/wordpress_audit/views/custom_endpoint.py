from __future__ import annotations

import os
from datetime import datetime, timezone


import httpx

from wordpress_audit.models import NormalizedPost, ViewResult
from .base import empty_result


class CustomEndpointViewsProvider:
    name = "custom-endpoint"

    def get_views(self, post: NormalizedPost) -> ViewResult:
        endpoint = os.getenv("CUSTOM_VIEWS_ENDPOINT")
        if not endpoint:
            return empty_result(post, self.name, "unsupported", "Set CUSTOM_VIEWS_ENDPOINT with {post_id} or {url} placeholder.")
        url = endpoint.replace("{post_id}", str(post.post_id)).replace("{url}", post.url)
        try:
            response = httpx.get(url, timeout=30.0)
            response.raise_for_status()
            data = response.json()
        except Exception as exc:
            return empty_result(post, self.name, "request_failed", error=type(exc).__name__)
        value = data.get("views") or data.get("view_count") or data.get("pageviews")
        if isinstance(value, (int, float)):
            return ViewResult(post.post_id, post.url, post.title, self.name, "views", value, data.get("metric_scope", "unknown-range"), data.get("date_range_start"), data.get("date_range_end"), datetime.now(timezone.utc).isoformat(), url, "success", notes="Value returned by configured custom endpoint.")
        return empty_result(post, self.name, "not_available", "Custom endpoint did not return numeric views/view_count/pageviews.")

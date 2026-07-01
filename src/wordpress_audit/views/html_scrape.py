from __future__ import annotations

import re
from datetime import datetime, timezone

import httpx

from wordpress_audit.models import NormalizedPost, ViewResult
from .base import empty_result


class HtmlScrapeViewsProvider:
    name = "html-scrape"

    def get_views(self, post: NormalizedPost) -> ViewResult:
        if not post.url:
            return empty_result(post, self.name, "unresolved_url", "Post URL is missing.")
        try:
            response = httpx.get(post.url, timeout=30.0, headers={"User-Agent": "wordpress-audit/0.1.0"})
            response.raise_for_status()
        except httpx.HTTPError as exc:
            return empty_result(post, self.name, "request_failed", error=type(exc).__name__)
        patterns = [r"([0-9][0-9, .]*)\s+(?:views|visits|hits)", r"(?:views|visits|hits)\s*[:：]\s*([0-9][0-9, .]*)"]
        matches: list[int] = []
        for pattern in patterns:
            for match in re.finditer(pattern, response.text, flags=re.IGNORECASE):
                number = re.sub(r"[^0-9]", "", match.group(1))
                if number:
                    matches.append(int(number))
        if len(set(matches)) == 1:
            return ViewResult(post.post_id, post.url, post.title, self.name, "views", matches[0], "unknown-range", None, None, datetime.now(timezone.utc).isoformat(), "public_html", "success", notes="Parsed from public HTML; verify theme/plugin semantics.")
        if matches:
            return empty_result(post, self.name, "ambiguous", "Multiple possible public HTML view counts found.")
        return empty_result(post, self.name, "not_available", "No public HTML view marker found.")

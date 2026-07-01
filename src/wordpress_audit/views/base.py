from __future__ import annotations

from datetime import datetime, timezone
from typing import Protocol

from wordpress_audit.models import NormalizedPost, ViewResult


class ViewsProvider(Protocol):
    name: str

    def get_views(self, post: NormalizedPost) -> ViewResult:
        ...


def empty_result(post: NormalizedPost, provider: str, status: str, notes: str | None = None, error: str | None = None) -> ViewResult:
    return ViewResult(
        post_id=post.post_id,
        post_url=post.url,
        post_title=post.title,
        provider=provider,
        metric_name=None,
        metric_value=None,
        metric_scope="unknown-range",
        date_range_start=None,
        date_range_end=None,
        retrieved_at=datetime.now(timezone.utc).isoformat(),
        source_field=None,
        status=status,  # type: ignore[arg-type]
        error=error,
        notes=notes,
    )

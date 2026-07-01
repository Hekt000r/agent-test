from __future__ import annotations

from wordpress_audit.models import NormalizedPost, ViewResult
from .base import empty_result


class JetpackViewsProvider:
    name = "jetpack"
    def get_views(self, post: NormalizedPost) -> ViewResult:
        return empty_result(post, self.name, "unsupported", "Jetpack stats require WordPress.com OAuth/site configuration; adapter boundary is present but not auto-enabled.")

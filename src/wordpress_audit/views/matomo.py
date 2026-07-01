from __future__ import annotations

import os
from wordpress_audit.models import NormalizedPost, ViewResult
from .base import empty_result


class MatomoViewsProvider:
    name = "matomo"
    def get_views(self, post: NormalizedPost) -> ViewResult:
        required = ("MATOMO_BASE_URL", "MATOMO_SITE_ID", "MATOMO_TOKEN_AUTH")
        if not all(os.getenv(key) for key in required):
            return empty_result(post, self.name, "authentication_required", "Set MATOMO_BASE_URL, MATOMO_SITE_ID, and MATOMO_TOKEN_AUTH.")
        return empty_result(post, self.name, "unsupported", "Matomo adapter boundary is configured but URL metric retrieval is not implemented in this package build.")

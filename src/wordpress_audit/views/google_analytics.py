from __future__ import annotations

import os
from wordpress_audit.models import NormalizedPost, ViewResult
from .base import empty_result


class GoogleAnalyticsViewsProvider:
    name = "google-analytics"
    def get_views(self, post: NormalizedPost) -> ViewResult:
        if not os.getenv("GA_PROPERTY_ID") or not os.getenv("GOOGLE_APPLICATION_CREDENTIALS"):
            return empty_result(post, self.name, "authentication_required", "Set GA_PROPERTY_ID and GOOGLE_APPLICATION_CREDENTIALS. GA4 API implementation must map canonical URLs explicitly.")
        return empty_result(post, self.name, "unsupported", "GA4 adapter boundary is configured but API retrieval is not implemented in this package build.")

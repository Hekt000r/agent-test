from __future__ import annotations

import logging
from dataclasses import asdict
from pathlib import Path

from .checkpoints import load_checkpoint, save_checkpoint
from .io_utils import read_json, read_jsonl, write_json, write_jsonl
from .models import NormalizedPost, ViewResult
from .views import CustomEndpointViewsProvider, GoogleAnalyticsViewsProvider, HtmlScrapeViewsProvider, JetpackViewsProvider, MatomoViewsProvider, PostMetaViewsProvider
from .views.base import empty_result
from .views.discovery import discover_views

LOG = logging.getLogger(__name__)


def provider_for(strategy: str, base_url: str, output_dir: Path, posts: list[NormalizedPost]):
    if strategy == "auto":
        report = discover_views(base_url, output_dir, posts)
        strategy = report["selected_provider"]
    providers = {
        "post-meta": PostMetaViewsProvider(),
        "wordpress-rest-field": PostMetaViewsProvider(),
        "custom-endpoint": CustomEndpointViewsProvider(),
        "html-scrape": HtmlScrapeViewsProvider(),
        "jetpack": JetpackViewsProvider(),
        "google-analytics": GoogleAnalyticsViewsProvider(),
        "matomo": MatomoViewsProvider(),
    }
    return providers.get(strategy)


def fetch_views(base_url: str, output_dir: Path, strategy: str = "auto", refresh: bool = False) -> list[ViewResult]:
    match_rows = read_json(output_dir / "analysis" / "post_matches.json", default=[])
    normalized = {row["post_id"]: NormalizedPost(**row) for row in read_jsonl(output_dir / "processed" / "posts_normalized.jsonl")}
    target_posts = [normalized[row["post_id"]] for row in match_rows if row.get("classification") in {"confirmed_match", "possible_match"} and row.get("post_id") in normalized]
    prior_rows = read_json(output_dir / "views" / "post_views.json", default=[])
    prior_success = {row["post_id"]: row for row in prior_rows if row.get("status") == "success"}
    checkpoint = load_checkpoint(output_dir, "views")
    completed = set(checkpoint.get("completed_post_ids", [])) if not refresh else set()
    provider = provider_for(strategy, base_url, output_dir, target_posts)
    results: list[ViewResult] = []
    errors: list[dict] = []
    for idx, post in enumerate(target_posts, start=1):
        LOG.info("Retrieving views for post %s of %s", idx, len(target_posts))
        if not refresh and post.post_id in prior_success:
            results.append(ViewResult(**prior_success[post.post_id]))
            continue
        if not refresh and post.post_id in completed:
            continue
        if strategy == "none" or provider is None:
            result = empty_result(post, strategy, "not_available", "No views provider selected or discovered.")
        else:
            result = provider.get_views(post)
        results.append(result)
        completed.add(post.post_id)
        if result.status != "success":
            errors.append(asdict(result))
        save_checkpoint(output_dir, "views", {"complete": False, "completed_post_ids": sorted(completed), "provider": strategy})
    rows = [asdict(result) for result in results]
    write_jsonl(output_dir / "views" / "post_views.jsonl", rows)
    write_json(output_dir / "views" / "post_views.json", rows)
    write_jsonl(output_dir / "views" / "view_errors.jsonl", errors)
    save_checkpoint(output_dir, "views", {"complete": True, "completed_post_ids": sorted(completed), "provider": strategy})
    return results

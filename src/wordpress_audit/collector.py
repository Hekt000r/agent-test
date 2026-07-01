from __future__ import annotations

import logging
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from . import __version__
from .checkpoints import load_checkpoint, save_checkpoint
from .config import RuntimeConfig
from .io_utils import ensure_dirs, read_json, write_json, write_jsonl
from .wordpress_client import WordPressClient, header_int

LOG = logging.getLogger(__name__)


def collect_posts(config: RuntimeConfig) -> list[dict[str, Any]]:
    ensure_dirs(config.output_dir)
    raw_dir = config.output_dir / "raw"
    start = datetime.now(timezone.utc).isoformat()
    checkpoint = load_checkpoint(config.output_dir, "collection") if config.resume else {}
    completed_pages: set[int] = set(checkpoint.get("completed_pages", []))
    page_files: dict[str, str] = checkpoint.get("page_files", {})
    posts_by_id: dict[int, dict[str, Any]] = {}
    reported_total: int | None = checkpoint.get("reported_total")
    reported_pages: int | None = checkpoint.get("reported_pages")

    for file_name in page_files.values():
        for post in read_json(raw_dir / file_name, default=[]) or []:
            if isinstance(post, dict) and isinstance(post.get("id"), int):
                posts_by_id[post["id"]] = post

    client = WordPressClient(config.base_url, config.username, config.application_password, config.request_delay)
    page = 1
    endpoint = "/wp-json/wp/v2/posts"
    while True:
        if page in completed_pages:
            page += 1
            if reported_pages and page > reported_pages:
                break
            continue
        params = {"per_page": 100, "page": page, "_embed": 1}
        LOG.info("Collecting page %s%s", page, f" of {reported_pages}" if reported_pages else "")
        response = client.get(endpoint, params=params)
        if response.status_code == 400 and reported_pages and page > reported_pages:
            LOG.info("Reached page beyond reported total page count: %s", page)
            break
        response.raise_for_status()
        data = response.json()
        if not isinstance(data, list):
            raise RuntimeError("WordPress posts endpoint returned a non-list response")
        reported_total = header_int(response, "X-WP-Total") or reported_total
        reported_pages = header_int(response, "X-WP-TotalPages") or reported_pages
        page_file = f"posts_page_{page}.json"
        write_json(raw_dir / page_file, data)
        page_files[str(page)] = page_file
        completed_pages.add(page)
        for post in data:
            if isinstance(post, dict) and isinstance(post.get("id"), int):
                posts_by_id[post["id"]] = post
        save_checkpoint(config.output_dir, "collection", {
            "complete": False,
            "completed_pages": sorted(completed_pages),
            "page_files": page_files,
            "reported_total": reported_total,
            "reported_pages": reported_pages,
        })
        LOG.info("Collected %s unique posts", len(posts_by_id))
        if reported_pages and page >= reported_pages:
            break
        if not reported_pages and not data:
            break
        page += 1

    posts = [posts_by_id[key] for key in sorted(posts_by_id)]
    write_jsonl(raw_dir / "posts.jsonl", posts)
    write_json(raw_dir / "posts.json", posts)
    finish = datetime.now(timezone.utc).isoformat()
    metadata = {
        "base_url": config.base_url,
        "endpoint": endpoint,
        "collection_start_time": start,
        "collection_completion_time": finish,
        "total_api_requests": client.total_requests,
        "reported_wordpress_post_count": reported_total,
        "reported_wordpress_page_count": reported_pages,
        "actual_unique_posts_collected": len(posts),
        "failed_or_retried_requests": [asdict(event) for event in client.events if event.attempts > 1 or event.error],
        "authentication_mode": "application_password" if config.username and config.application_password else "none",
        "program_version": __version__,
    }
    write_json(raw_dir / "collection_metadata.json", metadata)
    save_checkpoint(config.output_dir, "collection", {
        "complete": True,
        "completed_pages": sorted(completed_pages),
        "page_files": page_files,
        "reported_total": reported_total,
        "reported_pages": reported_pages,
        "completed_at": finish,
    })
    return posts

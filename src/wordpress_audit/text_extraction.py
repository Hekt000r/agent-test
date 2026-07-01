from __future__ import annotations

import html
import re
from dataclasses import asdict
from typing import Any

from bs4 import BeautifulSoup

from .io_utils import read_json, write_jsonl
from .models import NormalizedPost


def html_to_text(value: str | None) -> str:
    if not value:
        return ""
    soup = BeautifulSoup(value, "html.parser")
    for tag in soup(["script", "style"]):
        tag.decompose()
    for block in soup.find_all(["p", "div", "br", "li", "h1", "h2", "h3", "h4"]):
        block.append("\n")
    text = soup.get_text(" ")
    text = html.unescape(text)
    text = re.sub(r"[ \t\r\f\v]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n\n", text)
    return text.strip()


def nested_rendered(post: dict[str, Any], key: str) -> str:
    value = post.get(key)
    if isinstance(value, dict):
        rendered = value.get("rendered")
        return rendered if isinstance(rendered, str) else ""
    return value if isinstance(value, str) else ""


def normalize_post(post: dict[str, Any]) -> NormalizedPost:
    title = html_to_text(nested_rendered(post, "title"))
    content = html_to_text(nested_rendered(post, "content"))
    excerpt = html_to_text(nested_rendered(post, "excerpt"))
    metadata_text = html_to_text(str(post.get("meta", ""))) if post.get("meta") else ""
    searchable = "\n\n".join(part for part in (title, content, excerpt, metadata_text) if part)
    return NormalizedPost(
        post_id=int(post["id"]),
        url=str(post.get("link") or ""),
        title=title,
        content_text=content,
        excerpt_text=excerpt,
        searchable_text=searchable,
        publication_date=post.get("date"),
        modified_date=post.get("modified"),
        language=post.get("lang") if isinstance(post.get("lang"), str) else None,
        raw=post,
    )


def normalize_posts(output_dir) -> list[NormalizedPost]:
    posts = read_json(output_dir / "raw" / "posts.json", default=[])
    normalized = [normalize_post(post) for post in posts]
    write_jsonl(output_dir / "processed" / "posts_normalized.jsonl", (asdict(post) for post in normalized))
    return normalized

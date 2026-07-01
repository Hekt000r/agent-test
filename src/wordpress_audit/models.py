from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

Classification = Literal["confirmed_match", "possible_match", "not_matched"]
ViewStatus = Literal[
    "success",
    "not_available",
    "authentication_required",
    "ambiguous",
    "unresolved_url",
    "request_failed",
    "unsupported",
]


@dataclass(slots=True)
class NormalizedPost:
    post_id: int
    url: str
    title: str
    content_text: str
    excerpt_text: str
    searchable_text: str
    publication_date: str | None
    modified_date: str | None
    language: str | None = None
    raw: dict[str, Any] = field(default_factory=dict)


@dataclass(slots=True)
class MatchEvidence:
    post_id: int
    post_url: str
    post_title: str
    publication_date: str | None
    canonical_entity: str
    alias: str
    match_type: str
    source_field: str
    occurrences: int
    snippets: list[str]
    confidence: float
    review_status: str


@dataclass(slots=True)
class PostMatch:
    post_id: int
    post_url: str
    post_title: str
    publication_date: str | None
    classification: Classification
    evidence: list[MatchEvidence]
    notes: list[str] = field(default_factory=list)


@dataclass(slots=True)
class ViewResult:
    post_id: int
    post_url: str
    post_title: str
    provider: str
    metric_name: str | None
    metric_value: int | float | None
    metric_scope: str
    date_range_start: str | None
    date_range_end: str | None
    retrieved_at: str
    source_field: str | None
    status: ViewStatus
    error: str | None = None
    notes: str | None = None

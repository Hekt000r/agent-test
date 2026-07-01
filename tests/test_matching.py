from __future__ import annotations

from dataclasses import asdict

from wordpress_audit.io_utils import read_json, write_jsonl
from wordpress_audit.matcher import match_posts
from wordpress_audit.models import NormalizedPost


def write_posts(tmp_path, posts):
    write_jsonl(tmp_path / "processed" / "posts_normalized.jsonl", (asdict(p) for p in posts))


def test_unicode_and_hyphen_variants_match(tmp_path):
    write_posts(tmp_path, [NormalizedPost(1, "u", "Mediat për BE-në", "Projekt Media-4-EU nga Eurothink", "", "Mediat për BE-në Projekt Media-4-EU", "2024", "2024")])
    matches = match_posts(tmp_path, None)
    assert matches[0].classification == "confirmed_match"
    assert any(e.match_type in {"exact", "normalized"} for e in matches[0].evidence)


def test_false_positive_prevention_for_short_alias(tmp_path):
    cfg = tmp_path / "partners.json"
    cfg.write_text('{"project_terms": ["EU"], "partners": []}', encoding="utf-8")
    write_posts(tmp_path, [NormalizedPost(1, "u", "", "neutral", "", "neutral", "2024", "2024")])
    assert match_posts(tmp_path, cfg) == []


def test_partner_alias_and_broad_partner_needs_review(tmp_path):
    cfg = tmp_path / "partners.json"
    cfg.write_text('{"project_terms": [], "partners": [{"canonical_name": "ALDA", "aliases": ["ALDA"], "broad": true}]}', encoding="utf-8")
    write_posts(tmp_path, [NormalizedPost(1, "u", "ALDA", "", "", "ALDA", "2024", "2024")])
    matches = match_posts(tmp_path, cfg)
    assert matches[0].classification == "possible_match"
    assert matches[0].evidence[0].review_status == "needs_review"


def test_fuzzy_matches_require_review(tmp_path):
    cfg = tmp_path / "partners.json"
    cfg.write_text('{"project_terms": ["Eurothink"], "partners": []}', encoding="utf-8")
    write_posts(tmp_path, [NormalizedPost(1, "u", "", "Eurothnik", "", "Eurothnik", "2024", "2024")])
    matches = match_posts(tmp_path, cfg)
    assert matches[0].classification == "possible_match"
    assert matches[0].evidence[0].match_type == "fuzzy"

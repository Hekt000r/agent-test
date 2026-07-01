from __future__ import annotations

from wordpress_audit.io_utils import read_json, write_json
from wordpress_audit.reports import generate_reports
from wordpress_audit.views_runner import fetch_views


def test_missing_view_data_recorded(tmp_path):
    write_json(tmp_path / "analysis" / "post_matches.json", [{"post_id": 1, "classification": "confirmed_match"}])
    write_json(tmp_path / "processed" / "posts_normalized.jsonl", [])
    # Use proper jsonl because fetch_views reads jsonl.
    (tmp_path / "processed" / "posts_normalized.jsonl").write_text('{"post_id":1,"url":"u","title":"t","content_text":"","excerpt_text":"","searchable_text":"","publication_date":"2024","modified_date":"2024","language":null,"raw":{}}\n', encoding="utf-8")
    results = fetch_views("https://example.com", tmp_path, "none", refresh=True)
    assert results[0].status == "not_available"


def test_report_groups_compatible_metrics(tmp_path):
    write_json(tmp_path / "raw" / "collection_metadata.json", {"actual_unique_posts_collected": 2, "reported_wordpress_post_count": 2})
    write_json(tmp_path / "analysis" / "match_summary.json", {"confirmed_matches": 2, "possible_matches": 0})
    write_json(tmp_path / "analysis" / "post_matches.json", [{"post_id": 1, "post_title": "A", "post_url": "u1", "classification": "confirmed_match", "evidence": [], "notes": []}, {"post_id": 2, "post_title": "B", "post_url": "u2", "classification": "confirmed_match", "evidence": [], "notes": []}])
    write_json(tmp_path / "views" / "post_views.json", [{"post_id": 1, "provider": "post-meta", "metric_name": "views", "metric_value": 5, "metric_scope": "all-time", "status": "success"}, {"post_id": 2, "provider": "ga", "metric_name": "sessions", "metric_value": 7, "metric_scope": "custom-date-range", "status": "success"}])
    generate_reports(tmp_path)
    text = (tmp_path / "reports" / "summary.md").read_text(encoding="utf-8")
    assert "post-meta / views / all-time: 5" in text
    assert "ga / sessions / custom-date-range: 7" in text

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path
from typing import Any

from .io_utils import read_json, write_json


def _join(values: list[str]) -> str:
    return "; ".join(sorted(set(v for v in values if v)))


def generate_reports(output_dir: Path) -> None:
    matches = read_json(output_dir / "analysis" / "post_matches.json", default=[])
    views = {row["post_id"]: row for row in read_json(output_dir / "views" / "post_views.json", default=[])}
    metadata = read_json(output_dir / "raw" / "collection_metadata.json", default={})
    summary = read_json(output_dir / "analysis" / "match_summary.json", default={})
    report_dir = output_dir / "reports"
    report_dir.mkdir(parents=True, exist_ok=True)
    rows: list[dict[str, Any]] = []
    for item in matches:
        evidence = item.get("evidence", [])
        view = views.get(item["post_id"], {})
        rows.append({
            "post_id": item["post_id"],
            "publication_date": item.get("publication_date"),
            "title": item.get("post_title"),
            "URL": item.get("post_url"),
            "classification": item.get("classification"),
            "matched_entities": _join([e.get("canonical_entity", "") for e in evidence]),
            "matched_terms": _join([e.get("alias", "") for e in evidence]),
            "match_fields": _join([e.get("source_field", "") for e in evidence]),
            "match_confidence": max([e.get("confidence", 0) for e in evidence] or [0]),
            "views": view.get("metric_value"),
            "metric_name": view.get("metric_name"),
            "metric_scope": view.get("metric_scope"),
            "views_provider": view.get("provider"),
            "views_status": view.get("status", "not_available"),
            "views_date_start": view.get("date_range_start"),
            "views_date_end": view.get("date_range_end"),
            "notes": _join(item.get("notes", []) + ([view.get("notes")] if view.get("notes") else [])),
        })
    write_json(report_dir / "media4eu_posts.json", rows)
    with (report_dir / "media4eu_posts.csv").open("w", encoding="utf-8", newline="") as fh:
        fieldnames = list(rows[0].keys()) if rows else ["post_id", "publication_date", "title", "URL", "classification", "matched_entities", "matched_terms", "match_fields", "match_confidence", "views", "metric_name", "metric_scope", "views_provider", "views_status", "views_date_start", "views_date_end", "notes"]
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    groups: dict[tuple[str, str, str], float] = defaultdict(float)
    counts: dict[tuple[str, str, str], int] = defaultdict(int)
    for row in rows:
        if row["views_status"] == "success" and isinstance(row["views"], (int, float)):
            key = (str(row["views_provider"]), str(row["metric_name"]), str(row["metric_scope"] or "unknown-range"))
            groups[key] += row["views"]
            counts[key] += 1
    lines = ["# Media 4 EU / Eurothink WordPress Audit", "", f"Total posts discovered: {metadata.get('reported_wordpress_post_count')}", f"Total posts successfully collected: {metadata.get('actual_unique_posts_collected')}", f"Total confirmed matches: {summary.get('confirmed_matches', 0)}", f"Total possible matches: {summary.get('possible_matches', 0)}", f"Matching posts with view data: {sum(1 for r in rows if r['views_status'] == 'success')}", f"Matching posts without view data: {sum(1 for r in rows if r['views_status'] != 'success')}", ""]
    lines.append("## Compatible View Totals")
    if groups:
        for (provider, metric, scope), total in groups.items():
            lines.append(f"- {provider} / {metric} / {scope}: {total:g} across {counts[(provider, metric, scope)]} posts")
    else:
        lines.append("- No compatible successful view metrics available to sum.")
    lines.extend(["", "## Per-Post Results"])
    for row in rows:
        lines.append(f"- {row['post_id']} | {row['classification']} | {row['title']} | views={row['views']} status={row['views_status']} provider={row['views_provider']} | {row['URL']}")
    lines.extend(["", "## Provider And Metric Definitions", "View values are reported exactly as returned by the selected provider. Totals are grouped by provider, metric name, and metric scope to avoid summing incompatible metrics.", "", "## Warnings", "WordPress core has no universal view counter endpoint. Missing or unresolved view values are not estimated."])
    (report_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (report_dir / "media4eu_posts.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

# WordPress Media 4 EU Audit

This CLI audits a WordPress site for posts related to the Media 4 EU / Media for EU / Eurothink project and then, only after matching is complete, attempts to retrieve view or visit statistics for matched posts.

## Install

Requires Python 3.11+.

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -e .[dev]
```

## Two-Phase Workflow

Phase 1 enumerates and persists WordPress posts from `/wp-json/wp/v2/posts` using `per_page=100`, pagination headers, retries, deduplication, and resume checkpoints.

Phase 2 reads the saved files, normalizes text, matches Media 4 EU / Eurothink / partner references, writes match evidence, then retrieves view statistics. View requests are not made during collection or matching.

## Example Commands

```bash
python -m wordpress_audit collect --base-url "https://example.com" --output-dir "./data" --resume
python -m wordpress_audit match --base-url "https://example.com" --output-dir "./data" --partners-file "./partners.example.json"
python -m wordpress_audit fetch-views --base-url "https://example.com" --output-dir "./data" --views-strategy auto
python -m wordpress_audit report --base-url "https://example.com" --output-dir "./data"
python -m wordpress_audit run-all --base-url "https://example.com" --output-dir "./data" --partners-file "./partners.example.json" --views-strategy auto --resume
```

`analyze` is a convenience command for matching plus view retrieval after collection already exists.

## Partner Configuration

Use JSON or YAML. YAML requires installing `.[yaml]`.

```json
{
  "project_terms": ["Media 4 EU", "Media4EU", "Media for EU", "Mediat për BE-në", "Eurothink"],
  "partners": [
    {"canonical_name": "Example Partner", "aliases": ["Example Partner", "Translated Partner Name"], "broad": false}
  ]
}
```

The included `partners.example.json` contains placeholders and names from the provided project description: BIRC, Eurothink, and ALDA. Mark broad names with `"broad": true` so matches require review.

## WordPress Authentication

If the REST API requires authentication, create a WordPress Application Password in the user profile and pass:

```bash
--username "user" --application-password "xxxx xxxx xxxx xxxx"
```

You may also set `WORDPRESS_USERNAME` and `WORDPRESS_APPLICATION_PASSWORD` in the environment or `.env`. Credentials are not written to reports or checkpoints.

## View Counts

WordPress core does not universally expose post views. This program never invents or estimates them. Supported strategies are:

- `auto`: inspect `/wp-json/`, namespaces, post fields/meta, and common view-like fields.
- `post-meta` / `wordpress-rest-field`: read one unambiguous numeric field such as `post_views_count` from saved post JSON.
- `custom-endpoint`: call `CUSTOM_VIEWS_ENDPOINT` with `{post_id}` or `{url}` placeholders.
- `html-scrape`: conservatively parse public HTML markers such as `123 views`.
- `jetpack`, `google-analytics`, `matomo`: adapter boundaries that report required configuration or unsupported status unless implemented for a specific site.
- `none`: record view data as unavailable.

Analytics environment variables recognized by adapter boundaries include `GA_PROPERTY_ID`, `GOOGLE_APPLICATION_CREDENTIALS`, `MATOMO_BASE_URL`, `MATOMO_SITE_ID`, `MATOMO_TOKEN_AUTH`, and `CUSTOM_VIEWS_ENDPOINT`.

## Outputs

- `data/raw/posts.jsonl`, `data/raw/posts.json`: unmodified WordPress post API responses.
- `data/raw/collection_metadata.json`: collection timing, request counts, reported totals, retries, auth mode, and version.
- `data/processed/posts_normalized.jsonl`: plain-text title/content/excerpt/search text.
- `data/analysis/post_matches.jsonl`, `post_matches.json`, `match_summary.json`: auditable evidence and classification.
- `data/views/views_discovery.json`: auto-discovery decisions.
- `data/views/post_views.jsonl`, `post_views.json`, `view_errors.jsonl`: per-post metric results and failures.
- `data/reports/media4eu_posts.csv`, `media4eu_posts.json`, `media4eu_posts.md`, `summary.md`: final reports.

## Resume And Refresh

Collection uses `data/state/collection_checkpoint.json` and skips completed pages with `--resume`. View retrieval uses `data/state/views_checkpoint.json` and does not repeat successful results unless `--refresh-views` is passed.

## Matching

Matching is Unicode-aware and checks title, content, excerpt, and structured metadata. It supports exact phrase, `casefold()` case-insensitive, punctuation/hyphen/whitespace-tolerant matching, and conservative fuzzy evidence. Fuzzy and broad-partner matches are marked `needs_review` and become `possible_match` unless supported by stronger evidence.

## Troubleshooting

- `400` after the last page: handled when pagination headers identify total pages.
- Rate limits or temporary failures: bounded retries with exponential backoff and jitter are used.
- No view data: expected on many WordPress sites unless a statistics plugin exposes a verified field or analytics credentials are configured.
- Authentication required: use an Application Password; do not put secrets in command history if your shell records it.

## Privacy

The tool stores public WordPress post data and derived snippets. It does not log full post bodies by default, does not bypass access controls, and does not scrape protected analytics dashboards.

from __future__ import annotations

import difflib
import json
import re
from dataclasses import asdict
from pathlib import Path
from typing import Any

from .checkpoints import save_checkpoint
from .io_utils import read_jsonl, write_json, write_jsonl
from .models import MatchEvidence, NormalizedPost, PostMatch


def load_terms(path: Path | None) -> dict[str, Any]:
    if path is None:
        path = Path("partners.example.json")
    text = path.read_text(encoding="utf-8")
    if path.suffix.lower() in {".yaml", ".yml"}:
        try:
            import yaml  # type: ignore
        except ImportError as exc:
            raise RuntimeError("YAML partner files require the PyYAML extra") from exc
        return yaml.safe_load(text)
    return json.loads(text)


def loose_pattern(term: str) -> re.Pattern[str]:
    chunks = [re.escape(part) for part in re.findall(r"\w+", term, flags=re.UNICODE)]
    if not chunks:
        return re.compile(r"a^")
    sep = r"[\s\-_/.,:;–—'’\"]*"
    return re.compile(r"(?<!\w)" + sep.join(chunks) + r"(?!\w)", re.IGNORECASE | re.UNICODE)


def context_snippets(text: str, pattern: re.Pattern[str], limit: int = 3) -> list[str]:
    snippets: list[str] = []
    for match in pattern.finditer(text):
        start = max(0, match.start() - 55)
        end = min(len(text), match.end() + 55)
        snippet = re.sub(r"\s+", " ", text[start:end]).strip()
        if snippet not in snippets:
            snippets.append(snippet)
        if len(snippets) >= limit:
            break
    return snippets


def exact_count(text: str, term: str) -> int:
    return len(re.findall(r"(?<!\w)" + re.escape(term) + r"(?!\w)", text, flags=re.UNICODE))


def fuzzy_possible(text: str, term: str) -> bool:
    if len(term) < 8:
        return False
    words = re.findall(r"[\w\-]{4,}", text, flags=re.UNICODE)
    return any(difflib.SequenceMatcher(None, word.casefold(), term.casefold()).ratio() >= 0.86 for word in words)


def _rows_to_posts(rows: list[dict[str, Any]]) -> list[NormalizedPost]:
    return [NormalizedPost(**row) for row in rows]


def match_posts(output_dir: Path, partners_file: Path | None = None) -> list[PostMatch]:
    rows = read_jsonl(output_dir / "processed" / "posts_normalized.jsonl")
    posts = _rows_to_posts(rows)
    config = load_terms(partners_file)
    entities: list[tuple[str, str, str, bool]] = []
    for term in config.get("project_terms", []):
        entities.append((str(term), str(term), "project", False))
    for partner in config.get("partners", []):
        canonical = str(partner.get("canonical_name", ""))
        broad = bool(partner.get("broad", False))
        for alias in partner.get("aliases", []) or []:
            entities.append((canonical, str(alias), "partner", broad))

    results: list[PostMatch] = []
    for post in posts:
        fields = {"title": post.title, "content": post.content_text, "excerpt": post.excerpt_text, "metadata": str(post.raw.get("meta", ""))}
        evidence: list[MatchEvidence] = []
        for canonical, alias, kind, broad in entities:
            for field, text in fields.items():
                if not text or len(alias) < 3:
                    continue
                exact = exact_count(text, alias)
                pattern = loose_pattern(alias)
                loose_matches = list(pattern.finditer(text))
                count = max(exact, len(loose_matches))
                if count:
                    match_type = "exact" if exact else "normalized"
                    confidence = 0.98 if kind == "project" else (0.82 if broad else 0.9)
                    review = "needs_review" if broad else "accepted"
                    evidence.append(MatchEvidence(post.post_id, post.url, post.title, post.publication_date, canonical, alias, match_type, field, count, context_snippets(text, pattern), confidence, review))
                elif fuzzy_possible(text, alias):
                    evidence.append(MatchEvidence(post.post_id, post.url, post.title, post.publication_date, canonical, alias, "fuzzy", field, 1, [], 0.55, "needs_review"))
        confirmed = [e for e in evidence if e.review_status == "accepted" and e.confidence >= 0.85]
        possible = [e for e in evidence if e.review_status == "needs_review"]
        if confirmed:
            classification = "confirmed_match"
        elif possible:
            classification = "possible_match"
        else:
            classification = "not_matched"
        if classification != "not_matched":
            notes = []
            if possible:
                notes.append("Includes broad or fuzzy evidence requiring human review.")
            results.append(PostMatch(post.post_id, post.url, post.title, post.publication_date, classification, evidence, notes))

    write_jsonl(output_dir / "analysis" / "post_matches.jsonl", (asdict(item) for item in results))
    write_json(output_dir / "analysis" / "post_matches.json", [asdict(item) for item in results])
    summary = {
        "total_posts_normalized": len(posts),
        "confirmed_matches": sum(1 for item in results if item.classification == "confirmed_match"),
        "possible_matches": sum(1 for item in results if item.classification == "possible_match"),
        "matched_posts": len(results),
    }
    write_json(output_dir / "analysis" / "match_summary.json", summary)
    save_checkpoint(output_dir, "analysis", {"complete": True, **summary})
    return results

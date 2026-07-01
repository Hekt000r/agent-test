from __future__ import annotations

import argparse
import logging
from pathlib import Path

from .collector import collect_posts
from .config import RuntimeConfig, load_env
from .io_utils import ensure_dirs
from .logging_config import configure_logging
from .matcher import match_posts
from .reports import generate_reports
from .text_extraction import normalize_posts
from .views.discovery import discover_views
from .views_runner import fetch_views

LOG = logging.getLogger(__name__)


def add_common(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--base-url", required=True)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--partners-file", type=Path)
    parser.add_argument("--views-strategy", default="auto", choices=["auto", "post-meta", "wordpress-rest-field", "jetpack", "google-analytics", "matomo", "custom-endpoint", "html-scrape", "none"])
    parser.add_argument("--username")
    parser.add_argument("--application-password")
    parser.add_argument("--request-delay", type=float, default=0.0)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--verbose", action="store_true")
    parser.add_argument("--refresh-views", action="store_true")
    parser.add_argument("--views-start-date")
    parser.add_argument("--views-end-date")


def make_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m wordpress_audit")
    sub = parser.add_subparsers(dest="command", required=True)
    for name in ("collect", "match", "fetch-views", "report", "run-all", "discover-views", "analyze"):
        cmd = sub.add_parser(name)
        add_common(cmd)
    return parser


def config_from_args(args: argparse.Namespace) -> RuntimeConfig:
    return RuntimeConfig(
        base_url=args.base_url,
        output_dir=args.output_dir,
        partners_file=args.partners_file,
        views_strategy=args.views_strategy,
        username=args.username,
        application_password=args.application_password,
        request_delay=args.request_delay,
        resume=args.resume,
        verbose=args.verbose,
        refresh_views=args.refresh_views,
        views_start_date=args.views_start_date,
        views_end_date=args.views_end_date,
    )


def main(argv: list[str] | None = None) -> int:
    load_env()
    parser = make_parser()
    args = parser.parse_args(argv)
    configure_logging(args.verbose)
    try:
        config = config_from_args(args)
        ensure_dirs(config.output_dir)
        if args.command == "collect":
            LOG.info("Phase 1: Enumerate and collect posts")
            collect_posts(config)
            normalize_posts(config.output_dir)
        elif args.command in {"match", "analyze"}:
            if args.command == "analyze":
                LOG.info("Phase 2: Identify relevant posts and retrieve their visit statistics")
            normalize_posts(config.output_dir)
            matches = match_posts(config.output_dir, config.partners_file)
            LOG.info("Found %s confirmed and %s possible matches", sum(1 for m in matches if m.classification == "confirmed_match"), sum(1 for m in matches if m.classification == "possible_match"))
            if args.command == "analyze":
                fetch_views(config.base_url, config.output_dir, config.views_strategy, config.refresh_views)
        elif args.command == "discover-views":
            discover_views(config.base_url, config.output_dir)
        elif args.command == "fetch-views":
            fetch_views(config.base_url, config.output_dir, config.views_strategy, config.refresh_views)
        elif args.command == "report":
            generate_reports(config.output_dir)
        elif args.command == "run-all":
            LOG.info("Phase 1: Enumerate and collect posts")
            collect_posts(config)
            normalize_posts(config.output_dir)
            LOG.info("Phase 2: Identify relevant posts and retrieve their visit statistics")
            matches = match_posts(config.output_dir, config.partners_file)
            LOG.info("Found %s confirmed and %s possible matches", sum(1 for m in matches if m.classification == "confirmed_match"), sum(1 for m in matches if m.classification == "possible_match"))
            fetch_views(config.base_url, config.output_dir, config.views_strategy, config.refresh_views)
            generate_reports(config.output_dir)
        return 0
    except Exception as exc:
        LOG.error("Fatal failure: %s", exc)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

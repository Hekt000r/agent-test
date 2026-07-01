from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


def load_env(path: Path = Path(".env")) -> None:
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def normalize_base_url(url: str) -> str:
    parsed = urlparse(url)
    if not parsed.scheme or not parsed.netloc:
        raise ValueError("--base-url must include scheme and host, e.g. https://example.com")
    return url.rstrip("/")


@dataclass(slots=True)
class RuntimeConfig:
    base_url: str
    output_dir: Path
    partners_file: Path | None = None
    views_strategy: str = "auto"
    username: str | None = None
    application_password: str | None = None
    request_delay: float = 0.0
    resume: bool = False
    verbose: bool = False
    refresh_views: bool = False
    views_start_date: str | None = None
    views_end_date: str | None = None

    def __post_init__(self) -> None:
        self.base_url = normalize_base_url(self.base_url)
        self.output_dir = Path(self.output_dir)
        self.username = self.username or os.getenv("WORDPRESS_USERNAME")
        self.application_password = self.application_password or os.getenv("WORDPRESS_APPLICATION_PASSWORD")

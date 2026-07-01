from __future__ import annotations

from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse, unquote


def normalize_url(url: str) -> str:
    parsed = urlparse(url.strip())
    scheme = parsed.scheme.lower() or "https"
    host = parsed.netloc.lower()
    if host.startswith("www."):
        host = host[4:]
    path = unquote(parsed.path or "/")
    if path != "/":
        path = path.rstrip("/")
    query_items = [(k, v) for k, v in parse_qsl(parsed.query, keep_blank_values=True) if not k.lower().startswith("utm_")]
    return urlunparse((scheme, host, path, "", urlencode(query_items), ""))

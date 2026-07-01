from wordpress_audit.url_normalization import normalize_url


def test_url_normalization_conservative_variants():
    assert normalize_url("HTTPS://www.Example.com/a%20b/?utm_source=x&ok=1") == "https://example.com/a b?ok=1"

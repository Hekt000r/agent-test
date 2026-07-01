from wordpress_audit.text_extraction import html_to_text


def test_html_to_text_removes_scripts_preserves_unicode():
    text = html_to_text("<p>Mediat për BE-në&nbsp;</p><script>x()</script><style>.a{}</style><p>Eurothink</p>")
    assert "x()" not in text
    assert "Mediat për BE-në" in text
    assert "Eurothink" in text

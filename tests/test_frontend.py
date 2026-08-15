"""Frontend regression guards (static analysis — no browser needed).

Protects against the bare-id selector bug where wireDropzone passed ids like
"resume" to the $() helper, which expects "#resume" CSS selectors — that
returned null, crashed the script, and killed the Generate button.
"""
import re
from pathlib import Path

STATIC = Path(__file__).resolve().parent.parent / "app" / "static"


def _read(name: str) -> str:
    return (STATIC / name).read_text(encoding="utf-8")


def test_wireDropzone_resolves_bare_ids_via_getElementById():
    js = _read("app.js")
    assert "document.getElementById(inputId)" in js
    assert "document.getElementById(dropId)" in js
    assert "document.getElementById(titleId)" in js


def test_no_bare_id_helper_calls_remain():
    js = _read("app.js")
    for bad in ("$(inputId)", "$(dropId)", "$(titleId)", '$("resume"', '$("jd-file"'):
        assert bad not in js, f"bare-id $() call found in app.js: {bad}"


def test_index_has_all_upload_ids():
    html = _read("index.html")
    for needle in (
        'id="resume"',
        'id="resume-drop"',
        'id="resume-title"',
        'id="jd-file"',
        'id="jd-drop"',
        'id="jd-title"',
        'for="resume"',
        'for="jd-file"',
    ):
        assert needle in html, f"missing from index.html: {needle}"


def test_cache_bust_versions_match():
    html = _read("index.html")
    js_ver = re.search(r"/static/app\.js\?v=(\d+)", html)
    css_ver = re.search(r"/static/style\.css\?v=(\d+)", html)
    assert js_ver and css_ver, "versioned asset URLs missing"
    assert js_ver.group(1) == css_ver.group(1)

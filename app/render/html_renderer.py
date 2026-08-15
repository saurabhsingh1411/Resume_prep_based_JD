"""Render structured resume sections to a clean, ATS-safe HTML document."""
import html
from typing import Any

from .css import RESUME_CSS


def _esc(value: Any) -> str:
    return html.escape(str(value or ""), quote=False)


def sections_to_text(sections: dict) -> str:
    """Plain-text view of the resume, used for keyword coverage checks."""
    parts: list[str] = []

    contact = sections.get("contact") or {}
    if any(str(v).strip() for v in contact.values()):
        parts.append(" ".join(str(v) for v in contact.values() if str(v).strip()))

    if sections.get("summary"):
        parts.append(str(sections["summary"]))
    if sections.get("skills"):
        parts.append(str(sections["skills"]))

    for exp in sections.get("experience", []) or []:
        parts.append(" ".join(str(exp.get(k, "")) for k in ("title", "company", "dates")))
        parts.extend(str(b) for b in exp.get("bullets", []) or [] if str(b).strip())

    if sections.get("education"):
        parts.append(str(sections["education"]))
    if sections.get("certifications"):
        parts.append(str(sections["certifications"]))

    for proj in sections.get("projects", []) or []:
        parts.append(" ".join(str(proj.get(k, "")) for k in ("name", "role")))
        parts.extend(str(b) for b in proj.get("bullets", []) or [] if str(b).strip())

    return "\n".join(parts)


def render_html(sections: dict) -> str:
    contact = sections.get("contact") or {}
    contact_line = " · ".join(
        filter(None, [_esc(contact.get("name")), _esc(contact.get("phone")),
                      _esc(contact.get("email")), _esc(contact.get("location")),
                      _esc(contact.get("links"))])
    )

    def section(title: str, body: str) -> str:
        return f'<section class="rv-section"><h2>{title}</h2>{body}</section>' if body else ""

    def para(value: Any) -> str:
        return f"<p>{_esc(value)}</p>" if str(value or "").strip() else ""

    exp_html = ""
    for exp in sections.get("experience", []) or []:
        head = " – ".join(filter(None, [_esc(exp.get("title")), _esc(exp.get("company"))]))
        dates = _esc(exp.get("dates"))
        bullets = [b for b in exp.get("bullets", []) or [] if str(b).strip()]
        if not head and not bullets:
            continue
        right = f'<span class="rv-right">{dates}</span>' if dates else ""
        ul = "<ul>" + "".join(f"<li>{_esc(b)}</li>" for b in bullets) + "</ul>" if bullets else ""
        exp_html += (
            f'<div class="rv-exp"><div class="rv-exp-head">{head}{right}</div>{ul}</div>'
        )

    proj_html = ""
    for proj in sections.get("projects", []) or []:
        head = " – ".join(filter(None, [_esc(proj.get("name")), _esc(proj.get("role"))]))
        bullets = [b for b in proj.get("bullets", []) or [] if str(b).strip()]
        if not head and not bullets:
            continue
        ul = "<ul>" + "".join(f"<li>{_esc(b)}</li>" for b in bullets) + "</ul>" if bullets else ""
        proj_html += f'<div class="rv-exp"><div class="rv-exp-head">{head}</div>{ul}</div>'

    body = "".join(
        [
            f'<header class="rv-head"><h1>{_esc(contact.get("name"))}</h1>'
            f'<div class="rv-contact">{contact_line}</div></header>',
            section("Summary", para(sections.get("summary"))),
            section("Skills", para(sections.get("skills"))),
            section("Experience", exp_html),
            section("Projects", proj_html),
            section("Education", para(sections.get("education"))),
            section("Certifications", para(sections.get("certifications"))),
        ]
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_esc(contact.get('name') or 'Resume')}</title>
<style>{RESUME_CSS}</style>
</head>
<body>
<main class="resume">
{body}
</main>
</body>
</html>"""

"""Render structured resume sections to Markdown."""
from typing import Any


def _clean(value: Any) -> str:
    return str(value or "").strip()


def render_markdown(sections: dict) -> str:
    lines: list[str] = []
    contact = sections.get("contact") or {}

    name = _clean(contact.get("name"))
    if name:
        lines.append(f"# {name}")
    contact_line = " · ".join(
        filter(None, [_clean(contact.get(k)) for k in ("phone", "email", "location", "links")])
    )
    if contact_line:
        lines.append(contact_line)
    lines.append("")

    def add(title: str, value: str) -> None:
        if value:
            lines.extend([f"## {title}", "", value, ""])

    add("Summary", _clean(sections.get("summary")))
    add("Skills", _clean(sections.get("skills")))

    for exp in sections.get("experience", []) or []:
        head = " – ".join(filter(None, [_clean(exp.get("title")),
                                        _clean(exp.get("company")), _clean(exp.get("dates"))]))
        if head:
            lines.append(f"## {head}")
        for b in exp.get("bullets", []) or []:
            if _clean(b):
                lines.append(f"- {_clean(b)}")
        lines.append("")

    for proj in sections.get("projects", []) or []:
        head = " – ".join(filter(None, [_clean(proj.get("name")), _clean(proj.get("role"))]))
        if head:
            lines.append(f"## {head}")
        for b in proj.get("bullets", []) or []:
            if _clean(b):
                lines.append(f"- {_clean(b)}")
        lines.append("")

    add("Education", _clean(sections.get("education")))
    add("Certifications", _clean(sections.get("certifications")))

    return "\n".join(lines).strip() + "\n"

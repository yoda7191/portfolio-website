import bleach
import markdown
from slugify import slugify


def generate_slug(title: str) -> str:
    return slugify(title)


def render_markdown_safe(text: str | None) -> str:
    if not text:
        return ""

    raw_html = markdown.markdown(
        text,
        extensions=["fenced_code", "tables", "toc"],
    )

    allowed_tags = [
        "p",
        "br",
        "strong",
        "em",
        "ul",
        "ol",
        "li",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
        "code",
        "pre",
        "blockquote",
        "a",
        "img",
        "table",
        "thead",
        "tbody",
        "tr",
        "th",
        "td",
        "div",
        "span",  # Allow basic containers if needed by MD ext
    ]

    allowed_attrs = {
        "a": ["href", "title", "rel"],
        "img": ["src", "alt", "title"],
        "code": ["class"],
        "pre": ["class"],
        "*": ["id", "class"],  # Generic ID/Class for TOC etc
    }

    cleaned = bleach.clean(
        raw_html,
        tags=allowed_tags,
        attributes=allowed_attrs,
        protocols=["http", "https", "mailto"],
        strip=True,
    )

    return str(cleaned)

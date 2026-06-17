import json

ENTITIES = ["BlogPosting", "Person", "Organization", "WebPage", "ImageObject", "VideoObject", "AudioObject", "CategoryCode", "CategoryCodeSet", "DefinedTerm", "DefinedTermSet", "Comment", "WebSite", "SiteNavigationElement"]

PLURALS = {
    "BlogPosting": "blog-postings",
    "Person": "persons",
    "Organization": "organizations",
    "WebPage": "web-pages",
    "ImageObject": "image-objects",
    "VideoObject": "video-objects",
    "AudioObject": "audio-objects",
    "CategoryCode": "category-codes",
    "CategoryCodeSet": "category-code-sets",
    "DefinedTerm": "defined-terms",
    "DefinedTermSet": "defined-term-sets",
    "Comment": "comments",
    "WebSite": "web-sites",
    "SiteNavigationElement": "site-navigation-elements",
}

DISPLAY_KEYS = {
    "BlogPosting": ("headline", "alternativeHeadline",),
    "Person": ("name", "givenName", "familyName",),
    "Organization": ("name", "legalName",),
    "WebPage": ("headline",),
    "ImageObject": ("name", "caption", "contentUrl",),
    "VideoObject": ("name", "caption", "contentUrl",),
    "AudioObject": ("name", "contentUrl",),
    "CategoryCode": ("name", "codeValue",),
    "CategoryCodeSet": ("name",),
    "DefinedTerm": ("name", "termCode",),
    "DefinedTermSet": ("name",),
    "Comment": ("text",),
    "WebSite": ("name",),
    "SiteNavigationElement": ("name",),
}

_HTML_ESCAPE_MAP = str.maketrans({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"})


def plural_of(entity):
    return PLURALS.get(entity) or (entity.lower() + "s")


def escape_html(s):
    if s is None or s == "":
        return ""
    return str(s).translate(_HTML_ESCAPE_MAP)


def layout(title="CMS", body="", current_entity=None, flash=None):
    nav_items = []
    for e in ENTITIES:
        current = ' aria-current="page"' if e == current_entity else ""
        nav_items.append(f'<li><a href="/{PLURALS[e]}"{current}>{escape_html(e)}</a></li>')
    nav = "".join(nav_items)
    flash_el = f'<p role="status">{escape_html(flash)}</p>' if flash else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape_html(title)} — CMS</title>
<link rel="stylesheet" href="/style.css">
</head>
<body>
<header>
<nav aria-label="Primary">
<ul>{nav}</ul>
</nav>
</header>
<main>
<h1>{escape_html(title)}</h1>
{flash_el}
{body}
</main>
</body>
</html>
"""


def display_name(item, entity):
    if not item:
        return ""
    for k in DISPLAY_KEYS.get(entity, ("name", "headline")):
        v = item.get(k)
        if isinstance(v, str) and v:
            return v
    return item.get("id", "")


def error_page(status, message):
    return {
        "status": status,
        "html": layout(
            title="Not Found" if status == 404 else "Error",
            body=f'<p role="alert">{escape_html(message)}</p>',
        ),
    }


def _is_safe_href(value):
    # Only http(s), mailto and site-relative values may become clickable links.
    # A stored "javascript:" or "data:" URL is rendered as inert escaped text, so
    # a bad value in the data store cannot turn into stored XSS when a user clicks.
    if not isinstance(value, str):
        return False
    v = value.strip().lower()
    return v.startswith(("http://", "https://", "mailto:", "/"))


def _format_scalar(value, use):
    if use == "URL":
        if not _is_safe_href(value):
            return escape_html(value)
        v = escape_html(value)
        return f'<a href="{v}" rel="noopener noreferrer">{v}</a>'
    if use in ("DateTime", "Date", "Time"):
        v = escape_html(value)
        return f'<time datetime="{v}">{v}</time>'
    if use == "Boolean":
        return "Yes" if value else "No"
    return escape_html(str(value))


def format_value(value, prop):
    if value is None or value == "":
        return "<em>—</em>"
    if isinstance(value, list):
        if not value:
            return "<em>—</em>"
        single = {**prop, "cardinality": "one"}
        items = "".join(f"<li>{format_value(v, single)}</li>" for v in value)
        return f"<ul>{items}</ul>"
    if prop["kind"] == "Ref":
        target = prop["targets"][0]
        plural = PLURALS.get(target, target.lower() + "s")
        return f'<a href="/{plural}/{escape_html(value)}">{escape_html(target)}: {escape_html(value)}</a>'
    if prop["kind"] == "Embed":
        if prop.get("use") == "Language" and isinstance(value, dict):
            code = value.get("alternateName") or value.get("name") or ""
            return f'<span lang="{escape_html(code)}">{escape_html(code)}</span>'
        return f"<code>{escape_html(json.dumps(value, ensure_ascii=False))}</code>"
    if prop["kind"] == "Enum":
        return escape_html(str(value))
    return _format_scalar(value, prop.get("use"))

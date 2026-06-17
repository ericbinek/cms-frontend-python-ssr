import json
import os
import urllib.error
import urllib.parse
import urllib.request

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


def _base_url():
    return (os.environ.get("API_BASE_URL") or "http://localhost:3004").rstrip("/")


def plural_of(entity):
    if entity not in PLURALS:
        raise ValueError(f"Unknown entity for plural lookup: {entity}")
    return PLURALS[entity]


def _request(method, path):
    url = _base_url() + path
    req = urllib.request.Request(url, method=method, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read()
            return {"status": r.status, "body": json.loads(raw) if raw else None, "etag": r.headers.get("ETag")}
    except urllib.error.HTTPError as e:
        raw = e.read()
        return {"status": e.code, "body": json.loads(raw) if raw else None, "etag": e.headers.get("ETag")}
    except urllib.error.URLError as e:
        return {"status": 0, "body": {"message": f"ApiClient request failed: {e}"}, "etag": None}


def list(entity, query=None):
    query = {k: v for k, v in (query or {}).items() if v not in (None, "")}
    qs = urllib.parse.urlencode(query)
    path = "/" + plural_of(entity) + (("?" + qs) if qs else "")
    return _request("GET", path)


def get(entity, id):
    return _request("GET", "/" + plural_of(entity) + "/" + urllib.parse.quote(id, safe=""))

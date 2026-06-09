import json
import os
import urllib.error
import urllib.parse
import urllib.request

PLURALS = {
    "BlogPosting": "blog-postings",
    "Person": "persons",
    "WebPage": "web-pages",
    "ImageObject": "image-objects",
    "CategoryCode": "category-codes",
    "CategoryCodeSet": "category-code-sets",
    "DefinedTerm": "defined-terms",
    "DefinedTermSet": "defined-term-sets",
    "Comment": "comments",
    "WebSite": "web-sites",
}


def _base_url():
    return (os.environ.get("API_BASE_URL") or "http://localhost:3004").rstrip("/")


def plural_of(entity):
    if entity not in PLURALS:
        raise ValueError(f"Unknown entity for plural lookup: {entity}")
    return PLURALS[entity]


def _request(method, path, body=None, headers=None):
    url = _base_url() + path
    data = None
    final_headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        final_headers["Content-Type"] = "application/json"
    if headers:
        final_headers.update(headers)
    req = urllib.request.Request(url, data=data, method=method, headers=final_headers)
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


def create(entity, payload):
    return _request("POST", "/" + plural_of(entity), payload)


def update(entity, id, payload):
    return _request("PUT", "/" + plural_of(entity) + "/" + urllib.parse.quote(id, safe=""), payload)


def remove(entity, id):
    return _request("DELETE", "/" + plural_of(entity) + "/" + urllib.parse.quote(id, safe=""))

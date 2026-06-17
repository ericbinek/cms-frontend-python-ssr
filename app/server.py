import os
import re
import sys
import time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse

from app.views.layout import escape_html, layout

from app.views.blog_posting.list_view import render as blog_posting_list
from app.views.blog_posting.detail_view import render as blog_posting_detail
from app.views.person.list_view import render as person_list
from app.views.person.detail_view import render as person_detail
from app.views.organization.list_view import render as organization_list
from app.views.organization.detail_view import render as organization_detail
from app.views.web_page.list_view import render as web_page_list
from app.views.web_page.detail_view import render as web_page_detail
from app.views.image_object.list_view import render as image_object_list
from app.views.image_object.detail_view import render as image_object_detail
from app.views.video_object.list_view import render as video_object_list
from app.views.video_object.detail_view import render as video_object_detail
from app.views.audio_object.list_view import render as audio_object_list
from app.views.audio_object.detail_view import render as audio_object_detail
from app.views.category_code.list_view import render as category_code_list
from app.views.category_code.detail_view import render as category_code_detail
from app.views.category_code_set.list_view import render as category_code_set_list
from app.views.category_code_set.detail_view import render as category_code_set_detail
from app.views.defined_term.list_view import render as defined_term_list
from app.views.defined_term.detail_view import render as defined_term_detail
from app.views.defined_term_set.list_view import render as defined_term_set_list
from app.views.defined_term_set.detail_view import render as defined_term_set_detail
from app.views.comment.list_view import render as comment_list
from app.views.comment.detail_view import render as comment_detail
from app.views.web_site.list_view import render as web_site_list
from app.views.web_site.detail_view import render as web_site_detail
from app.views.site_navigation_element.list_view import render as site_navigation_element_list
from app.views.site_navigation_element.detail_view import render as site_navigation_element_detail

UUID_PATTERN = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)
PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"

ENTITY_ROUTES = [
    {"entity": "BlogPosting", "plural": "blog-postings", "list": blog_posting_list, "detail": blog_posting_detail},
    {"entity": "Person", "plural": "persons", "list": person_list, "detail": person_detail},
    {"entity": "Organization", "plural": "organizations", "list": organization_list, "detail": organization_detail},
    {"entity": "WebPage", "plural": "web-pages", "list": web_page_list, "detail": web_page_detail},
    {"entity": "ImageObject", "plural": "image-objects", "list": image_object_list, "detail": image_object_detail},
    {"entity": "VideoObject", "plural": "video-objects", "list": video_object_list, "detail": video_object_detail},
    {"entity": "AudioObject", "plural": "audio-objects", "list": audio_object_list, "detail": audio_object_detail},
    {"entity": "CategoryCode", "plural": "category-codes", "list": category_code_list, "detail": category_code_detail},
    {"entity": "CategoryCodeSet", "plural": "category-code-sets", "list": category_code_set_list, "detail": category_code_set_detail},
    {"entity": "DefinedTerm", "plural": "defined-terms", "list": defined_term_list, "detail": defined_term_detail},
    {"entity": "DefinedTermSet", "plural": "defined-term-sets", "list": defined_term_set_list, "detail": defined_term_set_detail},
    {"entity": "Comment", "plural": "comments", "list": comment_list, "detail": comment_detail},
    {"entity": "WebSite", "plural": "web-sites", "list": web_site_list, "detail": web_site_detail},
    {"entity": "SiteNavigationElement", "plural": "site-navigation-elements", "list": site_navigation_element_list, "detail": site_navigation_element_detail},
]

STATIC_TYPES = {
    ".css": "text/css; charset=utf-8",
    ".js": "application/javascript; charset=utf-8",
    ".svg": "image/svg+xml",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".ico": "image/x-icon",
}


def _index_page():
    items = "".join(f'<li><a href="/{r["plural"]}">{escape_html(r["entity"])}</a></li>' for r in ENTITY_ROUTES)
    return layout(title="CMS", body=f'<p>Schema.org-aligned CMS frontend.</p><ul>{items}</ul>')


def _send_html(handler, status, html):
    body = html.encode("utf-8")
    handler.send_response(status)
    handler.send_header("Content-Type", "text/html; charset=utf-8")
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "no-store")
    handler.send_header("X-Content-Type-Options", "nosniff")
    handler.send_header("X-Frame-Options", "DENY")
    handler.send_header("Referrer-Policy", "no-referrer")
    handler.end_headers()
    handler.wfile.write(body)


def _not_found(handler):
    _send_html(handler, 404, layout(title="Not Found", body='<p role="alert">Page not found.</p>'))


def _send_static(handler, rel_path):
    full = (PUBLIC_DIR / rel_path).resolve()
    try:
        full.relative_to(PUBLIC_DIR)
    except ValueError:
        _not_found(handler)
        return
    if not full.is_file():
        _not_found(handler)
        return
    ctype = STATIC_TYPES.get(full.suffix.lower(), "application/octet-stream")
    body = full.read_bytes()
    handler.send_response(200)
    handler.send_header("Content-Type", ctype)
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "public, max-age=300")
    handler.end_headers()
    handler.wfile.write(body)


def _match_entity_route(path):
    for r in ENTITY_ROUTES:
        base = "/" + r["plural"]
        if path == base:
            return r, "list", None
        if path.startswith(base + "/"):
            rest = path[len(base) + 1:]
            if "/" in rest:
                continue
            return r, "detail", rest
    return None


class FrontendHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self): self._dispatch()
    def do_HEAD(self): self._dispatch()
    def do_POST(self): self._not_allowed()
    def do_PUT(self): self._not_allowed()
    def do_DELETE(self): self._not_allowed()
    def do_OPTIONS(self): self._not_allowed()
    def log_message(self, format, *args): pass

    def _not_allowed(self):
        _not_found(self)

    def _dispatch(self):
        start = time.time()
        url = urlparse(self.path)
        path = url.path
        method = self.command
        try:
            if path == "/health":
                body = b'{"status":"ok"}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if path.startswith("/style.css"):
                _send_static(self, "style.css")
                return
            if path == "/":
                _send_html(self, 200, _index_page())
                return

            match = _match_entity_route(path)
            if match is None:
                _not_found(self)
                return
            route, kind, item_id = match

            if kind == "list":
                response = route["list"]({"url": self.path})
                _send_html(self, response.get("status", 200), response["html"])
                return
            if kind == "detail":
                if not UUID_PATTERN.match(item_id):
                    _send_html(self, 400, layout(title="Invalid ID", body='<p role="alert">ID must be a valid UUID.</p>'))
                    return
                response = route["detail"]({"id": item_id})
                _send_html(self, response.get("status", 200), response["html"])
                return

            _not_found(self)
        except Exception as e:
            print(f"[{method} {path}] {e}", file=sys.stderr)
            _send_html(self, 500, layout(title="Error", body='<p role="alert">Internal server error.</p>'))
        finally:
            ms = int((time.time() - start) * 1000)
            print(f"{method} {path} {ms}ms", file=sys.stderr)


def main():
    port = int(os.environ.get("PORT", "4004"))
    host = os.environ.get("HOST", "0.0.0.0")
    server = ThreadingHTTPServer((host, port), FrontendHandler)
    print(f"CMS frontend running at http://{host}:{port}", file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        print("Server closed.", file=sys.stderr)

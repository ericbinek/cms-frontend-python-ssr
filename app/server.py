import json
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
from app.views.blog_posting.create_view import render_form as blog_posting_create_form, handle_submit as blog_posting_create_submit
from app.views.blog_posting.edit_view import render_form as blog_posting_edit_form, handle_submit as blog_posting_edit_submit
from app.views.blog_posting.delete_view import render_form as blog_posting_delete_form, handle_submit as blog_posting_delete_submit
from app.views.person.list_view import render as person_list
from app.views.person.detail_view import render as person_detail
from app.views.person.create_view import render_form as person_create_form, handle_submit as person_create_submit
from app.views.person.edit_view import render_form as person_edit_form, handle_submit as person_edit_submit
from app.views.person.delete_view import render_form as person_delete_form, handle_submit as person_delete_submit
from app.views.web_page.list_view import render as web_page_list
from app.views.web_page.detail_view import render as web_page_detail
from app.views.web_page.create_view import render_form as web_page_create_form, handle_submit as web_page_create_submit
from app.views.web_page.edit_view import render_form as web_page_edit_form, handle_submit as web_page_edit_submit
from app.views.web_page.delete_view import render_form as web_page_delete_form, handle_submit as web_page_delete_submit
from app.views.image_object.list_view import render as image_object_list
from app.views.image_object.detail_view import render as image_object_detail
from app.views.image_object.create_view import render_form as image_object_create_form, handle_submit as image_object_create_submit
from app.views.image_object.edit_view import render_form as image_object_edit_form, handle_submit as image_object_edit_submit
from app.views.image_object.delete_view import render_form as image_object_delete_form, handle_submit as image_object_delete_submit
from app.views.category_code.list_view import render as category_code_list
from app.views.category_code.detail_view import render as category_code_detail
from app.views.category_code.create_view import render_form as category_code_create_form, handle_submit as category_code_create_submit
from app.views.category_code.edit_view import render_form as category_code_edit_form, handle_submit as category_code_edit_submit
from app.views.category_code.delete_view import render_form as category_code_delete_form, handle_submit as category_code_delete_submit
from app.views.category_code_set.list_view import render as category_code_set_list
from app.views.category_code_set.detail_view import render as category_code_set_detail
from app.views.category_code_set.create_view import render_form as category_code_set_create_form, handle_submit as category_code_set_create_submit
from app.views.category_code_set.edit_view import render_form as category_code_set_edit_form, handle_submit as category_code_set_edit_submit
from app.views.category_code_set.delete_view import render_form as category_code_set_delete_form, handle_submit as category_code_set_delete_submit
from app.views.defined_term.list_view import render as defined_term_list
from app.views.defined_term.detail_view import render as defined_term_detail
from app.views.defined_term.create_view import render_form as defined_term_create_form, handle_submit as defined_term_create_submit
from app.views.defined_term.edit_view import render_form as defined_term_edit_form, handle_submit as defined_term_edit_submit
from app.views.defined_term.delete_view import render_form as defined_term_delete_form, handle_submit as defined_term_delete_submit
from app.views.defined_term_set.list_view import render as defined_term_set_list
from app.views.defined_term_set.detail_view import render as defined_term_set_detail
from app.views.defined_term_set.create_view import render_form as defined_term_set_create_form, handle_submit as defined_term_set_create_submit
from app.views.defined_term_set.edit_view import render_form as defined_term_set_edit_form, handle_submit as defined_term_set_edit_submit
from app.views.defined_term_set.delete_view import render_form as defined_term_set_delete_form, handle_submit as defined_term_set_delete_submit
from app.views.comment.list_view import render as comment_list
from app.views.comment.detail_view import render as comment_detail
from app.views.comment.create_view import render_form as comment_create_form, handle_submit as comment_create_submit
from app.views.comment.edit_view import render_form as comment_edit_form, handle_submit as comment_edit_submit
from app.views.comment.delete_view import render_form as comment_delete_form, handle_submit as comment_delete_submit
from app.views.web_site.list_view import render as web_site_list
from app.views.web_site.detail_view import render as web_site_detail
from app.views.web_site.create_view import render_form as web_site_create_form, handle_submit as web_site_create_submit
from app.views.web_site.edit_view import render_form as web_site_edit_form, handle_submit as web_site_edit_submit
from app.views.web_site.delete_view import render_form as web_site_delete_form, handle_submit as web_site_delete_submit

UUID_PATTERN = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.IGNORECASE)
PUBLIC_DIR = Path(__file__).resolve().parent.parent / "public"
MAX_BODY_SIZE = 1024 * 1024

ENTITY_ROUTES = [
    {"entity": "BlogPosting", "plural": "blog-postings", "list": blog_posting_list, "detail": blog_posting_detail, "create_form": blog_posting_create_form, "create_submit": blog_posting_create_submit, "edit_form": blog_posting_edit_form, "edit_submit": blog_posting_edit_submit, "delete_form": blog_posting_delete_form, "delete_submit": blog_posting_delete_submit},
    {"entity": "Person", "plural": "persons", "list": person_list, "detail": person_detail, "create_form": person_create_form, "create_submit": person_create_submit, "edit_form": person_edit_form, "edit_submit": person_edit_submit, "delete_form": person_delete_form, "delete_submit": person_delete_submit},
    {"entity": "WebPage", "plural": "web-pages", "list": web_page_list, "detail": web_page_detail, "create_form": web_page_create_form, "create_submit": web_page_create_submit, "edit_form": web_page_edit_form, "edit_submit": web_page_edit_submit, "delete_form": web_page_delete_form, "delete_submit": web_page_delete_submit},
    {"entity": "ImageObject", "plural": "image-objects", "list": image_object_list, "detail": image_object_detail, "create_form": image_object_create_form, "create_submit": image_object_create_submit, "edit_form": image_object_edit_form, "edit_submit": image_object_edit_submit, "delete_form": image_object_delete_form, "delete_submit": image_object_delete_submit},
    {"entity": "CategoryCode", "plural": "category-codes", "list": category_code_list, "detail": category_code_detail, "create_form": category_code_create_form, "create_submit": category_code_create_submit, "edit_form": category_code_edit_form, "edit_submit": category_code_edit_submit, "delete_form": category_code_delete_form, "delete_submit": category_code_delete_submit},
    {"entity": "CategoryCodeSet", "plural": "category-code-sets", "list": category_code_set_list, "detail": category_code_set_detail, "create_form": category_code_set_create_form, "create_submit": category_code_set_create_submit, "edit_form": category_code_set_edit_form, "edit_submit": category_code_set_edit_submit, "delete_form": category_code_set_delete_form, "delete_submit": category_code_set_delete_submit},
    {"entity": "DefinedTerm", "plural": "defined-terms", "list": defined_term_list, "detail": defined_term_detail, "create_form": defined_term_create_form, "create_submit": defined_term_create_submit, "edit_form": defined_term_edit_form, "edit_submit": defined_term_edit_submit, "delete_form": defined_term_delete_form, "delete_submit": defined_term_delete_submit},
    {"entity": "DefinedTermSet", "plural": "defined-term-sets", "list": defined_term_set_list, "detail": defined_term_set_detail, "create_form": defined_term_set_create_form, "create_submit": defined_term_set_create_submit, "edit_form": defined_term_set_edit_form, "edit_submit": defined_term_set_edit_submit, "delete_form": defined_term_set_delete_form, "delete_submit": defined_term_set_delete_submit},
    {"entity": "Comment", "plural": "comments", "list": comment_list, "detail": comment_detail, "create_form": comment_create_form, "create_submit": comment_create_submit, "edit_form": comment_edit_form, "edit_submit": comment_edit_submit, "delete_form": comment_delete_form, "delete_submit": comment_delete_submit},
    {"entity": "WebSite", "plural": "web-sites", "list": web_site_list, "detail": web_site_detail, "create_form": web_site_create_form, "create_submit": web_site_create_submit, "edit_form": web_site_edit_form, "edit_submit": web_site_edit_submit, "delete_form": web_site_delete_form, "delete_submit": web_site_delete_submit},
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


def _send_redirect(handler, location, status=303):
    handler.send_response(status)
    handler.send_header("Location", location)
    handler.send_header("Content-Length", "0")
    handler.end_headers()


def _send_static(handler, rel_path):
    full = (PUBLIC_DIR / rel_path).resolve()
    try:
        full.relative_to(PUBLIC_DIR)
    except ValueError:
        _send_html(handler, 404, layout(title="Not Found", body='<p role="alert">Page not found.</p>'))
        return
    if not full.is_file():
        _send_html(handler, 404, layout(title="Not Found", body='<p role="alert">Page not found.</p>'))
        return
    ctype = STATIC_TYPES.get(full.suffix.lower(), "application/octet-stream")
    body = full.read_bytes()
    handler.send_response(200)
    handler.send_header("Content-Type", ctype)
    handler.send_header("Content-Length", str(len(body)))
    handler.send_header("Cache-Control", "public, max-age=300")
    handler.end_headers()
    handler.wfile.write(body)


def _read_form_body(handler):
    length = int(handler.headers.get("Content-Length", "0") or "0")
    if length > MAX_BODY_SIZE:
        return ""
    if length == 0:
        return ""
    return handler.rfile.read(length).decode("utf-8", errors="replace")


def _send_response(handler, response):
    if "redirect" in response:
        _send_redirect(handler, response["redirect"], response.get("status", 303))
        return
    _send_html(handler, response.get("status", 200), response["html"])


def _match_entity_route(path):
    for r in ENTITY_ROUTES:
        base = "/" + r["plural"]
        if path == base:
            return r, "list", None
        if path == base + "/new":
            return r, "new", None
        if path.startswith(base + "/"):
            rest = path[len(base) + 1:]
            if "/" in rest:
                head, action = rest.split("/", 1)
                if action not in ("edit", "delete"):
                    continue
                return r, action, head
            return r, "detail", rest
    return None


class FrontendHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self): self._dispatch()
    def do_POST(self): self._dispatch()
    def do_OPTIONS(self): self._dispatch()
    def log_message(self, format, *args): pass

    def _dispatch(self):
        start = time.time()
        url = urlparse(self.path)
        path = url.path
        method = self.command
        try:
            if method == "GET" and path == "/health":
                body = b'{"status":"ok"}'
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if method == "GET" and path.startswith("/style.css"):
                _send_static(self, "style.css")
                return
            if method == "GET" and path == "/":
                _send_html(self, 200, _index_page())
                return

            match = _match_entity_route(path)
            if match is None:
                _send_html(self, 404, layout(title="Not Found", body='<p role="alert">Page not found.</p>'))
                return
            route, kind, item_id = match
            id_valid = item_id is None or bool(UUID_PATTERN.match(item_id))

            if kind == "list" and method == "GET":
                _send_response(self, route["list"]({"url": self.path}))
                return
            if kind == "new":
                if method == "GET":
                    _send_response(self, route["create_form"]({}))
                    return
                if method == "POST":
                    form = _read_form_body(self)
                    result = route["create_submit"]({"form": form})
                    if "redirect" in result:
                        _send_redirect(self, result["redirect"], result.get("status", 303))
                        return
                    if "html" in result:
                        _send_html(self, result.get("status", 400), result["html"])
                        return
                    _send_response(self, route["create_form"]({"errors": result.get("errors", []), "values": result.get("values", {})}))
                    return
            if not id_valid:
                _send_html(self, 400, layout(title="Invalid ID", body='<p role="alert">ID must be a valid UUID.</p>'))
                return
            if kind == "detail" and method == "GET":
                _send_response(self, route["detail"]({"id": item_id}))
                return
            if kind == "edit":
                if method == "GET":
                    _send_response(self, route["edit_form"]({"id": item_id}))
                    return
                if method == "POST":
                    form = _read_form_body(self)
                    result = route["edit_submit"]({"id": item_id, "form": form})
                    if "redirect" in result:
                        _send_redirect(self, result["redirect"], result.get("status", 303))
                        return
                    if "html" in result:
                        _send_html(self, result.get("status", 400), result["html"])
                        return
                    _send_response(self, route["edit_form"]({"id": item_id, "errors": result.get("errors", []), "values": result.get("values", {})}))
                    return
            if kind == "delete":
                if method == "GET":
                    _send_response(self, route["delete_form"]({"id": item_id}))
                    return
                if method == "POST":
                    result = route["delete_submit"]({"id": item_id})
                    _send_response(self, result)
                    return
            _send_html(self, 405, layout(title="Method not allowed", body='<p role="alert">Method not allowed.</p>'))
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

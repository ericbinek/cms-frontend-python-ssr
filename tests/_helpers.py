import atexit
import json
import os
import random
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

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

SAMPLES = {
    "BlogPosting": {
        "headline": "sample",
        "articleBody": "sample",
        "author": {"__ref": "Person"},
    },
    "Person": {
        "name": "sample",
    },
    "WebPage": {
        "headline": "sample",
    },
    "ImageObject": {
        "contentUrl": "https://example.com/x",
    },
    "CategoryCode": {
        "name": "sample",
        "codeValue": "sample",
        "inCodeSet": {"__ref": "CategoryCodeSet"},
    },
    "CategoryCodeSet": {
        "name": "sample",
    },
    "DefinedTerm": {
        "name": "sample",
        "termCode": "sample",
        "inDefinedTermSet": {"__ref": "DefinedTermSet"},
    },
    "DefinedTermSet": {
        "name": "sample",
    },
    "Comment": {
        "text": "sample",
        "author": {"__ref": "Person"},
        "about": {"__ref": "BlogPosting"},
    },
    "WebSite": {
        "name": "sample",
        "url": "https://example.com/x",
    },
}

ENTITIES = ["BlogPosting", "Person", "WebPage", "ImageObject", "CategoryCode", "CategoryCodeSet", "DefinedTerm", "DefinedTermSet", "Comment", "WebSite"]

REPO_ROOT = Path(__file__).resolve().parents[1]
_stack = None
_seeded = {}


def _free_port():
    while True:
        port = random.randint(15000, 17999)
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue


def _wait_for_health(base_url, timeout=10):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(base_url + "/health", timeout=1) as r:
                if r.status == 200:
                    return True
        except (urllib.error.URLError, ConnectionResetError, ConnectionRefusedError):
            pass
        time.sleep(0.05)
    return False


class _Stack:
    def __init__(self):
        self.mock_port = _free_port()
        self.front_port = _free_port()
        self.mock_data_dir = tempfile.mkdtemp(prefix="cms-mock-py-")
        env_mock = {**os.environ, "PORT": str(self.mock_port), "MOCK_DATA_DIR": self.mock_data_dir, "PYTHONPATH": str(REPO_ROOT)}
        env_front = {**os.environ, "PORT": str(self.front_port), "API_BASE_URL": f"http://127.0.0.1:{self.mock_port}", "PYTHONPATH": str(REPO_ROOT)}
        self.mock_proc = subprocess.Popen(
            [sys.executable, str(REPO_ROOT / "tests" / "_mock_api.py")],
            cwd=str(REPO_ROOT), env=env_mock,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.api_base_url = f"http://127.0.0.1:{self.mock_port}"
        if not _wait_for_health(self.api_base_url):
            self.stop()
            raise RuntimeError("Mock API did not become healthy")
        self.front_proc = subprocess.Popen(
            [sys.executable, "-m", "app"],
            cwd=str(REPO_ROOT), env=env_front,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        self.frontend_base_url = f"http://127.0.0.1:{self.front_port}"
        if not _wait_for_health(self.frontend_base_url):
            self.stop()
            raise RuntimeError("Frontend did not become healthy")

    def stop(self):
        for proc in (getattr(self, "front_proc", None), getattr(self, "mock_proc", None)):
            if proc and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()
        if getattr(self, "mock_data_dir", None):
            shutil.rmtree(self.mock_data_dir, ignore_errors=True)


def get_stack():
    global _stack
    if _stack is None:
        _stack = _Stack()
        atexit.register(_stack.stop)
    return _stack


def reset_seed_cache():
    _seeded.clear()


# Seed one fresh entity with chosen field overrides, bypassing the seed cache.
# Used to plant a hostile field value (e.g. a "javascript:" URL) and check how
# the frontend renders it back.
def seed_with(stack, entity, overrides):
    sample = _resolve_refs(stack, SAMPLES[entity])
    sample.update(overrides)
    url = stack.api_base_url + "/" + PLURALS[entity]
    data = json.dumps(sample, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            body = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"seed_with({entity}) failed: {e.code} {e.read().decode()}")
    return body["id"]


def _resolve_refs(stack, sample):
    resolved = {}
    for key, value in sample.items():
        if isinstance(value, list):
            out = []
            for v in value:
                if isinstance(v, dict) and "__ref" in v:
                    out.append(ensure_entity(stack, v["__ref"]))
                else:
                    out.append(v)
            resolved[key] = out
        elif isinstance(value, dict) and "__ref" in value:
            resolved[key] = ensure_entity(stack, value["__ref"])
        else:
            resolved[key] = value
    return resolved


def ensure_entity(stack, entity):
    if entity in _seeded:
        return _seeded[entity]
    sample = _resolve_refs(stack, SAMPLES[entity])
    url = stack.api_base_url + "/" + PLURALS[entity]
    data = json.dumps(sample, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            body = json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"ensure_entity({entity}) failed: {e.code} {e.read().decode()}")
    _seeded[entity] = body["id"]
    return body["id"]


def _encode_one(v):
    if v is None:
        return ""
    if isinstance(v, dict):
        if v.get("@type") == "Language":
            return str(v.get("alternateName", ""))
        return json.dumps(v, ensure_ascii=False)
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def form_body_for(stack, entity):
    sample = _resolve_refs(stack, SAMPLES[entity])
    pairs = []
    for key, value in sample.items():
        if isinstance(value, list):
            for vv in value:
                pairs.append((key, _encode_one(vv)))
        else:
            pairs.append((key, _encode_one(value)))
    return urllib.parse.urlencode(pairs)


def http_request(method, url, body=None, headers=None):
    final_headers = headers.copy() if headers else {}
    data = body.encode("utf-8") if isinstance(body, str) else body
    req = urllib.request.Request(url, data=data, method=method, headers=final_headers)
    opener = urllib.request.build_opener(_NoRedirect())
    try:
        with opener.open(req, timeout=10) as r:
            raw = r.read()
            return {"status": r.status, "headers": {k.lower(): v for k, v in r.headers.items()}, "body": raw.decode("utf-8", errors="replace")}
    except urllib.error.HTTPError as e:
        raw = e.read()
        return {"status": e.code, "headers": {k.lower(): v for k, v in e.headers.items()}, "body": raw.decode("utf-8", errors="replace")}


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

    def http_error_303(self, req, fp, code, msg, headers):
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)

    http_error_301 = http_error_303
    http_error_302 = http_error_303
    http_error_307 = http_error_303
    http_error_308 = http_error_303


def frontend_get(stack, path):
    return http_request("GET", stack.frontend_base_url + path)


def frontend_post_form(stack, path, body):
    return http_request("POST", stack.frontend_base_url + path, body=body, headers={"Content-Type": "application/x-www-form-urlencoded"})

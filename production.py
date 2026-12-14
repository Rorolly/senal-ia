"""Production HTTP entry point for a single persistent Señal IA instance."""

import json
import mimetypes
import os
from pathlib import Path
import sqlite3

from waitress import serve

import server

STATIC = server.ROOT / "static"
PUBLIC_FILES = {
    "/": "index.html",
    "/index.html": "index.html",
    "/styles.css": "styles.css",
    "/app.js": "app.js",
    "/theme.js": "theme.js",
    "/hero.webp": "hero.webp",
    "/examples/langgraph_tickets.py": "examples/langgraph_tickets.py",
    "/examples/hellaswag_sample.py": "examples/hellaswag_sample.py",
}


def application(environ, start_response):
    method = environ["REQUEST_METHOD"]
    route = environ.get("PATH_INFO", "/")
    status = "200 OK"
    extra_headers = []
    if method not in {"GET", "HEAD"}:
        status, body, content_type = "405 Method Not Allowed", b"Method not allowed", "text/plain"
        extra_headers.append(("Allow", "GET, HEAD"))
    elif route == "/healthz":
        try:
            with server.connect() as database:
                database.execute("SELECT 1 FROM sources LIMIT 1").fetchone()
            body, content_type = b'{"status":"ok"}', "application/json"
        except sqlite3.Error:
            status, body, content_type = "503 Service Unavailable", b'{"status":"unavailable"}', "application/json"
    elif route == "/api/feed":
        body = json.dumps(server.feed(), ensure_ascii=False).encode()
        content_type = "application/json"
    elif route in PUBLIC_FILES:
        path = STATIC / PUBLIC_FILES[route]
        body = path.read_bytes()
        content_type = mimetypes.guess_type(path)[0] or "application/octet-stream"
        if path.suffix == ".py":
            content_type = "text/plain"
    else:
        status, body, content_type = "404 Not Found", b"Not found", "text/plain"
    if content_type.startswith("text/") or content_type == "application/json":
        content_type += "; charset=utf-8"
    headers = [
        ("Content-Type", content_type),
        ("Content-Length", str(len(body))),
        ("Cache-Control", "no-store" if route in {"/api/feed", "/healthz"} else "no-cache"),
        ("X-Content-Type-Options", "nosniff"),
        ("Referrer-Policy", "strict-origin-when-cross-origin"),
        *extra_headers,
    ]
    start_response(status, headers)
    return [b""] if method == "HEAD" else [body]


if __name__ == "__main__":
    server.start_collectors()
    serve(
        application,
        host="0.0.0.0",
        port=int(os.getenv("PORT", "3000")),
        threads=4,
        expose_tracebacks=False,
        max_request_body_size=1024 * 1024,
        clear_untrusted_proxy_headers=True,
    )

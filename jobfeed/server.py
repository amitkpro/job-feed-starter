"""HTTP API for searching the job feed."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from urllib.parse import parse_qs, urlparse

from .feed import load, search


def create_handler(jobs=None):
    jobs = load() if jobs is None else list(jobs)

    class JobHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            request = urlparse(self.path)
            if request.path != "/jobs":
                self.send_error(404)
                return

            params = parse_qs(request.query)
            results = search(
                jobs,
                city=params.get("city", [None])[0],
                role_contains=params.get("q", [None])[0],
            )
            body = json.dumps(results).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    return JobHandler


def serve(host=None, port=None):
    """Serve the job search endpoint until interrupted."""
    # A host-provided PORT (Railway, Render...) means we must listen on all interfaces.
    host = host or os.environ.get("HOST") or ("0.0.0.0" if "PORT" in os.environ else "127.0.0.1")
    port = int(port or os.environ.get("PORT", 8000))
    server = HTTPServer((host, port), create_handler())
    print("Serving job feed at http://{}:{}/jobs".format(host, port), flush=True)
    server.serve_forever()


if __name__ == "__main__":
    serve()

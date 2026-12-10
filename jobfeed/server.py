"""HTTP API for searching the job feed."""
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import os
from urllib.parse import parse_qs, urlparse

from .feed import load, search

INDEX_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Fresher Job Feed API</title>
<style>
  body { font-family: system-ui, sans-serif; max-width: 680px; margin: 40px auto; padding: 0 16px;
         line-height: 1.6; color: #1f2937; background: #fff; }
  code { background: #f3f4f6; padding: 2px 6px; border-radius: 4px; }
  table { border-collapse: collapse; width: 100%; }
  td, th { text-align: left; padding: 6px 8px; border-bottom: 1px solid #e5e7eb; vertical-align: top; }
  a { color: #2563eb; }
  @media (prefers-color-scheme: dark) {
    body { color: #e5e7eb; background: #111827; }
    code { background: #1f2937; }
    td, th { border-color: #374151; }
    a { color: #60a5fa; }
  }
</style>
</head>
<body>
<h1>Fresher Job Feed API</h1>
<p>Search a cleaned feed of fresher-friendly jobs (0&ndash;1 years of experience accepted).
Duplicates are removed, city names are normalized, and results are sorted newest first.</p>

<h2>Endpoint</h2>
<p><code>GET /jobs</code> returns a JSON array of jobs.</p>
<table>
  <tr><th>Parameter</th><th>Meaning</th></tr>
  <tr><td><code>city</code></td><td>Filter by city. Case-insensitive and alias-aware
      (<code>bangalore</code> = Bengaluru, <code>gurgaon</code> = Gurugram, <code>delhi</code> = New Delhi).</td></tr>
  <tr><td><code>q</code></td><td>Text that must appear in the job title (case-insensitive).</td></tr>
</table>
<p>Both parameters are optional and can be combined.</p>

<h2>Try it</h2>
<ul>
  <li><a href="/jobs?city=Pune&amp;q=analyst">/jobs?city=Pune&amp;q=analyst</a> &ndash; analyst jobs in Pune</li>
  <li><a href="/jobs?city=bangalore">/jobs?city=bangalore</a> &ndash; all fresher jobs in Bengaluru</li>
  <li><a href="/jobs?q=developer">/jobs?q=developer</a> &ndash; developer roles in every city</li>
  <li><a href="/jobs">/jobs</a> &ndash; the full fresher feed</li>
</ul>

<h2>Response</h2>
<pre><code>[{"id": "J156", "title": "Data Analyst", "company": "Acme Labs", "city": "Pune",
  "experience": "0-2 yrs", "posted_on": "2026-11-13", "url": "https://jobs.example.com/156"}]</code></pre>

<p>Cities: Bengaluru, Gurugram, Hyderabad, Mumbai, New Delhi, Pune, Remote.</p>
</body>
</html>
""".encode("utf-8")


def create_handler(jobs=None):
    jobs = load() if jobs is None else list(jobs)

    class JobHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            request = urlparse(self.path)
            if request.path == "/":
                self._send(INDEX_HTML, "text/html; charset=utf-8")
                return
            if request.path != "/jobs":
                self.send_error(404)
                return

            params = parse_qs(request.query)
            results = search(
                jobs,
                city=params.get("city", [None])[0],
                role_contains=params.get("q", [None])[0],
            )
            self._send(json.dumps(results).encode("utf-8"), "application/json; charset=utf-8")

        def _send(self, body, content_type):
            self.send_response(200)
            self.send_header("Content-Type", content_type)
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

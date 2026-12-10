"""HTTP tests for GET /jobs, run against a real server on a free port."""
import json
import threading
from http.server import HTTPServer
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from jobfeed.server import create_handler

JOBS = [
    {"id": 1, "title": "Data Analyst", "company": "A", "city": "Pune", "experience": "Fresher", "posted_on": "2026-11-01", "url": "u1"},
    {"id": 2, "title": "Developer", "company": "B", "city": "Delhi", "experience": "0-1 years", "posted_on": "2026-11-05", "url": "u2"},
    {"id": 3, "title": "Analyst", "company": "C", "city": "pune", "experience": "5+ years", "posted_on": "2026-11-09", "url": "u3"},
]


@pytest.fixture(scope="module")
def base_url():
    server = HTTPServer(("127.0.0.1", 0), create_handler(JOBS))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()
    server.server_close()


def get(url):
    with urlopen(url) as r:
        return r.status, r.headers, json.loads(r.read())


def test_jobs_returns_json_fresher_feed(base_url):
    status, headers, body = get(base_url + "/jobs")
    assert status == 200
    assert headers["Content-Type"].startswith("application/json")
    assert [j["id"] for j in body] == [2, 1]  # newest first, 5+ years excluded


def test_jobs_city_and_q(base_url):
    _, _, body = get(base_url + "/jobs?city=Pune&q=analyst")
    assert [j["id"] for j in body] == [1]


def test_jobs_city_alias_with_encoded_space(base_url):
    _, _, body = get(base_url + "/jobs?city=New%20Delhi")
    assert [j["id"] for j in body] == [2]
    _, _, body = get(base_url + "/jobs?city=new+delhi")
    assert [j["id"] for j in body] == [2]


def test_jobs_empty_params_and_no_match(base_url):
    assert len(get(base_url + "/jobs?city=&q=")[2]) == 2
    assert get(base_url + "/jobs?city=Chennai")[2] == []


def test_jobs_has_cors_header(base_url):
    assert get(base_url + "/jobs")[1]["Access-Control-Allow-Origin"] == "*"


def test_home_page_describes_the_api(base_url):
    with urlopen(base_url + "/") as r:
        html = r.read().decode("utf-8")
        assert r.status == 200
        assert r.headers["Content-Type"].startswith("text/html")
    assert "/jobs?city=Pune&amp;q=analyst" in html


@pytest.mark.parametrize("path", ["/job", "/jobs/extra", "/hello"])
def test_unknown_paths_return_404(base_url, path):
    with pytest.raises(HTTPError) as e:
        urlopen(base_url + path)
    assert e.value.code == 404

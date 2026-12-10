import json
import threading
from urllib.error import HTTPError
from urllib.request import urlopen

import pytest

from api.index import app as vercel_wsgi_app
from jobfeed.feed import dedupe, is_fresher, load, min_years, normalize_city, search
from jobfeed.server import create_server


@pytest.fixture(scope="module")
def server_url():
    server = create_server(host="127.0.0.1", port=0)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_port}"
    finally:
        server.shutdown()
        server.server_close()


def _get_json(url):
    try:
        with urlopen(url) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except HTTPError as err:
        return err.code, json.loads(err.read().decode("utf-8"))


def test_normalize_city_aliases_and_whitespace():
    assert normalize_city("  gurgaon ") == "Gurugram"
    assert normalize_city("DELHI") == "New Delhi"
    assert normalize_city("navi   mumbai") == "Mumbai"
    assert normalize_city("") == ""


def test_min_years_and_is_fresher_variants():
    assert min_years("0 to 1 year") == 0
    assert min_years("Freshers welcome") == 0
    assert min_years("2+ years") == 2
    assert min_years("") is None
    assert is_fresher({"experience": "1-3 years"}) is True
    assert is_fresher({"experience": "2+ years"}) is False


def test_dedupe_handles_aliases_missing_url_and_distinct_urls():
    no_url_a = {"company": "Acme", "title": "Dev", "city": "Delhi"}
    no_url_b = {"company": "acme", "title": "DEV", "city": "New Delhi"}
    assert len(dedupe([no_url_a, no_url_b])) == 1

    tracking_a = {"company": "Acme", "title": "Dev", "city": "Pune", "url": "https://x/1?id=10"}
    tracking_b = {"company": "Acme", "title": "Dev", "city": "Pune", "url": "https://x/1?id=10&utm_source=feed"}
    distinct_c = {"company": "Acme", "title": "Dev", "city": "Pune", "url": "https://x/2"}
    assert len(dedupe([tracking_a, tracking_b, distinct_c])) == 2


def test_search_filters_sorts_and_preserves_input():
    jobs = [
        {"company": "A", "title": "Data Analyst", "city": "bangalore", "experience": "0-2 yrs", "posted_on": "2026-11-10", "url": "https://x/1"},
        {"company": "B", "title": "Senior Analyst", "city": "Bangalore", "experience": "3-5 years", "posted_on": "2026-11-25", "url": "https://x/2"},
        {"company": "C", "title": "Marketing Analyst", "city": "Bengaluru", "experience": "Fresher", "posted_on": "2026-11-20", "url": "https://x/3"},
        {"company": "C", "title": "MARKETING ANALYST", "city": "bangalore", "experience": "Fresher", "posted_on": "2026-11-20", "url": "https://x/3?utm_source=feed"},
        {"company": "D", "title": "Backend Engineer", "city": "Pune", "experience": "Fresher", "posted_on": "2026-11-29", "url": "https://x/4"},
    ]

    res = search(jobs, city="Bangalore", role_contains="analyst")
    assert [r["company"] for r in res] == ["C", "A"]
    assert all(r["city"] == "Bengaluru" for r in res)
    assert jobs[0]["city"] == "bangalore"

    all_exp = search(jobs, city="bangalore", role_contains="analyst", fresher_only=False)
    assert [r["company"] for r in all_exp] == ["B", "C", "A"]


def test_dataset_dedupe_removes_25_tracking_duplicates():
    jobs = load("data/jobs.json")
    assert len(jobs) == 325
    assert len(dedupe(jobs)) == 300


def test_http_jobs_endpoint(server_url):
    status, data = _get_json(f"{server_url}/jobs?city=Pune&q=analyst")
    assert status == 200
    assert len(data) > 0
    assert all(j["city"] == "Pune" for j in data)
    assert all("analyst" in j["title"].lower() for j in data)
    assert all(is_fresher(j) for j in data)
    dates = [j["posted_on"] for j in data]
    assert dates == sorted(dates, reverse=True)

    status_alias, blr_data = _get_json(f"{server_url}/jobs?city=bangalore")
    assert status_alias == 200
    assert len(blr_data) > 0
    assert all(j["city"] == "Bengaluru" for j in blr_data)

    status_all, all_pune = _get_json(f"{server_url}/jobs?city=Pune&fresher_only=false")
    assert status_all == 200
    assert any(not is_fresher(j) for j in all_pune)

    status_bad, err_bad = _get_json(f"{server_url}/jobs?fresher_only=maybe")
    assert status_bad == 400
    assert "error" in err_bad

    status_404, err_404 = _get_json(f"{server_url}/unknown")
    assert status_404 == 404
    assert "error" in err_404

    status_root, root_data = _get_json(f"{server_url}/")
    assert status_root == 200
    assert root_data["status"] == "ok"
    assert root_data["endpoint"] == "/jobs"


def _call_wsgi(path, query="", method="GET"):
    captured = {}

    def start_response(status, headers):
        captured["status"] = int(status.split(" ", 1)[0])
        captured["headers"] = dict(headers)

    environ = {
        "REQUEST_METHOD": method,
        "PATH_INFO": path,
        "QUERY_STRING": query,
    }
    body = b"".join(vercel_wsgi_app(environ, start_response))
    return captured["status"], json.loads(body.decode("utf-8"))


def test_vercel_wsgi_app_routes_and_queries():
    status_root, root_data = _call_wsgi("/")
    assert status_root == 200
    assert root_data["status"] == "ok"
    assert root_data["endpoint"] == "/jobs"

    status_jobs, jobs_data = _call_wsgi("/jobs", "city=Pune&q=analyst")
    assert status_jobs == 200
    assert len(jobs_data) > 0
    assert all(j["city"] == "Pune" for j in jobs_data)
    assert all("analyst" in j["title"].lower() for j in jobs_data)
    assert all(is_fresher(j) for j in jobs_data)
    dates = [j["posted_on"] for j in jobs_data]
    assert dates == sorted(dates, reverse=True)

    status_bad, bad_data = _call_wsgi("/jobs", "fresher_only=maybe")
    assert status_bad == 400
    assert "error" in bad_data

    status_404, err_404 = _call_wsgi("/unknown")
    assert status_404 == 404
    assert "error" in err_404

    status_405, err_405 = _call_wsgi("/jobs", method="POST")
    assert status_405 == 405
    assert "error" in err_405

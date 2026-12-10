"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import re
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

CITY_ALIASES = {
    "bangalore": "Bengaluru",
    "gurgaon": "Gurugram",
    "delhi": "New Delhi",
    "navi mumbai": "Mumbai",
}
TRACKING_PARAMS = frozenset({"ref", "fbclid", "gclid"})


def load(path="data/jobs.json"):
    with open(path) as f:
        return json.load(f)


def normalize_city(city):
    if not city:
        return ""
    c = " ".join(city.strip().split())
    return CITY_ALIASES.get(c.lower(), c.title())


def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    if not experience:
        return None
    e = experience.lower()
    if "fresher" in e or "intern" in e:
        return 0
    nums = re.findall(r"\d+", e)
    return min(int(n) for n in nums) if nums else None


def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job["experience"])
    return y is not None and y <= 1


def _canonical_url(url):
    """Normalize a URL and strip tracking query parameters for deduplication."""
    if not url:
        return ""
    parts = urlsplit(url.strip())
    kept = [
        (k, v)
        for k, v in parse_qsl(parts.query, keep_blank_values=True)
        if not (k.lower().startswith("utm_") or k.lower() in TRACKING_PARAMS)
    ]
    return urlunsplit((parts.scheme.lower(), parts.netloc.lower(), parts.path, urlencode(kept), ""))


def dedupe(jobs):
    """Remove duplicate posts, ignoring case, city aliases, and tracking URL params."""
    seen, out = set(), []
    for j in jobs:
        k = (
            " ".join(j["company"].strip().lower().split()),
            " ".join(j["title"].strip().lower().split()),
            normalize_city(j["city"]).lower(),
            _canonical_url(j.get("url", "")),
        )
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out


def fresher_feed(jobs):
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs) if is_fresher(j)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter, deduplicate, normalize cities, and sort jobs newest first."""
    city_norm = normalize_city(city).lower() if city and city.strip() else None
    role_query = role_contains.strip().lower() if role_contains and role_contains.strip() else None

    results = []
    for j in dedupe(jobs):
        if fresher_only and not is_fresher(j):
            continue
        norm_city = normalize_city(j["city"])
        if city_norm is not None and norm_city.lower() != city_norm:
            continue
        if role_query is not None and role_query not in j["title"].lower():
            continue
        results.append(dict(j, city=norm_city))

    results.sort(key=lambda j: j.get("posted_on", ""), reverse=True)
    return results

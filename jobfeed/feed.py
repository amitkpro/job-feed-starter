"""Tiny job feed for freshers. Read data/jobs.json, clean it, and filter it."""
import json
import os
import re

CITY_ALIASES = {"bangalore": "Bengaluru", "gurgaon": "Gurugram", "delhi": "New Delhi", "navi mumbai": "Mumbai"}
DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "jobs.json")

def load(path=DATA_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)

def normalize_city(city):
    c = city.strip()
    return CITY_ALIASES.get(c.casefold(), c.title())

def min_years(experience):
    """Smallest number of years a post accepts. 'Fresher'/'Internship' = 0."""
    e = experience.lower()
    if re.search(r"\bfreshers?\b|\binterns?(hip)?\b", e):
        return 0
    nums = re.findall(r"\d+(?:\.\d+)?", e)
    if not nums:
        return None
    y = min(map(float, nums))
    if "month" in e:
        y /= 12
    return int(y) if y.is_integer() else y

def is_fresher(job):
    """A post is for freshers if it accepts 0 or 1 years."""
    y = min_years(job["experience"])
    return y is not None and y <= 1

def dedupe(jobs):
    """Remove the same post listed twice (same company + title + city)."""
    seen, out = set(), []
    for j in jobs:
        k = (
            j["company"].strip().casefold(),
            j["title"].strip().casefold(),
            normalize_city(j["city"]).casefold(),
        )
        if k not in seen:
            seen.add(k)
            out.append(j)
    return out

def fresher_feed(jobs):
    fresh_jobs = [j for j in jobs if is_fresher(j)]
    return [dict(j, city=normalize_city(j["city"])) for j in dedupe(fresh_jobs)]


def search(jobs, city=None, role_contains=None, fresher_only=True):
    """Filter jobs and return them newest first."""
    filtered = fresher_feed(jobs) if fresher_only else [
        dict(j, city=normalize_city(j["city"])) for j in dedupe(jobs)
    ]

    if city:
        wanted_city = normalize_city(city).casefold()
        filtered = [job for job in filtered if job["city"].casefold() == wanted_city]
    if role_contains:
        query = role_contains.strip().casefold()
        filtered = [job for job in filtered if query in job["title"].casefold()]

    return sorted(filtered, key=lambda job: job.get("posted_on", ""), reverse=True)

"""Edge cases for the feed functions (the original tests in test_feed.py are untouched)."""
import pytest

from jobfeed.feed import dedupe, fresher_feed, is_fresher, load, min_years, normalize_city, search


def job(id, title="Data Analyst", company="Acme Labs", city="Pune", experience="Fresher", posted_on="2026-11-01"):
    return {"id": id, "title": title, "company": company, "city": city,
            "experience": experience, "posted_on": posted_on, "url": f"https://x/{id}"}


# --- min_years ---------------------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("Fresher", 0),
    ("FRESHER", 0),
    ("Freshers welcome", 0),
    ("Internship", 0),
    ("Paid internship (6 months)", 0),
    ("0 to 1 year", 0),
    ("0-1 years", 0),
    ("0-2 yrs", 0),
    ("1-3 years", 1),
    ("2+ years", 2),
    ("3-5 years", 3),
    ("5+ years", 5),
    ("6 months", 0.5),
    ("0-6 months", 0),
    ("1.5 years", 1.5),
    ("", None),
    ("Not specified", None),
])
def test_min_years_formats(text, expected):
    assert min_years(text) == expected


def test_min_years_does_not_match_words_containing_intern_or_fresher():
    assert min_years("International exposure, 5+ years") == 5
    assert min_years("Refresher training, 3 years") == 3


def test_min_years_returns_int_for_whole_numbers():
    assert isinstance(min_years("5+ years"), int)


# --- is_fresher --------------------------------------------------------------

@pytest.mark.parametrize("text", ["Fresher", "Internship", "0-1 years", "0-2 yrs", "1-3 years", "0 to 1 year", "6 months"])
def test_is_fresher_true(text):
    assert is_fresher(job(1, experience=text))


@pytest.mark.parametrize("text", ["2+ years", "3-5 years", "5+ years", "1.5 years", "", "Not specified"])
def test_is_fresher_false(text):
    assert not is_fresher(job(1, experience=text))


# --- normalize_city ----------------------------------------------------------

@pytest.mark.parametrize("raw, expected", [
    ("  bangalore  ", "Bengaluru"),
    ("BANGALORE", "Bengaluru"),
    ("Gurgaon", "Gurugram"),
    ("delhi", "New Delhi"),
    ("new delhi", "New Delhi"),
    ("NAVI MUMBAI", "Mumbai"),
    ("Bengaluru", "Bengaluru"),
    ("hyderabad", "Hyderabad"),
    ("remote", "Remote"),
    ("", ""),
])
def test_normalize_city(raw, expected):
    assert normalize_city(raw) == expected


def test_normalize_city_is_idempotent():
    for c in ["bangalore", "Gurgaon", "PUNE", "navi mumbai"]:
        assert normalize_city(normalize_city(c)) == normalize_city(c)


# --- dedupe ------------------------------------------------------------------

def test_dedupe_empty():
    assert dedupe([]) == []


def test_dedupe_keeps_first_and_preserves_order():
    a, b, c = job(1, title="A"), job(2, title="B"), job(3, title="a")
    assert [j["id"] for j in dedupe([a, b, c])] == [1, 2]


def test_dedupe_treats_city_aliases_and_whitespace_as_same():
    a = job(1, company="Acme Labs", city="Bangalore")
    b = job(2, company="  acme labs ", city="bengaluru")
    assert len(dedupe([a, b])) == 1


def test_dedupe_keeps_same_title_in_different_cities_or_companies():
    jobs = [job(1, city="Pune"), job(2, city="Mumbai"), job(3, company="Other Co")]
    assert len(dedupe(jobs)) == 3


# --- fresher_feed ------------------------------------------------------------

def test_fresher_feed_normalizes_cities_and_does_not_mutate_input():
    jobs = [job(1, city="bangalore")]
    out = fresher_feed(jobs)
    assert out[0]["city"] == "Bengaluru"
    assert jobs[0]["city"] == "bangalore"


def test_fresher_feed_on_real_data():
    feed = fresher_feed(load())
    assert len(feed) == 176
    assert all(is_fresher(j) for j in feed)
    keys = [(j["company"].casefold(), j["title"].casefold(), j["city"].casefold()) for j in feed]
    assert len(keys) == len(set(keys))
    assert {j["city"] for j in feed} <= {"Pune", "Hyderabad", "Remote", "New Delhi", "Mumbai", "Gurugram", "Bengaluru"}


# --- search ------------------------------------------------------------------

JOBS = [
    job(1, title="Data Analyst", city="Pune", posted_on="2026-11-01"),
    job(2, title="Business Analyst", city="PUNE", posted_on="2026-11-20"),
    job(3, title="Frontend Developer", city="bangalore", posted_on="2026-11-10"),
    job(4, title="Senior Analyst", city="Pune", experience="5+ years", posted_on="2026-11-25"),
    job(5, title="Data Analyst", city="pune", posted_on="2026-10-01"),  # duplicate of 1
]


def ids(results):
    return [j["id"] for j in results]


def test_search_no_filters_returns_fresher_feed_newest_first():
    assert ids(search(JOBS)) == [2, 3, 1]


def test_search_city_is_case_and_alias_insensitive():
    assert ids(search(JOBS, city="pune")) == [2, 1]
    assert ids(search(JOBS, city="  PUNE ")) == [2, 1]
    assert ids(search(JOBS, city="Bangalore")) == [3]
    assert ids(search(JOBS, city="Bengaluru")) == [3]


def test_search_role_is_case_insensitive_substring():
    assert ids(search(JOBS, role_contains="ANALYST")) == [2, 1]
    assert ids(search(JOBS, role_contains=" data ")) == [1]


def test_search_combines_filters():
    assert ids(search(JOBS, city="Pune", role_contains="business")) == [2]


def test_search_fresher_only_false_includes_experienced():
    assert ids(search(JOBS, city="Pune", fresher_only=False)) == [4, 2, 1]


def test_search_empty_filters_are_ignored():
    assert ids(search(JOBS, city="", role_contains="")) == ids(search(JOBS))


def test_search_no_match_and_empty_input():
    assert search(JOBS, city="Chennai") == []
    assert search(JOBS, role_contains="astronaut") == []
    assert search([]) == []


def test_search_does_not_mutate_input():
    before = [dict(j) for j in JOBS]
    search(JOBS, city="Pune")
    assert JOBS == before


def test_search_real_data_example_from_task():
    results = search(load(), city="Pune", role_contains="analyst")
    assert results and all(j["city"] == "Pune" and "analyst" in j["title"].lower() for j in results)
    dates = [j["posted_on"] for j in search(load())]
    assert dates == sorted(dates, reverse=True)

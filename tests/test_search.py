import json

import pytest

from app.search import INDEX_FILE, MAX_PASSAGE_CHARS, build_index, load_index, split_text

docs = load_index()


def test_index_file_is_up_to_date():
    assert json.loads(INDEX_FILE.read_text(encoding="utf-8")) == build_index()


@pytest.mark.parametrize(
    ("query", "path"),
    [
        ("connect Slack", "/docs/integrations"),
        ("download invoice", "/docs/billing"),
        ("refund", "/docs/billing"),
        ("SSO Okta", "/docs/security"),
        ("How do I invite teammates?", "/docs/team-and-roles"),
        ("webhook", "/docs/api-and-webhooks"),
    ],
)
def test_best_passage_comes_from_the_right_page(query, path):
    assert docs.search(query)[0]["path"] == path


@pytest.mark.parametrize("query", ["zeppelin", "the of and", "!!!"])
def test_no_match_returns_empty_list(query):
    assert docs.search(query) == []


def test_limit():
    assert len(docs.search("plan", 2)) == 2


def test_passages_stay_under_the_cap():
    assert all(len(p["text"]) <= MAX_PASSAGE_CHARS for p in docs.passages)
    assert "".join(split_text("x" * 2000)) == "x" * 2000

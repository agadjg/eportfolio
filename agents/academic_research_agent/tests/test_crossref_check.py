"""Offline tests for the Crossref reference check; requests.get is always mocked."""
import json
from types import SimpleNamespace

import pytest
import requests

from agent import crossref_check
from evaluation import check_baseline_dois


@pytest.fixture
def crossref(monkeypatch):
    """Mock requests.get: status per bare DOI (default 200), or an exception to raise."""
    calls, replies = [], {}

    def get(url, *args, **kwargs):
        calls.append((url, args, kwargs))
        reply = replies.get(url.removeprefix(crossref_check.CROSSREF_WORKS_URL), 200)
        if isinstance(reply, Exception):
            raise reply
        return SimpleNamespace(status_code=reply)

    monkeypatch.setattr(crossref_check.requests, "get", get)
    monkeypatch.delenv("CROSSREF_MAILTO", raising=False)
    return SimpleNamespace(calls=calls, replies=replies)


def check(dois, **kwargs):
    return crossref_check.check_dois(dois, sleep=lambda seconds: None, **kwargs)


def test_found_doi_counted(crossref):
    result = check(["10.1000/abc"])
    assert (result["total_checked"], result["found"], result["not_found"], result["errors"]) == (1, 1, 0, 0)
    assert result["results"] == [{"doi": "10.1000/abc", "status": "found"}]


def test_404_is_no_crossref_record_not_found_count(crossref):
    crossref.replies["10.5281/zenodo.1"] = 404
    result = check(["10.5281/zenodo.1"])
    assert (result["found"], result["not_found"], result["errors"]) == (0, 1, 0)
    assert result["results"] == [{"doi": "10.5281/zenodo.1", "status": "not_found"}]


@pytest.mark.parametrize("value", [None, "", "   ", "not a doi", "https://doi.org/", "11.1000/x", 42])
def test_missing_or_unusable_doi_counted_without_doi_and_not_sent(crossref, value):
    result = check([value])
    assert result["without_doi"] == 1
    assert (result["total_checked"], result["found"]) == (0, 0)
    assert crossref.calls == []


@pytest.mark.parametrize("error", [requests.Timeout(), requests.ConnectionError()])
def test_network_failure_recorded_as_error_without_raising(crossref, error):
    crossref.replies["10.1000/down"] = error
    result = check(["10.1000/down", "10.1000/up"])
    assert (result["total_checked"], result["found"], result["errors"]) == (2, 1, 1)
    assert result["results"][0] == {"doi": "10.1000/down", "status": "error"}


@pytest.mark.parametrize("status", [429, 500, 503, 400])
def test_other_status_recorded_as_error_without_retry(crossref, status):
    crossref.replies["10.1000/x"] = status
    result = check(["10.1000/x"])
    assert (result["found"], result["not_found"], result["errors"]) == (0, 0, 1)
    assert len(crossref.calls) == 1


def test_duplicates_in_any_form_checked_once(crossref):
    result = check(["https://doi.org/10.1000/ABC", "10.1000/abc", "doi:10.1000/abc",
                    "http://dx.doi.org/10.1000/Abc"])
    assert len(crossref.calls) == 1
    assert (result["total_checked"], result["found"], result["without_doi"]) == (1, 1, 0)


def test_url_form_normalised_and_quoted_in_path(crossref):
    check(["https://doi.org/10.1002/(SICI)1097-4571#x?y"])
    url = crossref.calls[0][0]
    assert url == crossref_check.CROSSREF_WORKS_URL + "10.1002/%28sici%291097-4571%23x%3Fy"


def test_default_request_carries_only_the_doi(crossref):
    check(["10.1000/abc"])
    url, args, kwargs = crossref.calls[0]
    assert url == "https://api.crossref.org/works/10.1000/abc"
    assert args == ()
    assert kwargs == {"timeout": 10}  # no params (so no mailto), no headers (library User-Agent)


def test_mailto_sent_only_when_set(crossref, monkeypatch):
    monkeypatch.setenv("CROSSREF_MAILTO", "fake@example.invalid")
    result = check(["10.1000/abc"])
    _, _, kwargs = crossref.calls[0]
    assert kwargs == {"timeout": 10, "params": {"mailto": "fake@example.invalid"}}
    assert "fake@example.invalid" not in json.dumps(result)


def test_pause_between_lookups_not_before_first(crossref):
    pauses = []
    crossref_check.check_dois(["10.1000/a", "10.1000/b", "10.1000/c"], sleep=pauses.append)
    assert len(crossref.calls) == 3
    assert pauses == [crossref_check.PAUSE_SECONDS] * 2
    assert crossref_check.PAUSE_SECONDS == 0.25


def test_baseline_script_reads_selected_and_writes_nothing_by_default(crossref, tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(crossref_check.time, "sleep", lambda seconds: None)
    crossref.replies["10.5281/zenodo.1"] = 404
    state = {"publications": [{"doi": "10.1000/not-cited"}],
             "selected_publications": [{"doi": "10.1000/a"}, {"doi": "10.5281/zenodo.1"}, {"doi": None}]}
    path = tmp_path / "state.json"
    path.write_text(json.dumps(state), encoding="utf-8")
    before = sorted(tmp_path.iterdir())

    assert check_baseline_dois.main(["--state", str(path)]) == 0
    assert [c[0].rsplit("/works/", 1)[1] for c in crossref.calls] == ["10.1000/a", "10.5281/zenodo.1"]
    out = capsys.readouterr().out
    assert "DOIs with Crossref metadata; a reference check only: 1 of 2 checked DOIs have a Crossref record" in out
    assert "no Crossref record 1" in out and "cited publications without a DOI 1" in out
    assert sorted(tmp_path.iterdir()) == before
    assert json.loads(path.read_text(encoding="utf-8")) == state


def test_baseline_script_output_is_new_file_only(crossref, tmp_path, monkeypatch):
    monkeypatch.setattr(crossref_check.time, "sleep", lambda seconds: None)
    path = tmp_path / "state.json"
    path.write_text(json.dumps({"selected_publications": [{"doi": "10.1000/a"}]}), encoding="utf-8")
    output = tmp_path / "doi_check.json"
    check_baseline_dois.main(["--state", str(path), "--output", str(output)])
    assert json.loads(output.read_text(encoding="utf-8"))["found"] == 1
    with pytest.raises(FileExistsError):
        check_baseline_dois.main(["--state", str(path), "--output", str(output)])

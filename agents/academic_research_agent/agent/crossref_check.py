"""Crossref DOI lookup for cited publications: a reference check only.

Purpose: count how many cited DOIs have a Crossref record. Limits: "no Crossref record" does
not mean the DOI is wrong, because DOIs registered with other agencies (for example DataCite,
used by Zenodo and arXiv) return 404 from Crossref. The check says nothing about source
quality, relevance or whether the evidence is sufficient.

Crossref calls are not OpenAI or OpenAlex calls: they never touch the usage tracker, the
API call count, the token budget or the call log.
"""
import os
import re
import time
from urllib.parse import quote

import requests

from agent.fixed_search import normal_doi

CROSSREF_WORKS_URL = "https://api.crossref.org/works/"
DOI_PATTERN = re.compile(r"^10\.\d{4,9}/\S+$")
# Crossref REST API documentation (access and authentication) limits the public pool to
# 5 requests per second. Lookups are sequential, and this fixed pause between them keeps
# the check under that limit. A 429 or other failure is recorded as an error and not retried,
# so the check makes at most one request per DOI and an error is not counted as a missing record.
PAUSE_SECONDS = 0.25


def check_dois(dois, *, timeout=10, pause=PAUSE_SECONDS, sleep=None):
    """Look up each distinct DOI once; return counts and one result per DOI checked.

    Missing or malformed DOIs are counted in without_doi and never sent. Network failures,
    timeouts and any status other than 200 or 404 are recorded as errors, never raised.
    """
    sleep = sleep or time.sleep
    # Privacy: by default a request carries only the DOI in the path and the library's
    # default User-Agent. CROSSREF_MAILTO (environment only, optional) opts into Crossref's
    # polite pool; it is sent as the mailto parameter and never stored or printed.
    mailto = os.getenv("CROSSREF_MAILTO")
    extra = {"params": {"mailto": mailto}} if mailto else {}

    unique, without_doi = [], 0
    for value in dois:
        doi = normal_doi(value) if isinstance(value, str) else ""
        if not DOI_PATTERN.fullmatch(doi):
            without_doi += 1
        elif doi not in unique:
            unique.append(doi)

    results = []
    for index, doi in enumerate(unique):
        if index and pause:
            sleep(pause)
        try:
            response = requests.get(CROSSREF_WORKS_URL + quote(doi, safe="/"), timeout=timeout, **extra)
        except requests.RequestException:
            status = "error"
        else:
            status = {200: "found", 404: "not_found"}.get(response.status_code, "error")
        results.append({"doi": doi, "status": status})

    statuses = [item["status"] for item in results]
    return {"total_checked": len(results), "found": statuses.count("found"),
            "not_found": statuses.count("not_found"), "errors": statuses.count("error"),
            "without_doi": without_doi, "results": results}

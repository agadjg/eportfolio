"""Crossref DOI count for a saved baseline run; makes network calls to Crossref.

Run from the project root:
    python -m evaluation.check_baseline_dois --state <baseline run>/state.json [--output FILE]

A reference check only: how many cited DOIs have a Crossref record. "Cited" follows the same
rule as the adaptive agent, the publications listed in the report's Supporting Publications
section, which for the baseline is selected_publications. Reads state.json and never edits it,
so baseline code and saved baseline outputs stay unchanged.
"""
import argparse
import json
from pathlib import Path

from agent.crossref_check import check_dois
from agent.report_write import format_doi_check_line


def cited_dois(state):
    """The baseline's cited DOIs: its selected_publications, matching what its report lists."""
    return [publication.get("doi") for publication in state.get("selected_publications", [])]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--state", type=Path, required=True, help="Baseline state.json to read.")
    parser.add_argument("--output", type=Path, help="Optional new JSON file for the result; never overwritten.")
    args = parser.parse_args(argv)
    state = json.loads(args.state.read_text(encoding="utf-8"))
    result = check_dois(cited_dois(state))
    print(format_doi_check_line(result).replace("**", ""))
    if args.output is not None:
        with args.output.open("x", encoding="utf-8") as file:
            json.dump(result, file, indent=2)
            file.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

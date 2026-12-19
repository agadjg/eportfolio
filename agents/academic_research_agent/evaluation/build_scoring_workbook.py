"""Build a blinded labelling sheet for the Q1 comparison run papers, plus a separate key.

Run from agents/academic_research_agent:
    PYTHONDONTWRITEBYTECODE=1 python -m evaluation.build_scoring_workbook [--seed N] [--out DIR] [--key-out DIR]
"""
import argparse
import json
import random
import secrets
import subprocess
from pathlib import Path

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font
from openpyxl.worksheet.datavalidation import DataValidation

RUN1 = Path('evidence/q1_games_creativity/comparison_run')
ADAPTIVE_STATE = RUN1 / 'adaptive/research_state_20261214_121748_975552.json'
BASELINE_STATE = RUN1 / 'baseline/state.json'


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def short_id(publication_id):
    # Adaptive stores full OpenAlex URLs, baseline bare W IDs; compare on the W ID.
    return publication_id.rsplit('/', 1)[-1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--seed', type=int, default=None)
    parser.add_argument('--out', type=Path, default=Path('scoring'))
    parser.add_argument('--key-out', type=Path, default=Path('scoring_key'))
    args = parser.parse_args()
    # The seed stays out of the workbook and the screen: with it the shuffle can be rebuilt.
    seed = args.seed if args.seed is not None else secrets.randbelow(2**32)
    # Refuse to overwrite a workbook that may already hold scores.
    args.out.mkdir(parents=True, exist_ok=False)
    args.key_out.mkdir(parents=True, exist_ok=False)

    adaptive = {short_id(p['publication_id']): p for p in load(ADAPTIVE_STATE)['publications']}
    state = load(BASELINE_STATE)
    baseline = {short_id(p['publication_id']): p for p in state['publications']}
    excluded = {short_id(e['publication_id']) for e in state['excluded']}
    ids = sorted(adaptive.keys() | baseline.keys())
    random.Random(seed).shuffle(ids)
    items = {f'P{i + 1:02d}': pid for i, pid in enumerate(ids)}

    book = Workbook()
    sheet = book.active
    sheet.title = 'labelling'
    # Title and abstract only: scores, IDs, DOIs and sources would reveal the system.
    sheet.append(['item', 'title', 'abstract', 'label (1-4 or NA)', 'reason'])
    for item, pid in items.items():
        paper = adaptive.get(pid) or baseline[pid]
        sheet.append([item, paper['title'], paper.get('abstract') or '', None, None])
    for cell in sheet[1]:
        cell.font = Font(bold=True)
    for column, width in zip('ABCDE', [8, 45, 100, 18, 50]):
        sheet.column_dimensions[column].width = width
    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(wrap_text=True, vertical='top')
    sheet.freeze_panes = 'A2'
    # A dropdown keeps labels to the allowed values, so the scores need no cleaning later.
    labels = DataValidation(type='list', formula1='"1,2,3,4,NA"', allow_blank=True)
    sheet.add_data_validation(labels)
    labels.add(f'D2:D{len(items) + 1}')
    book.save(args.out / 'scoring_workbook.xlsx')

    key = {
        'seed': seed,
        'git_head': subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True).stdout.strip(),
        'papers': {item: {
            'publication_id': pid,
            'retrieved_by': 'both' if pid in adaptive and pid in baseline
                            else 'adaptive' if pid in adaptive else 'baseline',
            'baseline': None if pid not in baseline else 'excluded' if pid in excluded else 'selected',
            'adaptive_score': adaptive[pid]['relevance_score'] if pid in adaptive else None,
        } for item, pid in items.items()},
    }
    (args.key_out / 'key.json').write_text(json.dumps(key, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    # Counts only; never print which item came from which system.
    print(f'papers: {len(items)} (adaptive {len(adaptive)}, baseline {len(baseline)}, '
          f'both {len(adaptive.keys() & baseline.keys())})')


if __name__ == '__main__':
    main()

"""Offline checks for paired orchestration; production workflows stay separate."""
import json
from pathlib import Path
from unittest.mock import Mock

import pytest

from evaluation import run_comparison as comparison


@pytest.fixture
def runs(monkeypatch):
    calls = []

    def adaptive(arguments):
        calls.append(('adaptive', arguments))
        directory = Path(arguments[arguments.index('--reports-dir') + 1])
        directory.mkdir()
        (directory / 'research_state_test.json').write_text(json.dumps({
            'research_question': arguments[arguments.index('--question') + 1],
            'execution': {'status': 'coverage_met', 'api_calls': 9},
            'draft_report': 'Adaptive assessment report',
        }))
        return 0

    def baseline(question, directory, **kwargs):
        calls.append(('baseline', question, kwargs))
        directory.mkdir()
        state = {'execution': {'status': 'completed', 'api_calls': 2},
                 'verification': {'mechanical_checks_passed': True}}
        (directory / 'state.json').write_text(json.dumps(state))
        (directory / 'report.md').write_text('Baseline report')
        return state

    monkeypatch.setattr(comparison, 'run_adaptive', adaptive)
    monkeypatch.setattr(comparison, 'run_baseline', baseline)
    return calls


def invoke(tmp_path, *extra):
    return comparison.main(['--question', '  Same exact question?  ', '--output-dir',
                            str(tmp_path / 'pair'), *extra])


def manifest(tmp_path):
    return json.loads((tmp_path / 'pair' / 'comparison.json').read_text())


def test_matching_inputs_separate_outputs_and_manifest(tmp_path, runs):
    assert invoke(tmp_path, '--min-citations', '5', '--year-from', '2020',
                  '--year-to', '2025', '--max-api-calls', '12', '--max-tokens', '9000',
                  '--max-results-per-query', '2', '--max-iterations', '2') == 0
    assert [call[0] for call in runs] == ['adaptive', 'baseline']
    arguments = runs[0][1]
    question, options = runs[1][1:]
    assert question == 'Same exact question?'
    assert arguments[arguments.index('--question') + 1] == question
    assert '--structured-input' in arguments
    config = options['config']
    for name in ('min_citations', 'year_from', 'year_to', 'max_api_calls',
                 'max_tokens', 'max_results_per_query'):
        assert int(arguments[arguments.index('--' + name.replace('_', '-')) + 1]) == getattr(config, name)
    assert options['queries'] == [question]
    saved = manifest(tmp_path)
    assert saved['runs']['adaptive']['status'] == 'coverage_met'
    assert saved['runs']['baseline']['status'] == 'completed'
    assert saved['runs']['adaptive']['execution']['api_calls'] == 9
    assert saved['finished_at']
    assert Path(saved['runs']['adaptive']['report_path']).read_text() == 'Adaptive assessment report'
    assert Path(saved['runs']['baseline']['report_path']).read_text() == 'Baseline report'
    assert Path(saved['runs']['adaptive']['human_review_path']).name == 'human_review.csv'
    assert Path(saved['runs']['adaptive']['human_review_path']).is_file()


def test_existing_adaptive_review_annotations_are_preserved(tmp_path):
    directory = tmp_path / 'adaptive'
    directory.mkdir()
    (directory / 'research_state_test.json').write_text(json.dumps({
        'execution': {'status': 'coverage_met'}, 'assessment_results': {}}))
    review = directory / 'human_review.csv'
    review.write_text('Existing annotations')
    result = comparison._adaptive_outputs(directory)
    assert result['human_review_path'] == str(review)
    assert review.read_text() == 'Existing annotations'


def test_predefined_queries_only_affect_baseline(tmp_path, runs):
    invoke(tmp_path, '--query', 'first search', '--query', 'second search')
    assert runs[1][2]['queries'] == ['first search', 'second search']
    assert '--query' not in runs[0][1]


@pytest.mark.parametrize('extra', [
    ['--max-iterations', '0'], ['--max-api-calls', '1'], ['--min-citations', '-1'],
    ['--year-from', '2025', '--year-to', '2020'], ['--query', '   '],
    ['--max-results-per-query', '101'],
])
def test_invalid_settings_rejected_before_runs(tmp_path, runs, extra):
    with pytest.raises(SystemExit):
        invoke(tmp_path, *extra)
    assert runs == []
    assert not (tmp_path / 'pair').exists()


def test_existing_comparison_is_never_overwritten(tmp_path, runs):
    invoke(tmp_path)
    before = (tmp_path / 'pair' / 'comparison.json').read_bytes()
    with pytest.raises(SystemExit):
        invoke(tmp_path)
    assert len(runs) == 2
    assert (tmp_path / 'pair' / 'comparison.json').read_bytes() == before


def test_adaptive_failure_still_runs_baseline(tmp_path, runs, monkeypatch):
    def fail(arguments):
        directory = Path(arguments[arguments.index('--reports-dir') + 1])
        directory.mkdir()
        (directory / 'failed_research_state_test.json').write_text(json.dumps({
            'state': {'execution': {'status': 'failed'}},
            'failure': {'stage': 'controller', 'type': 'RuntimeError'},
        }))
        raise RuntimeError('Private error detail')
    monkeypatch.setattr(comparison, 'run_adaptive', fail)
    assert invoke(tmp_path) == 1
    saved = manifest(tmp_path)
    assert saved['runs']['adaptive']['failure']['stage'] == 'controller'
    assert saved['runs']['baseline']['status'] == 'completed'
    assert 'Private error detail' not in json.dumps(saved)


def test_corrupt_adaptive_output_still_runs_baseline(tmp_path, runs, monkeypatch):
    def fail(arguments):
        directory = Path(arguments[arguments.index('--reports-dir') + 1])
        directory.mkdir()
        (directory / 'research_state_test.json').write_text('invalid json')
        return 0
    monkeypatch.setattr(comparison, 'run_adaptive', fail)
    assert invoke(tmp_path) == 1
    assert manifest(tmp_path)['runs']['baseline']['status'] == 'completed'


def test_baseline_failure_preserves_adaptive_result(tmp_path, runs, monkeypatch):
    monkeypatch.setattr(comparison, 'run_baseline', Mock(side_effect=RuntimeError('failure')))
    assert invoke(tmp_path) == 1
    saved = manifest(tmp_path)
    assert saved['runs']['adaptive']['status'] == 'coverage_met'
    assert saved['runs']['baseline']['status'] == 'failed'


def test_interrupt_does_not_launch_second_workflow(tmp_path, runs, monkeypatch):
    monkeypatch.setattr(comparison, 'run_adaptive', Mock(side_effect=KeyboardInterrupt))
    baseline = Mock()
    monkeypatch.setattr(comparison, 'run_baseline', baseline)
    assert invoke(tmp_path) == 130
    baseline.assert_not_called()
    saved = manifest(tmp_path)
    assert saved['runs']['adaptive']['status'] == 'interrupted'
    assert saved['runs']['baseline']['status'] == 'skipped'


def test_check_dois_not_forwarded_by_default(tmp_path, runs):
    invoke(tmp_path)
    assert '--check-dois' not in runs[0][1]


def test_check_dois_forwarded_to_adaptive_once_when_given(tmp_path, runs):
    invoke(tmp_path, '--check-dois')
    assert runs[0][1].count('--check-dois') == 1


def test_check_dois_leaves_baseline_call_unchanged(tmp_path, runs):
    invoke(tmp_path)
    without = runs[1][2]
    runs.clear()
    comparison.main(['--question', '  Same exact question?  ', '--output-dir',
                     str(tmp_path / 'pair_dois'), '--check-dois'])
    assert runs[1][2] == without


RATES = {'--input-usd-per-million': '0.15', '--output-usd-per-million': '0.6',
         '--retrieval-usd-per-call': '0.001'}


def test_no_rate_flags_forwarded_or_set_by_default(tmp_path, runs):
    invoke(tmp_path)
    assert not any(flag in runs[0][1] for flag in RATES)
    config = runs[1][2]['config']
    assert (config.input_usd_per_million, config.output_usd_per_million,
            config.retrieval_usd_per_call) == (None, None, None)


@pytest.mark.parametrize('flag, value', RATES.items())
def test_each_rate_flag_forwarded_once_with_its_value(tmp_path, runs, flag, value):
    invoke(tmp_path, flag, value)
    arguments = runs[0][1]
    assert arguments.count(flag) == 1
    assert float(arguments[arguments.index(flag) + 1]) == float(value)


def test_same_rates_reach_both_systems(tmp_path, runs):
    invoke(tmp_path, *[item for pair in RATES.items() for item in pair])
    arguments, config = runs[0][1], runs[1][2]['config']
    for flag in RATES:
        name = flag[2:].replace('-', '_')
        assert float(arguments[arguments.index(flag) + 1]) == getattr(config, name)


def test_baseline_gets_no_adaptive_only_setting(tmp_path, runs):
    invoke(tmp_path, '--max-iterations', '2', '--check-dois')
    options = runs[1][2]
    assert set(options) == {'queries', 'config'}
    assert options['queries'] == ['Same exact question?']
    dumped = options['config'].model_dump()
    assert 'max_iterations' not in dumped and 'check_dois' not in dumped


def test_baseline_max_results_changes_baseline_config_only(tmp_path, runs):
    def adaptive_arguments_without_reports_dir():
        arguments = runs[-2][1]
        index = arguments.index('--reports-dir')
        return arguments[:index] + arguments[index + 2:]

    invoke(tmp_path, '--max-results-per-query', '3')
    shared_only = adaptive_arguments_without_reports_dir()
    comparison.main(['--question', '  Same exact question?  ', '--output-dir', str(tmp_path / 'pair_b'),
                     '--max-results-per-query', '3', '--baseline-max-results-per-query', '20'])
    assert runs[-1][2]['config'].max_results_per_query == 20
    assert adaptive_arguments_without_reports_dir() == shared_only


def test_baseline_max_results_defaults_to_shared_value(tmp_path, runs):
    invoke(tmp_path, '--max-results-per-query', '2')
    assert runs[1][2]['config'].max_results_per_query == 2


def test_max_iterations_reaches_adaptive_arguments(tmp_path, runs):
    invoke(tmp_path, '--max-iterations', '2')
    arguments = runs[0][1]
    assert arguments[arguments.index('--max-iterations') + 1] == '2'

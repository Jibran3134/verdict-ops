import copy

import pytest

from jobs.package_verdict_inference import make_notebook, resolved_idea


def cases():
    a = {'idea_id': 'verdict-v1-fixture-a', 'split': 'tuning',
         'idea': {'title': 'Fixture lab A', 'description': 'Build a local fixture lab without executing user code.',
                  'estimated_hours': 20}, 'human_verdict': 'GO'}
    b = {'idea_id': 'verdict-v1-fixture-b', 'split': 'tuning',
         'idea': {'title': 'Fixture lab B', 'description': 'Build the same lab, plus a comparison view.',
                  'estimated_hours': 35}, 'human_verdict': 'PIVOT'}
    return a, b


def test_explicit_scope_reference_is_resolved_without_answers_or_mutating_review():
    a, b = cases()
    before = copy.deepcopy(b)
    idea, baseline = resolved_idea(b, {a['idea_id']: a, b['idea_id']: b})
    assert a['idea']['description'] in idea.description and idea.estimated_hours == 35
    assert baseline == a['idea_id'] and b == before
    assert 'GO' not in idea.description and 'PIVOT' not in idea.description


def test_scope_reference_never_crosses_the_tuning_evaluation_split():
    a, b = cases()
    a['split'] = 'evaluation'
    with pytest.raises(ValueError, match='same case family/split'):
        resolved_idea(b, {a['idea_id']: a, b['idea_id']: b})


def test_notebook_uses_the_requested_archive_name_and_only_compilable_python():
    notebook = make_notebook('verdict-calibration-inference-v2.zip')
    for cell in notebook['cells']:
        if cell['cell_type'] == 'code':
            text = ''.join(cell['source'])
            compile(text, '<notebook>', 'exec')
            assert 'verdict-calibration-inference-v1' not in text

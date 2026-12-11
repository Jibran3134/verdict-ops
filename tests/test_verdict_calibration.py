import copy

import pytest

from app.verdict import load_config
from jobs.calibrate_verdict import select_config
from jobs.evaluate import verdict_evaluation


def case(verdict_input, label, split='tuning'):
    return {'input': verdict_input.model_dump(mode='json'), 'human_verdict': label, 'split': split}


def test_selection_cannot_consume_held_out_labels(verdict_input):
    with pytest.raises(ValueError, match='tuning cases only'):
        select_config([case(verdict_input, 'GO', 'evaluation')], load_config())


def test_ties_keep_initial_rules_instead_of_inventing_improvement(verdict_input):
    baseline = load_config()
    chosen, trials = select_config([case(verdict_input, 'GO')], baseline)
    assert chosen == baseline and len(trials) == 27


def test_human_hours_judgment_does_not_change_required_gate_order(verdict_input):
    verdict_input.gates.independent_sources = 1
    verdict_input.gates.platforms = 1
    verdict_input.gates.estimated_hours = 120
    sample = case(verdict_input, 'NO-GO')
    original = copy.deepcopy(sample)
    chosen, _ = select_config([sample], load_config())
    metrics = verdict_evaluation([sample], chosen)
    assert metrics['confusion_matrix']['NO-GO']['INSUFFICIENT_EVIDENCE'] == 1
    assert sample == original

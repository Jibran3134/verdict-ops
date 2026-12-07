import json

import pytest

from jobs.finetune.predict_verdict_inputs import load_inputs, validated_score


def row():
    return {'example_id': 'verdict-v1-fixture-a:demand_pain', 'idea_id': 'verdict-v1-fixture-a',
            'dimension': 'demand_pain', 'evidence_ids': ['fixture#c0'],
            'messages': [{'role': 'system', 'content': 'Fixture rubric'},
                         {'role': 'user', 'content': '{"idea":{"title":"Fixture"}}'}]}


@pytest.mark.parametrize('leak', ['assistant', 'top_level', 'context'])
def test_human_reference_answers_never_enter_the_inference_protocol(tmp_path, leak):
    record = row()
    if leak == 'assistant':
        record['messages'].append({'role': 'assistant', 'content': '{"verdict":"GO"}'})
    elif leak == 'top_level':
        record['human_verdict'] = 'GO'
    else:
        record['messages'][1]['content'] = '{"idea":{"human_reason":"Reference judgment"}}'
    path = tmp_path / 'inputs.jsonl'
    path.write_text(json.dumps(record), encoding='utf-8')
    with pytest.raises(ValueError, match='reference|Reference'):
        load_inputs(path)


@pytest.mark.parametrize('changes', [
    {'evidence_ids': ['invented#c0']}, {'dimension': 'learning'},
    {'score': None, 'confidence': 0.7}, {'score': None, 'confidence': 0, 'evidence_ids': ['fixture#c0']},
    {'verdict': 'GO'},
])
def test_invalid_model_outputs_are_not_repaired_into_success(changes):
    result = {'dimension': 'demand_pain', 'score': 3, 'confidence': 0.7,
              'evidence_ids': ['fixture#c0'], 'reason': 'Fixture support', **changes}
    with pytest.raises(ValueError):
        validated_score(json.dumps(result), row())


def test_clean_numeric_and_null_outputs_remain_distinct():
    for score, confidence, ids in [(3, 0.7, ['fixture#c0']), (None, 0, [])]:
        value, assessment = validated_score(json.dumps({'dimension': 'demand_pain', 'score': score,
            'confidence': confidence, 'evidence_ids': ids, 'reason': 'Fixture assessment'}), row())
        assert value['score'] == score and assessment == {}

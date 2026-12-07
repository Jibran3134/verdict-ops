"""Tune M11 on reviewed tuning cases, then evaluate once on separate held-out families."""

import argparse
import copy
import hashlib
import json
from pathlib import Path

from app.agents import GROUPS, feature_scores
from app.schemas import DIMENSIONS, DimensionScore, GateInputs, IdeaInput, Profile, VerdictInput
from app.verdict import decide, load_config
from jobs.evaluate import verdict_evaluation
from jobs.finetune.predict_verdict_inputs import validated_score


def assemble(cases, contexts, predictions):
    context_map = {c['idea_id']: c for c in contexts}
    expected = {c['idea_id'] + ':' + d.value for c in cases for d in DIMENSIONS}
    predicted = {p['example_id']: p for p in predictions}
    if len(predicted) != len(predictions) or set(predicted) != expected:
        raise ValueError('Need exactly one completed prediction record for every case/dimension; preserve partial runs')
    result, failures = [], []
    for case in cases:
        context = context_map[case['idea_id']]
        evidence = context['evidence']
        allowed = [e['evidence_id'] for e in evidence[:6]]
        scores, assessments = {}, {}
        idea, profile = IdeaInput.model_validate(context['idea']), Profile.model_validate(context['profile'])
        for dimension in DIMENSIONS:
            key = case['idea_id'] + ':' + dimension.value
            record = predicted[key]
            if record['status'] == 'valid':
                valid, assessment = validated_score(json.dumps({**record['score'],
                    'assessment': record.get('assessment') or {}}), {'dimension': dimension.value, 'evidence_ids': allowed})
                score = DimensionScore.model_validate(valid)
            else:
                score = DimensionScore(dimension=dimension, reason='Invalid model output after bounded retries.',
                                       model='scorer-natural-v4-unavailable')
                assessment = {}
                failures.append(key)
            if assessment.get('risk_blocker') or assessment.get('duplicate_product'):
                claim = ' '.join(str(assessment.get('claim') or '').lower().split())
                supported = bool(claim) and any(claim in ' '.join(e['quote'].lower().split())
                    for e in evidence if e['evidence_id'] in score.evidence_ids)
                if not supported:
                    assessment = {}
            scores[dimension.value], assessments[dimension.value] = score, assessment
        for group in GROUPS:
            for feature in feature_scores(group, idea, profile, evidence)['scores']:
                scores[feature['dimension']].features = feature['features']
        gates = GateInputs(independent_sources=len({e['independent_key'] for e in evidence}),
            platforms=len({e['source'] for e in evidence}), estimated_hours=idea.estimated_hours,
            available_hours=profile.available_hours, risk_assessed=scores['risk'].score is not None,
            duplicate_assessed=all(scores[d].score is not None for d in ('competition', 'differentiation')),
            risk_blocker=assessments['risk'].get('risk_blocker'),
            duplicate_product=next((assessments[d]['duplicate_product'] for d in ('competition', 'differentiation')
                                    if assessments[d].get('duplicate_product')), None))
        payload = VerdictInput(scores=[scores[d.value] for d in DIMENSIONS], gates=gates, goal=profile.goal)
        result.append({'idea_id': case['idea_id'], 'group_id': case['group_id'], 'split': case['split'],
                       'input': payload.model_dump(mode='json'), 'human_verdict': case['human_verdict'],
                       'human_reason': case['human_reason'], 'review_provenance': case['review_provenance']})
    return result, failures


def candidate_configs(baseline):
    weights = [baseline['weights']['course_project'], [10, 10, 15, 40, 10, 15], [15, 10, 15, 30, 10, 20]]
    for go in (65, 70, 75):
        for no in (45, 50, 55):
            for course in weights:
                config = copy.deepcopy(baseline)
                config.update(T_go=go, T_no=no)
                config['weights']['course_project'] = course.copy()
                yield config


def select_config(tuning_cases, baseline):
    if not tuning_cases or any(c['split'] != 'tuning' for c in tuning_cases):
        raise ValueError('Configuration selection accepts tuning cases only')
    trials = []
    for config in candidate_configs(baseline):
        metrics = verdict_evaluation(tuning_cases, config)
        distance = abs(config['T_go'] - baseline['T_go']) + abs(config['T_no'] - baseline['T_no'])
        distance += sum(abs(a - b) for a, b in zip(config['weights']['course_project'], baseline['weights']['course_project']))
        rank = (metrics['unsafe_go_count'], -metrics['agreement'], distance)
        trials.append({'config': config, 'metrics': metrics, 'distance': distance, 'rank': rank})
    selected = min(trials, key=lambda r: r['rank'])
    return selected['config'], trials


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('review', type=Path)
    parser.add_argument('predictions', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--contexts', type=Path, help='case-contexts.json from the exact inference handoff')
    args = parser.parse_args()
    if args.output.exists():
        parser.error('Preserve existing experiment outputs; choose a new folder')
    cases = json.loads((args.review / 'cases.json').read_text(encoding='utf-8'))
    context_path = args.contexts or args.review / 'inference-handoff/case-contexts.json'
    contexts = json.loads(context_path.read_text(encoding='utf-8'))
    inference_manifest = json.loads((context_path.parent / 'manifest.json').read_text(encoding='utf-8'))
    settings = json.loads(args.predictions.with_suffix('.settings.json').read_text(encoding='utf-8'))
    if settings['inputs_sha256'] != inference_manifest['inputs_sha256']:
        parser.error('Predictions belong to a different case/context snapshot')
    predictions = [json.loads(line) for line in args.predictions.read_text(encoding='utf-8').splitlines() if line.strip()]
    rows, failures = assemble(cases, contexts, predictions)
    tuning, evaluation = ([r for r in rows if r['split'] == split] for split in ('tuning', 'evaluation'))
    if not evaluation or {r['group_id'] for r in tuning} & {r['group_id'] for r in evaluation}:
        parser.error('Need separate nonempty evaluation families')
    baseline = load_config()
    selected, trials = select_config(tuning, baseline)
    if selected != baseline:
        selected = copy.deepcopy(selected)
        selected['version'] = baseline['version'] + '-verdict-calibrated-v1'
    args.output.mkdir(parents=True)
    # Freeze the selected configuration before computing any held-out metrics.
    frozen = {'selected': selected, 'baseline': baseline, 'tuning_trials': trials,
              'tuning_inputs_sha256': hashlib.sha256(json.dumps(tuning, sort_keys=True).encode()).hexdigest(),
              'selection_rule': 'Minimize unsafe NO-GO-to-GO errors, maximize agreement, then minimize change',
              'gates': 'Required gate order/thresholds, confidence and floors are unchanged',
              'held_out_labels_used_for_selection': False}
    (args.output / 'selection.json').write_text(json.dumps(frozen, indent=2), encoding='utf-8')
    report = {'scope': 'Fixed-evidence model + M11 evaluation; not full live retrieval/UI acceptance',
              'tuning': {'before': verdict_evaluation(tuning, baseline), 'after': verdict_evaluation(tuning, selected)},
              'evaluation': {'before': verdict_evaluation(evaluation, baseline), 'after': verdict_evaluation(evaluation, selected)},
              'invalid_model_outputs_after_retry': failures, 'weight_fitting_performed': False,
              'limitations': ['Small case bank; candidate-source counts are not semantic corroboration.',
                  'Human references include intentional disagreement with evidence-first gating.',
                  'Some human rationales use starting-rule score estimates; labels are not fully independent of those presets.',
                  'Unavailable sources were omitted transparently; GPU arithmetic differs from CPU serving.']}
    (args.output / 'comparison.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    (args.output / 'verdict-labels-with-inputs.json').write_text(json.dumps(rows, indent=2), encoding='utf-8')
    (args.output / 'selected-config.json').write_text(json.dumps(selected, indent=2), encoding='utf-8')
    outcomes = [{'idea_id': r['idea_id'], 'split': r['split'], 'human_verdict': r['human_verdict'],
                 'before': decide(VerdictInput.model_validate(r['input']), baseline),
                 'after': decide(VerdictInput.model_validate(r['input']), selected)} for r in rows]
    (args.output / 'case-results.json').write_text(json.dumps(outcomes, indent=2), encoding='utf-8')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()

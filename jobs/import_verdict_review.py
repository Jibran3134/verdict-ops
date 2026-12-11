"""Import attested human verdicts without inventing model inputs or source verification."""

import argparse
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from openpyxl import load_workbook

from app.schemas import IdeaInput, Profile

LABELS = {'GO', 'PIVOT', 'NO-GO', 'INSUFFICIENT_EVIDENCE'}


def import_review(workbook_path: Path, output: Path, scorer_path: Path):
    if output.exists():
        raise ValueError('Output exists; preserve it and choose a fresh snapshot')
    original = workbook_path.read_bytes()
    book = load_workbook(workbook_path, read_only=True, data_only=True)
    sources = {}
    per_case = {}
    for row in book['Evidence'].iter_rows(min_row=2, values_only=True):
        if not row[0]:
            continue
        case_id, evidence_id, platform, name, url, context = row[:6]
        note = row[6] if len(row) > 6 else None
        if not all((case_id, evidence_id, platform, name, url, context)):
            raise ValueError(f'Incomplete evidence row for {case_id}')
        if not str(url).startswith('https://'):
            raise ValueError(f'Expected HTTPS source for {evidence_id}')
        source = {'evidence_id': str(evidence_id), 'source': str(platform), 'name': str(name),
                  'url': str(url), 'workbook_context': str(context), 'provenance_note': note,
                  'verification_status': 'pending_source_verification',
                  'context_kind': 'user-supplied paraphrase or excerpt; not a verified runtime quotation'}
        previous = sources.get(str(evidence_id))
        if previous and any(previous[key] != source[key] for key in ('source', 'name', 'url', 'workbook_context')):
            raise ValueError(f'Conflicting definitions for evidence ID {evidence_id}')
        sources[str(evidence_id)] = source
        per_case.setdefault(str(case_id), set()).add(str(evidence_id))
    cases, excluded, seen = [], [], set()
    for row in book['Verdicts'].iter_rows(min_row=2, values_only=True):
        if not row[0]:
            continue
        case_id, split, title, description, goal, hours, weeks, effort, label, reason, decision, ids, overlap = row[:13]
        case_id = str(case_id).strip()
        if case_id in seen or not re.fullmatch(r'verdict-v1-[a-z0-9-]+-[ab]', case_id):
            raise ValueError(f'Invalid or duplicate case ID: {case_id}')
        seen.add(case_id)
        if decision == 'Exclude/revise':
            excluded.append({'idea_id': case_id, 'human_verdict': label, 'human_reason': reason,
                             'case_decision': decision, 'overlap_review': overlap})
            continue
        if decision != 'Accept case' or label not in LABELS or not str(reason or '').strip():
            raise ValueError(f'Missing accepted human verdict/reason for {case_id}')
        if split not in ('tuning', 'evaluation'):
            raise ValueError(f'Unknown split for {case_id}')
        reference_ids = [value.strip() for value in str(ids or '').replace('\n', ',').split(',') if value.strip()]
        if not reference_ids or len(set(reference_ids)) != len(reference_ids):
            raise ValueError(f'Missing or duplicate evidence IDs for {case_id}')
        if not set(reference_ids) <= per_case.get(case_id, set()):
            raise ValueError(f'Dangling evidence ID for {case_id}')
        profile = Profile(hours_per_week=hours, weeks_available=weeks, goal=goal)
        idea = IdeaInput(title=title, description=description, estimated_hours=effort,
                         required_skills=['python'], max_steps=100, max_tokens=100000)
        family = case_id.removeprefix('verdict-v1-').rsplit('-', 1)[0]
        cases.append({'idea_id': case_id, 'group_id': 'verdict-v1:' + family, 'split': split,
                      'idea': idea.model_dump(), 'profile': profile.model_dump(),
                      'available_hours': profile.available_hours, 'evidence_ids': reference_ids,
                      'human_verdict': label, 'human_reason': str(reason).strip(),
                      'case_decision': decision, 'overlap_review': overlap,
                      'case_origin': 'Reviewed workbook; proposal/profile/effort conditions remain hypotheses',
                      'review_provenance': 'User confirmed completing verdict calibration review in chat',
                      'model_input_status': 'pending_actual_system_run'})
    book.close()
    if not cases or not all(any(c['split'] == split for c in cases) for split in ('tuning', 'evaluation')):
        raise ValueError('Need accepted cases in tuning and evaluation to measure separately')
    tune = {c['group_id'] for c in cases if c['split'] == 'tuning'}
    evaluation = {c['group_id'] for c in cases if c['split'] == 'evaluation'}
    if tune & evaluation:
        raise ValueError('Case-family leakage between tuning and evaluation')
    scorer = [json.loads(line) for line in scorer_path.read_text(encoding='utf-8').splitlines() if line.strip()]
    if {c['idea_id'] for c in cases} & {r['idea_id'] for r in scorer}:
        raise ValueError('Verdict idea ID overlaps the scorer dataset')
    if {c['idea']['title'].casefold() for c in cases} & {r['idea']['title'].casefold() for r in scorer}:
        raise ValueError('Verdict title overlaps the scorer dataset')
    relevant = sorted({i for c in cases for i in c['evidence_ids']})
    manifest = {'workbook_sha256': hashlib.sha256(original).hexdigest(), 'accepted_cases': len(cases),
                'excluded_cases': len(excluded), 'families': len(tune | evaluation),
                'splits': dict(Counter(c['split'] for c in cases)),
                'human_verdicts': dict(Counter(c['human_verdict'] for c in cases)),
                'sources': len(relevant),
                'source_verification': 'pending; workbook web IDs are not runtime KB card IDs',
                'scorer_dataset_sha256': hashlib.sha256(scorer_path.read_bytes()).hexdigest(),
                'separation': 'IDs/titles and tuning/evaluation families checked; semantic overlap reviewed in workbook',
                'gate_order_note': 'Preserve evidence-first course gates; human disagreements are measured, not silently relabeled',
                'status': 'human_verdicts_imported; source_capture_and_system_predictions_pending',
                'weight_fitting_performed': False}
    assert workbook_path.read_bytes() == original, 'Workbook must remain byte-for-byte unchanged'
    output.mkdir(parents=True)
    for name, data in [('cases.json', cases), ('sources.json', [sources[i] for i in relevant]),
                       ('excluded-cases.json', excluded), ('manifest.json', manifest)]:
        (output / name).write_text(json.dumps(data, indent=2) + '\n', encoding='utf-8')
    return manifest


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('workbook', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--scorer', type=Path, default=Path('data/training/scorer-natural-v4-reviewed/annotations.jsonl'))
    parser.add_argument('--user-confirmed', action='store_true')
    args = parser.parse_args()
    if not args.user_confirmed:
        parser.error('Require the actual user completion confirmation')
    print(json.dumps(import_review(args.workbook, args.output, args.scorer), indent=2))


if __name__ == '__main__':
    main()

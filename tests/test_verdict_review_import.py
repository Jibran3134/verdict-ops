import json

import pytest
from openpyxl import Workbook, load_workbook

from jobs.import_verdict_review import import_review


@pytest.fixture
def review(tmp_path):
    path = tmp_path / 'review.xlsx'
    book = Workbook()
    sheet = book.active
    sheet.title = 'Verdicts'
    sheet.append(['ID', 'Split', 'Title', 'Description', 'Goal', 'Hours', 'Weeks', 'Effort',
                  'Verdict', 'Reason', 'Decision', 'IDs', 'Overlap'])
    for ident, split, decision, label in [
        ('alpha-a', 'tuning', 'Accept case', 'GO'),
        ('beta-a', 'evaluation', 'Accept case', 'INSUFFICIENT_EVIDENCE'),
        ('gamma-a', 'evaluation', 'Exclude/revise', 'NO-GO')
    ]:
        sheet.append(['verdict-v1-' + ident, split, 'Fixture ' + ident,
                      'Hypothetical fixture context for an importer guard test.',
                      'course_project', 10, 4, 20, label, 'Fixture judgment, not real human evidence.',
                      decision, 'fixture#c0', 'Fixture overlap check'])
    source = book.create_sheet('Evidence')
    source.append(['Case', 'ID', 'Platform', 'Name', 'URL', 'Context', 'Note'])
    for ident in ('alpha-a', 'beta-a', 'gamma-a'):
        source.append(['verdict-v1-' + ident, 'fixture#c0', 'fixture', 'Fixture source',
                       'https://example.invalid/fixture', 'Unit-test source, not a public capture.', 'Fixture'])
    book.save(path)
    scorer = tmp_path / 'scorer.jsonl'
    scorer.write_text(json.dumps({'idea_id': 'training-only', 'idea': {'title': 'Separate scorer fixture'}}))
    return path, tmp_path / 'export', scorer


def test_import_preserves_labels_exclusions_and_workbook_bytes(review):
    workbook, output, scorer = review
    before = workbook.read_bytes()
    manifest = import_review(workbook, output, scorer)
    cases = json.loads((output / 'cases.json').read_text())
    assert [c['human_verdict'] for c in cases] == ['GO', 'INSUFFICIENT_EVIDENCE']
    assert manifest['accepted_cases'] == 2 and manifest['excluded_cases'] == 1
    assert all(c['model_input_status'] == 'pending_actual_system_run' for c in cases)
    assert workbook.read_bytes() == before


@pytest.mark.parametrize('column,value,error', [
    (9, None, 'Missing accepted human verdict'),
    (12, 'unknown#c0', 'Dangling evidence ID'),
    (1, 'verdict-v1-alpha-b', 'Case-family leakage'),
])
def test_invalid_or_leaking_review_does_not_create_an_export(review, column, value, error):
    workbook, output, scorer = review
    book = load_workbook(workbook)
    book['Verdicts'].cell(3, column).value = value
    if column == 1:
        book['Evidence'].cell(3, 1).value = value
    book.save(workbook)
    with pytest.raises(ValueError, match=error):
        import_review(workbook, output, scorer)
    assert not output.exists()

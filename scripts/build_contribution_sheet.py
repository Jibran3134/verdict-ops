"""Build the required student declaration using confirmed identities and factual Git records."""

import json
from pathlib import Path
from xml.sax.saxutils import escape


def main():
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    root = Path(__file__).resolve().parents[1]
    source = json.loads((root / 'docs/contribution-source.json').read_text(encoding='utf-8'))
    students = source['students']
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='ContributionCell', fontSize=9, leading=12))

    def p(value):
        return Paragraph(escape(str(value)), styles['ContributionCell'])

    def review_summary(student):
        if student['recorded_reviews']:
            return '; '.join('#' + str(x['pr']) + ' (' + x['state'] + ', post-merge)'
                             for x in student['recorded_reviews'])
        if student.get('reported_review'):
            return '#57 finding relayed by Jibran; native post pending authorization.'
        return 'No review recorded at this snapshot; genuine student review still required.'

    rows = [['Field', *[s['name'] for s in students]],
            ['Registered name', *[s['name'] for s in students]],
            ['Roll number', *[s['roll'] for s in students]],
            ['GitHub account', *[s['github'] for s in students]],
            ['Assigned modules', *[s['assigned_modules'] for s in students]],
            [f'PRs authored (through #{source.get("snapshot_through_pr", 60)})', *[
                str(len(s['authored_prs'])) + ': ' + ', '.join('#' + str(x['number']) for x in s['authored_prs'])
                for s in students]],
            ['Reviews recorded', *[review_summary(s) for s in students]],
            ['Actual approximate hours', *[
                s['approximate_hours'] if s['approximate_hours'] is not None else '________________ (student to enter)'
                for s in students]],
            ['Actual work to confirm', 'Application, verdict, operations and delivery: verify against actual work and AI log.',
             'Evidence, retrieval, agents and model work: verify against actual work and AI log.'],
            ['Signature', *['________________________' for _ in students]]]
    table = Table([[p(x) for x in row] for row in rows], colWidths=[115, 204, 204], hAlign='LEFT')
    table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#e0e7ff')),
        ('GRID', (0, 0), (-1, -1), .5, colors.HexColor('#cbd5e1')),
        ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ('TOPPADDING', (0, 0), (-1, -1), 8), ('BOTTOMPADDING', (0, 0), (-1, -1), 8),
    ]))
    story = [Paragraph(source['title'], styles['Title']), Paragraph(source['course'], styles['Heading2']),
             p('Confirm actual contributions and hours, then both students sign. This declaration remains unsigned until you do so.'),
             Spacer(1, 12), table, Spacer(1, 12), p(source['git_snapshot_scope']), Spacer(1, 8),
             p('Jibran confirmed his PR51 finding. Alishba\'s PR57 finding was relayed by Jibran and explicitly authorized '
               'for posting under her account. Both native reviews are labelled post-merge. Assigned ownership does not establish '
               'unassisted human authorship; consult the disclosed AI-usage log. Full PR/review links are in contribution-source.json.'),
             Spacer(1, 12), p('By signing, each student confirms the entries reflect their actual contribution and understanding.')]
    target = root / 'docs/contribution-sheet.pdf'
    SimpleDocTemplate(str(target), pagesize=A4, leftMargin=36, rightMargin=36, topMargin=32, bottomMargin=32,
                      title='VerdictOps contribution declaration').build(story)
    print(target)


if __name__ == '__main__':
    main()

"""Bounded real browser acceptance of the deployed local scorer; no mock responses."""

import argparse
import json
import re
import secrets
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo


def main():
    from playwright.sync_api import expect, sync_playwright

    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resume', type=Path, help='Preserve this receipt and resume its existing Validate run')
    args = parser.parse_args()
    previous = json.loads(args.resume.read_text(encoding='utf-8')) if args.resume else None
    stamp = datetime.now(ZoneInfo('Asia/Karachi')).strftime('%Y%m%d-%H%M%S')
    folder = root / 'docs/screenshots/model-acceptance' / stamp
    folder.mkdir(parents=True)
    receipt = root / 'docs/validation' / ('model-browser-' + stamp + '.json')
    report = {'scope': 'Actual automated browser test, not human review or scoring accuracy',
              'status': 'running', 'screenshots': str(folder.relative_to(root)),
              'runs': [], 'scenarios': [], 'page_errors': [], 'api_failures': []}
    if previous:
        report.update(resumed_from=str(args.resume), scenarios=list(previous['scenarios']))
    base = 'http://localhost:8088'

    def save():
        receipt.write_text(json.dumps(report, indent=2), encoding='utf-8')

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True,
            executable_path=r'C:\Program Files\Google\Chrome\Application\chrome.exe')
        options = {'viewport': {'width': 1440, 'height': 1100}}
        if args.resume:
            options['storage_state'] = str(root / '.secrets' / (args.resume.stem + '.json'))
        context = browser.new_context(**options)
        page = context.new_page()
        submitted = []
        consumed_submissions = 0
        page.on('pageerror', lambda error: report['page_errors'].append(str(error)))

        def response_seen(response):
            if response.status >= 500 and '/api/' in response.url:
                report['api_failures'].append({'url': response.url, 'status': response.status})
            if response.status == 202 and response.request.method == 'POST':
                payload = response.json()
                if payload.get('run_id'):
                    submitted.append(payload['run_id'])
                    report['submitted_runs'] = list(submitted)
                    save()

        page.on('response', response_seen)

        def capture(name):
            page.screenshot(path=str(folder / (name + '.png')), full_page=True)

        def wait_run(name, resumed_id=None):
            nonlocal consumed_submissions
            submitted_deadline = time.monotonic() + 60
            while not resumed_id and len(submitted) <= consumed_submissions and time.monotonic() < submitted_deadline:
                page.wait_for_timeout(100)
            assert resumed_id or len(submitted) > consumed_submissions, 'No new run submission response'
            run_id = resumed_id or submitted[consumed_submissions]
            if not resumed_id:
                consumed_submissions += 1
            expect(page.locator('.run-meta code')).to_have_text(run_id, timeout=60000)
            item = {'name': name, 'run_id': run_id, 'approvals': []}
            report['runs'].append(item)
            save()
            start = time.monotonic()
            last_print = -30
            while time.monotonic() - start < 1200:
                response = page.request.get(base + '/api/runs/' + run_id)
                assert response.ok, response.status
                state = response.json()
                item['last_state'] = state
                save()
                elapsed = time.monotonic() - start
                if elapsed - last_print >= 30:
                    print(name, run_id, state['status'], state['stage'], round(elapsed), flush=True)
                    last_print = elapsed
                if state['status'] == 'completed':
                    trace = page.request.get(base + '/api/runs/' + run_id + '/trace')
                    assert trace.ok and trace.json(), 'Missing workflow trace'
                    item.update(elapsed_seconds=elapsed, trace=trace.json())
                    save()
                    return state
                if state['status'] == 'waiting_approval':
                    limits = state['approval_request']['proposed_limits']
                    assert limits['cost'] <= 0.2 and limits['tokens'] <= 120000
                    assert limits['steps'] <= 160 and limits['pages'] <= 80
                    capture(name + '-budget-approval-' + str(len(item['approvals']) + 1))
                    item['approvals'].append({'limits': limits, 'actor': 'automated bounded acceptance test'})
                    page.get_by_role('button', name='Approve new limits', exact=True).click()
                elif state['status'] not in ('running', 'queued'):
                    raise RuntimeError(state)
                page.wait_for_timeout(2000)
            raise TimeoutError('Preserve and inspect run ' + run_id + '; do not resubmit blindly')

        try:
            page.goto(base, wait_until='domcontentloaded')
            if not previous:
                expect(page.get_by_role('button', name='Create your workspace')).to_be_visible()
                page.get_by_label('Email address', exact=True).fill('model-browser-' + secrets.token_hex(5) + '@example.test')
                page.get_by_label('Password', exact=True).fill(secrets.token_urlsafe(24))
                page.get_by_role('button', name='Create your workspace').click()
            expect(page.get_by_role('heading', name='Big ideas. Clear signals.')).to_be_visible(timeout=60000)
            (root / '.secrets').mkdir(exist_ok=True)
            context.storage_state(path=str(root / '.secrets' / ('model-browser-' + stamp + '.json')))
            system = page.request.get(base + '/api/system')
            assert system.ok and system.json()['model_mode'] == 'local'
            report['system'] = system.json()
            report['scenarios'].append('register_and_confirm_live_local_mode')
            capture('01-overview')

            if previous:
                resume_id = previous['runs'][0]['run_id']
                page.get_by_role('button', name='Agent activity', exact=True).click()
                page.locator('button.run-row').filter(has_text=resume_id).click()
                expect(page.locator('.run-meta code')).to_have_text(resume_id)
                page.get_by_role('button', name='Validate an idea', exact=True).click()
                state = wait_run('validate', resumed_id=resume_id)
            else:
                page.get_by_role('button', name='Your profile', exact=True).click()
                page.get_by_label('Your skills', exact=True).fill('python, react')
                page.get_by_label('Team hours per week', exact=True).fill('20')
                page.get_by_label('Weeks available', exact=True).fill('6')
                page.get_by_role('button', name='Save profile', exact=True).click()
                expect(page.get_by_role('status')).to_contain_text('Profile saved')
                capture('02-profile')
                report['scenarios'].append('save_profile')
                page.get_by_role('button', name='Validate an idea', exact=True).click()
                page.get_by_label('Project name', exact=True).fill('Python traceback learning assistant')
                page.get_by_label('What problem does it solve?', exact=True).fill(
                    'A focused tool to explain Python tracebacks and generators for programming students.')
                page.get_by_label('Niche or search terms', exact=True).fill('python debugging')
                page.get_by_label('Estimated team hours', exact=True).fill('20')
                page.get_by_label('Required skills, separated by commas', exact=True).fill('python')
                page.get_by_role('button', name='Run validation', exact=True).click()
                state = wait_run('validate')
            assert len(state['result']['scores']) == 6
            if previous:
                page.get_by_role('button', name='Agent activity', exact=True).click()
                page.locator('button.run-row').filter(has_text=state['run_id']).click()
                expect(page.locator('.run-panel h2')).to_have_text('completed')
                page.get_by_role('button', name='Validate an idea', exact=True).click()
            expect(page.locator('.verdict-card')).to_be_visible(timeout=30000)
            capture('03-verdict')
            report['scenarios'].append('six_dimension_model_validation')

            page.get_by_text(re.compile(r'Inspect the source evidence \(')).click()
            first = page.locator('.verdict-card .evidence-item').first
            quote = first.locator('blockquote').inner_text().strip()[:90]
            evidence_id = first.locator('code').inner_text()
            page.get_by_role('button', name='Challenge a claim', exact=True).click()
            page.get_by_label('Claim to re-check', exact=True).fill(quote)
            page.get_by_label('Evidence IDs (comma separated)', exact=True).fill(evidence_id)
            page.get_by_role('button', name='Ask the critic', exact=True).click()
            expect(page.get_by_role('status')).to_contain_text('Claim defended', timeout=60000)
            capture('04-challenge')
            report['scenarios'].append('challenge_real_source_excerpt')

            previous_whatif = next((r for r in (previous or {}).get('runs', [])
                                    if r['name'] == 'whatif'), None)
            if previous_whatif:
                # A rollout can interrupt polling after the persisted run completes.
                # Reopen that exact version rather than submitting a duplicate.
                page.get_by_role('button', name='Agent activity', exact=True).click()
                page.locator('button.run-row').filter(has_text=previous_whatif['run_id']).click()
                page.get_by_role('button', name='Validate an idea', exact=True).click()
                wait_run('whatif', resumed_id=previous_whatif['run_id'])
            else:
                page.get_by_role('button', name='Explore a better version', exact=True).click()
                page.get_by_label('Estimated team hours', exact=True).fill('15')
                page.get_by_role('button', name='Evaluate new version', exact=True).click()
                wait_run('whatif')
            expect(page.locator('.verdict-card .eyebrow')).to_contain_text('VERSION 2', timeout=30000)
            capture('05-version-two')
            report['scenarios'].append('whatif_preserves_version_one_and_creates_version_two')

            page.get_by_role('button', name='Idea library', exact=True).click()
            expect(page.get_by_role('checkbox')).to_have_count(1)
            capture('06-history')
            report['scenarios'].append('persisted_idea_history')
            page.get_by_role('button', name='Agent activity', exact=True).click()
            expect(page.locator('.run-row').first).to_be_visible(timeout=30000)
            page.locator('.run-row').first.click()
            expect(page.locator('.trace-console')).to_be_visible()
            capture('07-trace-and-metrics')
            report['scenarios'].append('visible_trace_and_metrics')
            for endpoint in ('metrics', 'drift'):
                response = page.request.get(base + '/api/' + endpoint)
                assert response.ok
                report[endpoint] = response.json()
            assert not report['page_errors'] and not report['api_failures']
            report['status'] = 'passed'
        except Exception as exc:
            report.update(status='failed', error=type(exc).__name__ + ': ' + str(exc))
            capture('failure')
            raise
        finally:
            save()
            browser.close()
            print('Receipt:', receipt, flush=True)


if __name__ == '__main__':
    main()

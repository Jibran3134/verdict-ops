"""Real bounded Discover browser acceptance; preserves/resumes the same run."""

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
    parser.add_argument('--resume', type=Path)
    parser.add_argument('--retry-of', type=Path, help='Preserve a failed attempt after its diagnosed cause was fixed')
    parser.add_argument('--storage-state', type=Path, help='Optional ignored synthetic-test session file')
    args = parser.parse_args()
    previous = json.loads(args.resume.read_text()) if args.resume else None
    failed = json.loads(args.retry_of.read_text()) if args.retry_of else None
    if failed:
        assert not previous and failed['status'] == 'failed'
    storage = args.storage_state
    prior_path = args.resume or args.retry_of
    if storage is None and prior_path:
        candidate = root / '.secrets' / (prior_path.stem + '.json')
        storage = candidate if candidate.exists() else None
    if previous and storage is None:
        raise ValueError('Resuming requires the original owner session; preserve the run')
    stamp = datetime.now(ZoneInfo('Asia/Karachi')).strftime('%Y%m%d-%H%M%S')
    folder = root / 'docs/screenshots/discover-model' / stamp
    folder.mkdir(parents=True)
    receipt = root / 'docs/validation' / ('discover-model-' + stamp + '.json')
    report = {'scope': 'Actual automated browser acceptance, not human review or model accuracy',
              'status': 'running', 'screenshots': str(folder.relative_to(root)),
              'resumed_from': str(args.resume) if args.resume else None,
              'retry_of': failed.get('run_id') if failed else None,
              'approvals': [], 'page_errors': [], 'api_failures': [], 'poll_errors': [], 'scenarios': []}

    def save():
        receipt.write_text(json.dumps(report, indent=2), encoding='utf-8')

    with sync_playwright() as p:
        chrome = Path(r'C:\Program Files\Google\Chrome\Application\chrome.exe')
        browser = p.chromium.launch(headless=True, **({'executable_path': str(chrome)} if chrome.exists() else {}))
        context = browser.new_context(storage_state=str(storage) if storage else None,
                                      viewport={'width': 1440, 'height': 1100})
        page = context.new_page()
        base = 'http://localhost:8088'
        page.on('pageerror', lambda error: report['page_errors'].append(str(error)))

        def observe(response):
            if '/api/' in response.url and response.status >= 500:
                report['api_failures'].append({'url': response.url, 'status': response.status})
            if response.request.method == 'POST' and response.url.endswith('/api/discover') and response.status == 202:
                report['run_id'] = response.json()['run_id']
                save()
        page.on('response', observe)

        def capture(name):
            page.screenshot(path=str(folder / (name + '.png')), full_page=True)

        try:
            page.goto(base, wait_until='domcontentloaded')
            if storage is None:
                page.get_by_label('Email address', exact=True).fill('discover-browser-' + secrets.token_hex(5) + '@example.test')
                page.get_by_label('Password', exact=True).fill(secrets.token_urlsafe(24))
                page.get_by_role('button', name='Create your workspace', exact=True).click()
            expect(page.get_by_role('heading', name='Big ideas. Clear signals.')).to_be_visible(timeout=60000)
            system = page.request.get(base + '/api/system')
            assert system.ok and system.json()['model_mode'] == 'local'
            report['system'] = system.json()
            (root / '.secrets').mkdir(exist_ok=True)
            context.storage_state(path=str(root / '.secrets' / ('discover-model-' + stamp + '.json')))
            if storage is None:
                page.get_by_role('button', name='Your profile', exact=True).click()
                page.get_by_label('Your skills', exact=True).fill('python, react')
                page.get_by_label('Team hours per week', exact=True).fill('20')
                page.get_by_label('Weeks available', exact=True).fill('6')
                page.get_by_role('button', name='Save profile', exact=True).click()
                expect(page.get_by_role('status')).to_contain_text('Profile saved')
            profile = page.request.get(base + '/api/profile')
            assert profile.ok
            report['synthetic_test_profile'] = profile.json()
            if previous:
                report['run_id'] = previous['run_id']
                page.get_by_role('button', name='Agent activity', exact=True).click()
                page.locator('button.run-row').filter(has_text=report['run_id']).click()
                page.get_by_role('button', name=re.compile(r'^Discover ideas')).first.click()
            else:
                page.get_by_role('button', name=re.compile(r'^Discover ideas')).first.click()
                page.get_by_label('What space interests you?', exact=True).fill('python generators')
                page.get_by_label('First-version effort estimate (team hours)', exact=True).fill('20')
                page.get_by_label('Maximum spend (USD)', exact=True).fill('0.01')
                capture('01-discover-request')
                page.get_by_role('button', name='Explore opportunities', exact=True).click()
            expect(page.locator('.run-meta code')).to_be_visible(timeout=60000)
            run_id = report.get('run_id') or page.locator('.run-meta code').inner_text()
            report['run_id'] = run_id
            expect(page.locator('.run-meta code')).to_have_text(run_id)
            start, last_print, consecutive_poll_errors = time.monotonic(), -30, 0
            while time.monotonic() - start < 3600:
                response = page.request.get(base + '/api/runs/' + run_id)
                if not response.ok:
                    report['poll_errors'].append({'status': response.status, 'elapsed_seconds': time.monotonic() - start})
                    save()
                    consecutive_poll_errors += 1
                    assert consecutive_poll_errors <= 3, 'Preserve run and inspect polling failures'
                    page.wait_for_timeout(2000)
                    continue
                consecutive_poll_errors = 0
                state = response.json()
                report['last_state'] = state
                save()
                elapsed = time.monotonic() - start
                if elapsed - last_print >= 30:
                    print(run_id, state['status'], state['stage'], round(elapsed), flush=True)
                    last_print = elapsed
                if state['status'] == 'completed':
                    report['observed_wait_seconds'] = elapsed
                    break
                if state['status'] == 'waiting_approval':
                    limits = state['approval_request']['proposed_limits']
                    assert limits['cost'] <= 0.20 and limits['tokens'] <= 256000
                    assert limits['steps'] <= 640 and limits['pages'] <= 320
                    capture('budget-approval-' + str(len(report['approvals']) + 1))
                    report['approvals'].append({'limits': limits, 'actor': 'automated bounded acceptance test'})
                    page.get_by_role('button', name='Approve new limits', exact=True).click()
                else:
                    assert state['status'] in ('running', 'queued'), state
                page.wait_for_timeout(2000)
            else:
                raise TimeoutError('Preserve and resume run ' + run_id + '; do not resubmit')
            trace = page.request.get(base + '/api/runs/' + run_id + '/trace')
            assert trace.ok and trace.json()
            report['trace'] = trace.json()
            result = state['result']
            assert result['debate']['mode'] == 'model' and result['debate_rounds'] == 1
            assert 1 <= len(result['ideas']) <= 3, 'Preserve legitimate empty outcomes; do not invent proposals'
            known = set()
            for event in report['trace']:
                if event['agent'] not in ('ideator', 'skeptic', 'gap_analyst') or event['kind'] != 'llm_call':
                    continue
                for message in event.get('input', []):
                    if message['role'] == 'user':
                        known.update(json.loads(message['content']).get('allowed_evidence_ids', []))
            report['citation_membership_scope'] = ('Checked against traced trusted model-input whitelist' if known
                else 'No fresh whitelist captured; cached stages remain server-validated, separate KB audit needed')
            for idea in result['ideas']:
                assert idea['gap_evidence_ids']
                if known:
                    assert set(idea['gap_evidence_ids']) <= known
                assert len(idea['scores']) == 6
            expect(page.locator('.result-grid > section')).to_have_count(len(result['ideas']), timeout=60000)
            capture('02-model-discover-results')
            report['scenarios'].append('model_debate_and_evidence_cited_six_dimension_results')
            page.get_by_role('button', name='Develop this idea', exact=True).first.click()
            expect(page.get_by_label('Project name', exact=True)).to_have_value(result['ideas'][0]['title'])
            capture('03-develop-generated-idea')
            report['scenarios'].append('generated_idea_prefills_validate_without_another_submission')
            page.get_by_role('button', name='Idea library', exact=True).click()
            for idea in result['ideas']:
                expect(page.get_by_role('button', name=re.compile('^' + re.escape(idea['title']))).first).to_be_visible()
            capture('04-generated-idea-history')
            report['scenarios'].append('generated_ideas_persist_in_history')
            page.get_by_role('button', name='Agent activity', exact=True).click()
            page.locator('button.run-row').filter(has_text=run_id).click()
            expect(page.locator('.trace-console')).to_be_visible()
            capture('05-discovery-trace')
            assert not report['page_errors'] and not report['api_failures']
            report['scenarios'].append('visible_discovery_trace')
            report['status'] = 'passed'
        except Exception as exc:
            report.update(status='failed', error=type(exc).__name__ + ': ' + str(exc))
            capture('failure')
            raise
        finally:
            if report.get('run_id') and 'trace' not in report:
                try:
                    response = page.request.get(base + '/api/runs/' + report['run_id'] + '/trace')
                    if response.ok:
                        report['trace'] = response.json()
                except Exception as exc:
                    report['trace_read_error'] = type(exc).__name__
            save()
            browser.close()
            print('Receipt:', receipt, flush=True)


if __name__ == '__main__':
    main()

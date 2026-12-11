"""Capture real local web pages into a new submission evidence folder; no mockups."""

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from scripts.jenkins import SECRETS, URL, client


def main():
    from playwright.sync_api import expect, sync_playwright

    captured = datetime.now(timezone(timedelta(hours=5)))
    folder = Path("docs/screenshots/submission") / captured.strftime("%Y%m%d-%H%M%S")
    folder.mkdir(parents=True, exist_ok=False)
    records = []
    pages = [("/job/verdictops/", "jenkins-history.png", "Actual Jenkins pipeline history; statuses are shown as observed.")]
    with client() as api:
        for number, expected, caption in [
            (11, "FAILURE", "Jenkins delivery 11: actual pre-refresh Kubernetes-access failure."),
            (13, "SUCCESS", "Jenkins delivery 13: successful baseline build, scan, registry push, rollout and smoke."),
            (15, "SUCCESS", "Jenkins nightly 15: completed ingestion and live-KB evaluation."),
            (22, "FAILURE", "Jenkins delivery 22: 90-second smoke deadline expired during model scoring; exact-image rollback completed."),
            (23, "SUCCESS", "Jenkins delivery 23: all image gates, model-inclusive rollout and bounded validation smoke passed; not an accuracy measurement."),
        ]:
            result = api.get(f"/job/verdictops/{number}/api/json?tree=result,building")
            result.raise_for_status()
            assert not result.json()["building"] and result.json()["result"] == expected
            pages.append((f"/job/verdictops/{number}/", f"jenkins-build-{number}.png", caption))
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True, executable_path=r"C:\Program Files\Google\Chrome\Application\chrome.exe")
        context = browser.new_context(viewport={"width": 1600, "height": 1100})
        # Screenshot sessions have no access to unrelated sites/accounts.
        context.route("**/*", lambda route: route.continue_()
                      if urlsplit(route.request.url).hostname in ("localhost", "127.0.0.1") else route.abort())
        page = context.new_page()
        page.goto(URL + "/login", wait_until="domcontentloaded")
        page.locator('input[name="j_username"]').fill("admin")
        page.locator('input[name="j_password"]').fill((SECRETS / "admin-password").read_text().strip())
        page.get_by_role("button", name="Sign in", exact=True).click(no_wait_after=True)
        expect(page.locator('input[name="j_username"]')).to_have_count(0, timeout=60000)
        for path, name, caption in pages:
            page.goto(URL + path, wait_until="domcontentloaded", timeout=60000)
            page.locator("h1").first.wait_for(timeout=30000)
            page.wait_for_timeout(1000)
            assert page.locator('input[name="j_password"]').count() == 0
            page.screenshot(path=str(folder / name), full_page=True)
            records.append({"file": name, "url": URL + path, "caption": caption})
        page.goto("http://localhost:8088", wait_until="domcontentloaded", timeout=60000)
        expect(page.get_by_role("button", name="Create your workspace")).to_be_visible()
        page.screenshot(path=str(folder / "application-entry.png"), full_page=True)
        records.append({"file": "application-entry.png", "url": "http://localhost:8088",
                        "caption": "Current deployed application sign-in/registration entrance; no trained-model UI acceptance claim."})
        browser.close()
    manifest = {"captured_at_Asia_Karachi": captured.isoformat(), "method": "Actual isolated headless Chrome screenshots",
                "scope": "No generated UI, fabricated outcomes, student reviews or signatures", "screenshots": records}
    (folder / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (folder / "README.txt").write_text("\n".join(f"{r['file']}: {r['caption']} ({r['url']})" for r in records), encoding="utf-8")
    print(f"Saved {len(records)} real screenshots with captions in {folder}")


if __name__ == "__main__":
    main()

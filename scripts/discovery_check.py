"""Regression check for a Discover topic outside the original developer-focused snapshot."""

import argparse
import json
import re
import secrets
from pathlib import Path


def main():
    from playwright.sync_api import expect, sync_playwright

    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8088")
    parser.add_argument("--niche", default="Cooking")
    args = parser.parse_args()
    errors = []
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1440, "height": 1050})
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(args.url, wait_until="networkidle")
        page.get_by_label("Email address", exact=True).fill(
            "discovery-check-" + secrets.token_hex(5) + "@example.test"
        )
        page.get_by_label("Password", exact=True).fill(secrets.token_urlsafe(24))
        page.get_by_role("button", name="Create your workspace", exact=True).click()
        expect(page.get_by_role("heading", name="Big ideas. Clear signals.")).to_be_visible(timeout=60000)
        page.get_by_role("button", name=re.compile(r"^Discover ideas")).click()
        page.get_by_label("What space interests you?", exact=True).fill(args.niche)
        page.get_by_label("First-version effort estimate (team hours)", exact=True).fill("20")
        with page.expect_response(lambda response: response.url.endswith("/api/discover")) as response:
            page.get_by_role("button", name="Explore opportunities", exact=True).click()
        run_id = response.value.json()["run_id"]
        expect(page.locator(".result-grid .panel").first).to_be_visible(timeout=180000)
        expect(page.locator(".result-grid .panel").first).to_be_in_viewport(timeout=10000)
        result = page.request.get(args.url + "/api/runs/" + run_id).json()
        assert result["status"] == "completed"
        ideas = result["result"]["ideas"]
        assert len(ideas) == page.locator(".result-grid .panel").count() and len(ideas) > 0
        assert all(idea["gap_evidence_ids"] for idea in ideas)
        assert not errors
        screenshot = Path("docs/screenshots/14-cooking-discovery.png")
        page.screenshot(path=str(screenshot), full_page=True)
        report = {
            "url": args.url, "niche": args.niche, "run_id": run_id,
            "status": result["status"], "visible_opportunities": len(ideas),
            "titles": [idea["title"] for idea in ideas],
            "pages": result["pages"], "cost_usd": result["cost_usd"],
            "collection": result["result"].get("collection"), "page_errors": errors,
            "results_in_viewport": True,
            "screenshot": str(screenshot),
        }
        Path("docs/validation/discovery-fix.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps({key: value for key, value in report.items() if key != "collection"}, indent=2))
        browser.close()


if __name__ == "__main__":
    main()

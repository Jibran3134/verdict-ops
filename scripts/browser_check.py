"""Exercise real browser flows against an already deployed, private local application."""

import argparse
import json
import re
import secrets
from pathlib import Path


def main():
    from playwright.sync_api import expect, sync_playwright

    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8088")
    parser.add_argument("--output", type=Path, default=Path("docs/screenshots"))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    errors, failures = [], []
    report = {"url": args.url, "scenarios": [], "page_errors": errors, "api_failures": failures}

    def capture(page, name):
        page.screenshot(path=str(args.output / (name + ".png")), full_page=True)

    def navigate(page, name):
        page.get_by_role("button", name=name, exact=True).click()

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        context = browser.new_context(viewport={"width": 1440, "height": 1050})
        page = context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on(
            "response",
            lambda response: failures.append({"url": response.url, "status": response.status})
            if response.status >= 500 and "/api/" in response.url
            else None,
        )
        page.goto(args.url, wait_until="networkidle")
        expect(page.get_by_role("button", name="Create your workspace")).to_be_visible()
        capture(page, "01-account")
        page.get_by_label("Email address", exact=True).fill(
            "browser-" + secrets.token_hex(5) + "@example.test"
        )
        page.get_by_label("Password", exact=True).fill(secrets.token_urlsafe(24))
        page.get_by_role("button", name="Create your workspace").click()
        expect(page.get_by_role("heading", name="Big ideas. Clear signals.")).to_be_visible(timeout=60000)
        system = page.request.get(args.url + "/api/system").json()
        assert system["total_cards"] >= 1500 and system["semantic_embeddings"]
        expect(page.locator(".stat").nth(1).locator("strong")).to_have_text(f"{system['total_cards']:,}")
        expect(page.locator(".stat").nth(2).locator("strong")).to_have_text("60h")
        capture(page, "02-overview")
        report["scenarios"].append("register_and_sign_in")

        navigate(page, "Your profile")
        page.get_by_label("Your skills", exact=True).fill("python, react")
        page.get_by_label("Team hours per week", exact=True).fill("20")
        page.get_by_label("Weeks available", exact=True).fill("6")
        page.get_by_role("button", name="Save profile", exact=True).click()
        expect(page.get_by_role("status")).to_contain_text("Profile saved")
        capture(page, "03-profile")
        report["scenarios"].append("edit_profile")

        navigate(page, "Validate an idea")
        page.get_by_label("Project name", exact=True).fill("Python traceback learning assistant")
        page.get_by_label("What problem does it solve?", exact=True).fill(
            "A focused tool to explain Python tracebacks and generators for programming students."
        )
        page.get_by_label("Niche or search terms", exact=True).fill("python debugging")
        page.get_by_label("Estimated team hours", exact=True).fill("20")
        page.get_by_label("Required skills, separated by commas", exact=True).fill("python")
        page.get_by_role("button", name="Run validation", exact=True).click()
        expect(page.locator(".verdict-card")).to_be_visible(timeout=120000)
        expect(page.locator(".verdict-card .badge").first).to_contain_text("INSUFFICIENT EVIDENCE")
        report["validation_run"] = page.locator(".run-meta code").inner_text()
        capture(page, "04-verdict")
        report["scenarios"].append("validate_and_abstain_with_evidence")

        page.get_by_text(re.compile(r"Inspect the source evidence \(")).click()
        first = page.locator(".verdict-card .evidence-item").first
        quote = first.locator("blockquote").inner_text().strip()[:90]
        evidence_id = first.locator("code").inner_text()
        page.get_by_role("button", name="Challenge a claim", exact=True).click()
        page.get_by_label("Claim to re-check", exact=True).fill(quote)
        page.get_by_label("Evidence IDs (comma separated)", exact=True).fill(evidence_id)
        page.get_by_role("button", name="Ask the critic", exact=True).click()
        expect(page.get_by_role("status")).to_contain_text("Claim defended")
        capture(page, "05-challenge")
        report["scenarios"].append("challenge_against_real_evidence")

        page.get_by_role("button", name="Explore a better version", exact=True).click()
        page.get_by_label("Estimated team hours", exact=True).fill("15")
        page.get_by_role("button", name="Evaluate new version", exact=True).click()
        expect(page.locator(".verdict-card .eyebrow")).to_contain_text("VERSION 2", timeout=120000)
        capture(page, "06-version-two")
        report["scenarios"].append("whatif_creates_version_two")

        page.get_by_label("Project name", exact=True).fill("SQL migration checklist")
        page.get_by_label("What problem does it solve?", exact=True).fill(
            "A small checklist tool to help students inspect database migration changes safely."
        )
        page.get_by_label("Niche or search terms", exact=True).fill("database migration")
        page.get_by_label("Estimated team hours", exact=True).fill("")
        page.get_by_role("button", name="Run validation", exact=True).click()
        answer = page.get_by_label("How many total team hours will the first version take?", exact=True)
        expect(answer).to_be_visible(timeout=60000)
        answer.fill("12")
        page.get_by_role("button", name="Continue", exact=True).click()
        expect(page.locator(".verdict-card")).to_be_visible(timeout=120000)
        report["scenarios"].append("clarification_and_resume")

        navigate(page, "Idea library")
        checkboxes = page.get_by_role("checkbox")
        expect(checkboxes).to_have_count(2)
        checkboxes.nth(0).check()
        checkboxes.nth(1).check()
        page.get_by_role("button", name="Compare selected ideas", exact=True).click()
        expect(page.locator("table tbody tr")).to_have_count(6)
        capture(page, "07-history-and-comparison")
        report["scenarios"].append("history_and_six_dimension_comparison")

        page.get_by_role("button", name=re.compile(r"^Discover ideas")).click()
        page.get_by_label("What space interests you?", exact=True).fill("python generators")
        page.get_by_label("First-version effort estimate (team hours)", exact=True).fill("20")
        page.get_by_role("button", name="Explore opportunities", exact=True).click()
        expect(page.locator(".result-grid .panel").first).to_be_visible(timeout=120000)
        capture(page, "08-discover")
        report["scenarios"].append("discover_evidence_backed_candidates")

        navigate(page, "Evidence explorer")
        page.get_by_label("Search evidence", exact=True).fill("python yield generators")
        page.get_by_role("button", name="Search", exact=True).click()
        expect(page.locator(".evidence-item").first).to_be_visible(timeout=60000)
        capture(page, "09-evidence")
        report["scenarios"].append("search_real_evidence")

        navigate(page, "Agent activity")
        expect(page.locator(".run-row").first).to_be_visible(timeout=30000)
        page.locator(".run-row").last.click()
        expect(page.locator(".trace-console")).to_be_visible()
        capture(page, "10-agent-activity")
        report["scenarios"].append("inspect_live_trace_and_metrics")

        navigate(page, "Overview")
        page.set_viewport_size({"width": 390, "height": 844})
        page.wait_for_timeout(300)
        assert page.evaluate(
            "document.documentElement.scrollWidth <= window.innerWidth"
        ), "Mobile horizontal overflow"
        capture(page, "11-mobile-overview")
        report["scenarios"].append("mobile_layout")
        if system["model_mode"] == "features":
            page.set_viewport_size({"width": 1440, "height": 1050})
            navigate(page, "Validate an idea")
            page.get_by_label("Project name", exact=True).fill("Public evidence refresh check")
            page.get_by_label("What problem does it solve?", exact=True).fill(
                "A focused Python debugging helper, checked against refreshed public API evidence."
            )
            page.get_by_label("Niche or search terms", exact=True).fill("python debugging")
            page.get_by_label("Estimated team hours", exact=True).fill("10")
            page.get_by_label("Maximum spend (USD)", exact=True).fill("0")
            page.get_by_text("Evidence refresh & limits", exact=True).click()
            page.get_by_label("Refresh public evidence before scoring", exact=True).check()
            page.get_by_label("Maximum new API pages", exact=True).fill("0")
            page.get_by_role("button", name="Run validation", exact=True).click()
            expect(page.get_by_role("heading", name="Approval needed before more work")).to_be_visible(
                timeout=60000
            )
            capture(page, "12-budget-approval")
            deep_id = page.locator(".run-meta code").inner_text()
            approvals = 0
            for _ in range(240):
                state = page.request.get(args.url + "/api/runs/" + deep_id).json()
                assert state["cost_usd"] == 0, "Feature-mode source refresh must make no paid model calls"
                if state["status"] == "completed":
                    break
                if state["status"] == "waiting_approval":
                    assert approvals < 6, "Unexpected number of budget pauses"
                    assert page.request.get(args.url + "/api/system").json()["model_mode"] == "features"
                    page.get_by_role("button", name="Approve new limits", exact=True).click()
                    approvals += 1
                elif state["status"] in ("failed", "cancelled"):
                    raise AssertionError(state)
                page.wait_for_timeout(700)
            else:
                raise AssertionError("Source refresh did not finish within the browser check timeout")
            expect(page.locator(".verdict-card")).to_be_visible(timeout=30000)
            assert approvals >= 1
            trace = page.request.get(args.url + "/api/runs/" + deep_id + "/trace").json()
            source_results = [e["output"] for e in trace if e.get("decision") == "refreshed_public_evidence"]
            assert source_results and len(source_results[0]["sources"]) == 3
            assert all(not item["errors"] for item in source_results[0]["sources"]), source_results
            report["source_refresh"] = {
                "run_id": deep_id,
                "approvals": approvals,
                "pages": state["pages"],
                "page_limit": state["limits"]["pages"],
                "cost_usd": state["cost_usd"],
                "sources": [
                    {key: item[key] for key in ("source", "added", "examined", "errors")}
                    for item in source_results[0]["sources"]
                ],
            }
            capture(page, "13-source-refresh")
            report["scenarios"].append("approve_budget_and_refresh_three_real_sources")
        context.close()
        browser.close()
    assert not errors, errors
    assert not failures, failures
    output = Path("docs/validation/browser.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"PASS: {len(report['scenarios'])} browser scenarios; screenshots saved to {args.output}")


if __name__ == "__main__":
    main()

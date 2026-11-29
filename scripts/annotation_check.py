"""Exercise real annotation UI using an excluded practice batch, never human training labels."""

import argparse
import json
import secrets
from pathlib import Path


def main():
    from playwright.sync_api import expect, sync_playwright

    parser = argparse.ArgumentParser()
    parser.add_argument("--url", default="http://localhost:8088")
    args = parser.parse_args()
    token = secrets.token_hex(5)
    email = f"annotation-owner-{token}@example.test"
    peer_email = f"annotation-peer-{token}@example.test"
    errors, failures = [], []
    report = {"url": args.url, "practice_only": True, "scenarios": [], "page_errors": errors, "api_5xx": failures}
    names = ["Demand & pain", "Competition", "Differentiation", "Feasibility", "Risk", "Learning value"]
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        owner = browser.new_context(viewport={"width": 1440, "height": 1050}, timezone_id="Asia/Karachi")
        peer = browser.new_context(viewport={"width": 1440, "height": 1050}, timezone_id="Asia/Karachi")
        page = owner.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.on("response", lambda response: failures.append(response.url) if response.status >= 500 and "/api/" in response.url else None)
        page.goto(args.url, wait_until="networkidle")
        page.get_by_label("Email address", exact=True).fill(email)
        page.get_by_label("Password", exact=True).fill(secrets.token_urlsafe(24))
        page.get_by_role("button", name="Create your workspace", exact=True).click()
        expect(page.get_by_role("heading", name="Big ideas. Clear signals.")).to_be_visible(timeout=60000)
        registration = peer.request.post(args.url + "/api/auth/register", data={"email": peer_email, "password": secrets.token_urlsafe(24)})
        assert registration.status == 201
        page.get_by_role("button", name="Annotation lab", exact=True).click()
        expect(page.get_by_role("heading", name="Teach the scorer.")).to_be_visible()
        page.get_by_label("Batch name", exact=True).fill("QA practice pilot " + token)
        page.get_by_label("Practice only; excluded from training", exact=True).check()
        with page.expect_response(lambda response: response.url.endswith("/api/annotations/batches") and response.request.method == "POST") as created:
            page.get_by_role("button", name="Create 12-case pilot", exact=True).click()
        batch_id = created.value.json()["id"]
        expect(page.locator(".annotation-case")).to_have_count(12)
        page.screenshot(path="docs/screenshots/19-annotation-pilot.png", full_page=True)
        report["scenarios"].append("create_private_practice_pilot_with_unlabeled_cases")

        page.locator(".annotation-case").filter(has_text="CSV schema checker").first.click()
        expect(page.get_by_role("heading", name="CSV schema checker", exact=True)).to_be_visible()
        page.get_by_label("Estimated build hours", exact=True).fill("24")
        page.get_by_label("Project skills", exact=True).fill("python, sql, react")
        page.get_by_label("I reviewed the scope, student constraints and supplied excerpts.", exact=True).check()
        page.get_by_role("button", name="Confirm context", exact=True).click()
        expect(page.get_by_role("combobox", name="Score for Demand & pain", exact=True)).to_have_value("")
        for name in names:
            page.locator(".annotation-tabs").get_by_role("button", name=name, exact=True).click()
            page.get_by_role("combobox", name="Score for " + name, exact=True).select_option("1" if name == names[0] else "abstain")
            if name == names[0]:
                page.get_by_label("Confidence for " + name, exact=True).fill("0.5")
                page.get_by_label("Cite evidence 1 for " + name, exact=True).check()
            page.get_by_label("Reason for " + name, exact=True).fill("Automated browser QA only. This practice annotation is excluded from project training data.")
        page.get_by_role("button", name="Save labels", exact=True).click()
        expect(page.get_by_role("status")).to_contain_text("Labels saved")
        page.reload(wait_until="networkidle")
        page.get_by_role("button", name="Annotation lab", exact=True).click()
        page.get_by_label("Review batch", exact=True).select_option(batch_id)
        expect(page.locator(".annotation-case")).to_have_count(12)
        page.locator(".annotation-case").filter(has_text="CSV schema checker").first.click()
        expect(page.get_by_role("combobox", name="Score for Demand & pain", exact=True)).to_have_value("1")
        batch = page.request.get(args.url + "/api/annotations/batches/" + batch_id).json()
        case_id = next(item["id"] for item in batch["cases"] if item["title"] == "CSV schema checker")
        case = page.request.get(args.url + "/api/annotations/cases/" + case_id).json()
        assert case["idea"]["required_skills"] == ["python", "sql", "react"]
        assert len(case["labels"]) == 6 and case["labels"]["demand_pain"]["evidence_ids"]
        denied = page.request.post(args.url + f"/api/annotations/cases/{case_id}/review", data={"revision": case["revision"], "confirmed": True, "notes": "Automated self-review guard check in excluded practice data."})
        assert denied.status == 403
        page.screenshot(path="docs/screenshots/20-annotation-labels.png", full_page=True)
        report["scenarios"].extend(["curate_context_and_save_six_dimension_labels", "reload_preserves_labels_and_selected_citations", "reject_self_review"])

        page.get_by_label("Teammate email", exact=True).fill(peer_email)
        page.get_by_role("button", name="Add teammate", exact=True).click()
        expect(page.get_by_role("status")).to_contain_text("Teammate added")
        reviewer = peer.new_page()
        reviewer.on("pageerror", lambda error: errors.append(str(error)))
        reviewer.goto(args.url, wait_until="networkidle")
        reviewer.get_by_role("button", name="Annotation lab", exact=True).click()
        reviewer.get_by_label("Review batch", exact=True).select_option(batch_id)
        reviewer.locator(".annotation-case").filter(has_text="CSV schema checker").first.click()
        reviewer.get_by_label("Review notes", exact=True).fill("Automated separate-account practice review only. No human checks are being claimed.")
        reviewer.get_by_label("I checked all six labels against the supplied context, evidence and rubric.", exact=True).check()
        expect(reviewer.get_by_role("button", name="Save labels", exact=True)).to_be_disabled()
        reviewer.get_by_role("button", name="Approve evaluation review", exact=True).click()
        expect(reviewer.get_by_role("status")).to_contain_text("Evaluation review recorded")
        expect(reviewer.get_by_role("combobox", name="Score for Demand & pain", exact=True)).to_be_disabled()
        reviewer.screenshot(path="docs/screenshots/21-annotation-review.png", full_page=True)
        assert reviewer.request.get(args.url + f"/api/annotations/batches/{batch_id}/export").status == 422
        stats = reviewer.request.get(args.url + f"/api/annotations/batches/{batch_id}").json()["stats"]
        assert stats["saved_labels"] == 6 and stats["training_rows"] == stats["reviewed_evaluation_rows"] == 0
        report["scenarios"].extend(["teammate_membership_and_separate_account_review", "practice_labels_excluded_from_training_export"])
        reviewer.set_viewport_size({"width": 390, "height": 844})
        assert reviewer.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1")
        reviewer.screenshot(path="docs/screenshots/22-annotation-mobile.png", full_page=True)
        report["scenarios"].append("mobile_layout_without_horizontal_overflow")
        report.update(batch_id=batch_id, saved_practice_labels=6, actual_training_rows_created=0, actual_human_evaluation_rows_created=0)
        assert not errors and not failures
        Path("docs/validation/annotations.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        print(json.dumps(report, indent=2))
        browser.close()


if __name__ == "__main__":
    main()

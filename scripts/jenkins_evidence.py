"""Save observed Jenkins results and screenshots; never synthesize build outcomes."""

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx

from scripts.jenkins import SECRETS, URL, client


def main():
    from playwright.sync_api import expect, sync_playwright

    parser = argparse.ArgumentParser()
    parser.add_argument("--failed", type=int, default=1)
    parser.add_argument("--delivery", type=int, required=True)
    parser.add_argument("--nightly", type=int, required=True)
    args = parser.parse_args()
    output = Path("docs/validation")
    screenshots = Path("docs/screenshots")
    report = {"checked_at_utc": datetime.now(timezone.utc).isoformat(), "url": URL, "builds": {}}
    with client() as api:
        report["jenkins_version"] = api.get("/api/json").headers["X-Jenkins"]
        for name, number, expected in [
            ("controlled_failure", args.failed, "FAILURE"),
            ("delivery", args.delivery, "SUCCESS"),
            ("nightly", args.nightly, "SUCCESS"),
        ]:
            response = api.get(f"/job/verdictops/{number}/api/json?tree=number,result,building,url,duration,artifacts[relativePath]")
            response.raise_for_status()
            build = response.json()
            assert not build["building"] and build["result"] == expected, build
            stages = api.get(f"/job/verdictops/{number}/wfapi/describe")
            stages.raise_for_status()
            build["stages"] = [{k: stage[k] for k in ("name", "status")} for stage in stages.json()["stages"]]
            report["builds"][name] = build
        artifacts = [
            (args.failed, "evaluation.json", "jenkins-failing-gate.json"),
            (args.delivery, "release.json", "jenkins-release.json"),
            (args.nightly, "nightly-evaluation.json", "jenkins-nightly.json"),
        ]
        for number, source, target in artifacts:
            response = api.get(f"/job/verdictops/{number}/artifact/data/runtime/{source}")
            response.raise_for_status()
            (output / target).write_text(json.dumps(response.json(), indent=2), encoding="utf-8")
        response = api.get(f"/job/verdictops/{args.delivery}/artifact/data/runtime/security-scan.json")
        response.raise_for_status()
        scan = response.json()
        critical = [v for result in scan.get("Results", []) for v in result.get("Vulnerabilities", []) if v["Severity"] == "CRITICAL" and v.get("FixedVersion")]
        assert not critical
        report["image_gate"] = {"fixable_critical_vulnerabilities": len(critical), "artifact_name": scan.get("ArtifactName")}
    with httpx.Client(trust_env=False) as anonymous:
        report["anonymous_api_status"] = anonymous.get(URL + "/api/json").status_code
        assert report["anonymous_api_status"] in (401, 403)
    failed = json.loads((output / "jenkins-failing-gate.json").read_text())
    assert failed["retrieval"]["recall_at_k"] < failed["minimum_recall_at_5"]
    assert json.loads((output / "jenkins-release.json").read_text())["status"] == "deployed_and_smoke_passed"
    nightly = json.loads((output / "jenkins-nightly.json").read_text())
    assert nightly["backend"] == "live-kb" and len(nightly["ingestion"]) == 3
    assert all(not source["errors"] for source in nightly["ingestion"])
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1800, "height": 1100})
        page.goto(URL + "/login", wait_until="networkidle")
        page.locator('input[name="j_username"]').fill("admin")
        page.locator('input[name="j_password"]').fill((SECRETS / "admin-password").read_text().strip())
        page.get_by_role("button", name="Sign in", exact=True).click()
        expect(page.locator('input[name="j_username"]')).to_have_count(0)
        for path, filename in [
            ("/job/verdictops/", "15-jenkins-pipeline.png"),
            (f"/job/verdictops/{args.failed}/", "16-jenkins-failing-gate.png"),
            (f"/job/verdictops/{args.delivery}/", "17-jenkins-delivery.png"),
            (f"/job/verdictops/{args.nightly}/", "18-jenkins-nightly.png"),
        ]:
            page.goto(URL + path, wait_until="networkidle")
            page.screenshot(path=str(screenshots / filename), full_page=True)
        browser.close()
    (output / "jenkins.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps({"builds": {key: value["result"] for key, value in report["builds"].items()}, "anonymous_api_status": report["anonymous_api_status"], "image_gate": report["image_gate"]}, indent=2))


if __name__ == "__main__":
    main()

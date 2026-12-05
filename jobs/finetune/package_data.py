"""Build a complete AI-drafted scoring bank and an auditable GPU handoff.

This prepares labels, never human-check flags. Training keeps its review gate.
"""

import argparse
import csv
import gzip
import hashlib
import json
import statistics
import zipfile
from collections import Counter
from pathlib import Path

from app.agents import GROUPS, feature_scores
from app.schemas import DIMENSIONS, DimensionScore, Evidence, IdeaInput, Profile
from app.scoring_context import scoring_messages

ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = ROOT / "data/training/scorer-v2"


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_jsonl(path, rows):
    path.write_text("".join(json.dumps(row, ensure_ascii=False) + "\n" for row in rows), encoding="utf-8")


def training_example(row):
    """Compile the inference contract, without pretending a draft has passed review."""
    idea, profile = IdeaInput.model_validate(row["idea"]), Profile.model_validate(row["profile"])
    evidence = [Evidence.model_validate(item).model_dump(mode="json") for item in row["evidence"]]
    score = DimensionScore(
        dimension=row["dimension"], score=row["score"], confidence=row["confidence"],
        reason=row["reason"], evidence_ids=row["selected_evidence_ids"], model="scorer",
    )
    group = next(name for name, dims in GROUPS.items() if score.dimension in dims)
    features = next(item["features"] for item in feature_scores(group, idea, profile, evidence)["scores"]
                    if item["dimension"] == row["dimension"])
    return {
        "example_id": row["example_id"], "idea_id": row["idea_id"], "group_id": row["group_id"],
        "human_checked": False, "label_origin": "ai_draft", "split": row["split"],
        "messages": scoring_messages(score.dimension, idea, profile, evidence, features)
                    + [{"role": "assistant", "content": score.model_dump_json()}],
    }


def labels_for_case(case, specification):
    profile = Profile.model_validate(case["profile"])
    idea = IdeaInput.model_validate(case["idea"])
    hours = profile.available_hours
    missing = sorted(set(idea.required_skills) - set(profile.skills))
    if idea.estimated_hours > hours:
        feasibility = 0
        fit = "The stated planning effort exceeds the team's available hours."
    elif len(missing) >= 2:
        feasibility = 1
        fit = "At least two required skills are absent from the stated profile."
    elif missing:
        feasibility = 2
        fit = "A required skill is missing; the time estimate excludes substantial learning contingency."
    else:
        margin = hours / idea.estimated_hours
        feasibility = 5 if margin >= 2 else 4 if margin >= 1.4 else 3
        fit = "The stated scope fits the listed skills and laptop compute; the score reflects its time margin."
    learning = 2 if len(missing) >= 2 else 3
    if profile.goal == "portfolio" and len(missing) <= 1:
        learning = 4
    ids = [item["evidence_id"] for item in case["evidence"]]
    result = {}
    for dimension in DIMENSIONS:
        name = dimension.value
        score, confidence = None, 0
        if name == "demand_pain":
            score = specification["demand"]
            reason = specification["demand_reason"]
        elif name == "competition":
            score = specification.get("competition")
            reason = specification.get("competition_reason", "The curated excerpts do not provide adequate "
                                       "direct-competitor coverage for this exact user and workflow. "
                                       "Unrelated products or absent matches cannot establish an open market.")
        elif name == "differentiation":
            score = specification.get("differentiation")
            reason = specification.get("differentiation_reason", "The proposed scope is concrete, but the "
                                       "supplied excerpts do not establish which features direct competitors "
                                       "lack for the same users. Abstain rather than treating a narrower "
                                       "description or missing metadata as a verified unmet gap.")
        elif name == "feasibility":
            score = feasibility
            reason = (f"Synthetic planning scenario: {idea.estimated_hours:g} estimated team-hours versus "
                      f"{hours:g} available ({profile.hours_per_week:g} per week for "
                      f"{profile.weeks_available} weeks, already the whole team's allocation). "
                      f"Missing required skills: {', '.join(missing) or 'none'}. {fit} "
                      "The effort estimate is an AI planning assumption, not a measured delivery time.")
        elif name == "risk":
            score = specification.get("risk", 3)
            reason = specification["risk_reason"] + " This is an AI assessment of the stated hypothetical "
            reason += "scope and contextual sources, not a security audit or confirmed absence of blockers."
        else:
            score = learning
            reason = (f"The scoped {idea.title} yields a demonstrable artifact using "
                      f"{', '.join(idea.required_skills)} for the {profile.goal} goal. "
                      f"Profile skills: {', '.join(profile.skills)}; missing prerequisites: "
                      f"{', '.join(missing) or 'none'}. "
                      "This supports relevant applied learning, with onboarding cost when skills are absent; "
                      "the evidence does not justify a claim of exceptional or unique portfolio value.")
        if score is not None:
            confidence = 0.65 if name == "feasibility" else 0.55
        result[name] = {
            "score": score, "confidence": confidence, "reason": reason,
            "selected_evidence_ids": ids if score is not None else [],
        }
    return result


def build_rows():
    snapshot = ROOT / "data/snapshots/public-cards.json.gz"
    source_cards = json.loads(gzip.decompress(snapshot.read_bytes()))
    cards = {card["id"]: card for card in source_cards}
    seeds = json.loads(gzip.decompress((ROOT / "data/snapshots/annotation-cases.json.gz").read_bytes()))
    specs = json.loads((ROOT / "jobs/finetune/draft_specs.json").read_text(encoding="utf-8"))
    rows, source_index = [], {}
    planned = [(draft, specs["families"][draft["group_id"]]) for draft in seeds["cases"]]
    contrasts = json.loads((ROOT / "jobs/finetune/contrast_cases.json").read_text(encoding="utf-8"))
    for contrast in contrasts:
        for variant in range(4):
            # Same source product and its variants stay in the same family, including Olumino/error-flashcards.
            profile = seeds["cases"][variant * 20]["profile"]
            additions = [
                "Reproduce this workflow for the same users; no additional capability is proposed.",
                "Reproduce the same workflow but change only the colors and application name.",
                "Add one small workflow improvement: a user-authored checklist of the items they reviewed.",
                "Add an automated advisory assistant for this workflow; the evidence does not establish "
                "whether existing products lack that feature.",
            ]
            draft = {"seed_id": f"contrast-{contrast['family']}-{variant + 1}", "group_id": contrast["family"],
                     "split": "evaluation" if contrast["family"] == "simulator-files" else "train",
                     "profile": profile, "idea": IdeaInput(
                         title=contrast["title"], description=contrast["workflow"] + ". " + additions[variant],
                         niche=contrast["family"], required_skills=contrast["skills"],
                     ).model_dump()}
            specification = {
                "hours": contrast["hours"] + (24 if variant == 3 else 0), "sources": [contrast["source"]],
                "demand": 1, "demand_reason": contrast["demand_reason"],
                "competition": 2 if contrast["family"] in ("image-organizer", "vim-learning", "error-flashcards") else 3,
                "competition_reason": contrast["comparison"] + " This supports existing competition, not a "
                "claim that every alternative is known or that a single product dominates the market.",
                "differentiation": variant if variant < 3 else None,
                "differentiation_reason": contrast["comparison"] + " " + [
                    "The proposed core workflow and users are explicitly the same, so this scenario is a clone.",
                    "Only branding and colors change; that is cosmetic differentiation.",
                    "A user-authored review checklist is a minor proposed workflow improvement. This is not "
                    "a verified market gap or proof that the existing product lacks checklists.",
                    "The new assistant could differ, but the excerpt does not establish competitor feature "
                    "coverage; abstain rather than assume the feature is absent.",
                ][variant],
                "risk": 2 if contrast["family"] in ("simulator-files", "review-map") else 3,
                "risk_reason": "This hypothetical implementation processes personal or development data. "
                "Keep inputs local, request minimal file permissions, and preserve originals. Simulator/file "
                "operations and generated advice require explicit user review; source publication is not a "
                "license to copy proprietary code, text or branding.",
            }
            planned.append((draft, specification))
    for draft, specification in planned:
        evidence = []
        for card_id in specification["sources"]:
            card = cards[card_id]
            item = Evidence(
                evidence_id=card_id + "#c0", card_id=card_id, name=card["name"], quote=card["text"][:450],
                source=card["source"], url=card["url"], independent_key=card["independent_key"],
                published_at=card.get("published_at"), fetched_at=card["fetched_at"],
                niche_tags=card.get("niche_tags", []), kind=card.get("kind", "product"),
            ).model_dump(mode="json")
            evidence.append(item)
            source_index[card_id] = {**card, "text_sha256": hashlib.sha256(card["text"].encode()).hexdigest()}
        idea = {**draft["idea"], "estimated_hours": specification["hours"]}
        idea["description"] += (f" Planning assumption: {specification['hours']} total team-hours for "
                                "this first version, including tests. This synthetic estimate needs student review.")
        case = {**draft, "idea": idea, "evidence": evidence}
        for dimension, label in labels_for_case(case, specification).items():
            row = {
                "example_id": f"{draft['seed_id']}:{dimension}", "idea_id": draft["seed_id"],
                "group_id": draft["group_id"], "split": draft["split"], "idea": idea,
                "profile": draft["profile"], "evidence": evidence, "dimension": dimension, **label,
                "label_status": "labeled", "label_origin": "ai_draft", "labeler": "Codex",
                "annotation_schema_version": 1, "annotation_purpose": "annotation",
                "label_version": specs["version"], "human_checked": False, "annotator": "",
                "reviewer": None, "reviewed_at": None, "context_confirmed": False,
                "context_status": "AI-curated scope, excerpts and estimated effort; awaiting human confirmation.",
                "snapshot_sha256": sha256(snapshot),
            }
            training_example(row)  # Validate every output, idea and evidence before writing.
            rows.append(row)
    return rows, source_index


def audit(rows, source_index):
    if len({row["example_id"] for row in rows}) != len(rows):
        raise ValueError("Duplicate example IDs")
    if len({(row["idea_id"], row["dimension"]) for row in rows}) != len(rows):
        raise ValueError("Duplicate idea/dimension rows")
    families = {split: {r["group_id"] for r in rows if r["split"] == split}
                for split in ("train", "evaluation")}
    if families["train"] & families["evaluation"]:
        raise ValueError("Family leakage")
    verdict_cases = json.loads((ROOT / "eval/verdict_labels.json").read_text(encoding="utf-8"))
    forbidden = {case[key] for case in verdict_cases for key in ("idea_id", "group_id") if key in case}
    for row in rows:
        if row["idea_id"] in forbidden or row["group_id"] in forbidden:
            raise ValueError("Verdict-set leakage")
        supplied = {e["evidence_id"] for e in row["evidence"]}
        if not set(row["selected_evidence_ids"]) <= supplied:
            raise ValueError("Unknown label citation")
        for evidence in row["evidence"]:
            card = source_index[evidence["card_id"]]
            if evidence["quote"] != card["text"][:450] or evidence["evidence_id"] != card["id"] + "#c0":
                raise ValueError("Invented source excerpt")
        if row["human_checked"] or row["context_confirmed"]:
            raise ValueError("Draft preparation cannot claim human confirmation")
    histograms = {
        dimension.value: dict(Counter("abstain" if row["score"] is None else str(row["score"])
                                      for row in rows if row["dimension"] == dimension.value))
        for dimension in DIMENSIONS
    }
    source_sets = {split: {e["card_id"] for r in rows if r["split"] == split for e in r["evidence"]}
                   for split in families}
    return {
        "rows": len(rows), "ideas": len({r["idea_id"] for r in rows}), "families": len(set.union(*families.values())),
        "train_rows": sum(r["split"] == "train" for r in rows),
        "evaluation_rows": sum(r["split"] == "evaluation" for r in rows),
        "human_checked_rows": 0, "numeric_rows": sum(r["score"] is not None for r in rows),
        "abstention_rows": sum(r["score"] is None for r in rows),
        "dimension_histograms": histograms,
        "missing_numeric_anchors": {dimension: [score for score in range(6) if str(score) not in counts]
                                    for dimension, counts in histograms.items()},
        "family_overlap": [], "source_card_overlap": sorted(source_sets["train"] & source_sets["evaluation"]),
        "source_cards": len(source_index), "source_platforms": dict(Counter(c["source"] for c in source_index.values())),
        "training_ready": False, "blocked_on": "At least 60 held-out rows need genuine recorded human checks; "
        "all training contexts/AI labels need inspection. This bank also lacks some per-dimension score anchors.",
        "limitations": ["Small developer-focused corpus; no strong high-demand or unique-gap labels are invented.",
                        "Family splits prevent idea/profile leakage; some public source cards occur in both splits.",
                        "Effort estimates, profiles and judgments are AI-authored assumptions, not empirical measurements.",
                        "Differentiation includes synthetic clone/cosmetic/minor-improvement contrasts. "
                        "Strong independently supported unmet-feature anchors remain unavailable.",
                        "Risk scores assess stated scope only; no legal/security audit or blocker-free guarantee."],
    }


def token_audit(examples, directory):
    from jinja2.sandbox import ImmutableSandboxedEnvironment
    from tokenizers import Tokenizer

    configuration = json.loads((directory / "tokenizer_config.json").read_text(encoding="utf-8"))
    template = ImmutableSandboxedEnvironment().from_string(configuration["chat_template"])
    tokenizer = Tokenizer.from_file(str(directory / "tokenizer.json"))
    lengths, answers = [], []
    for row in examples:
        full = template.render(messages=row["messages"], tools=None, add_generation_prompt=False)
        prompt = template.render(messages=row["messages"][:-1], tools=None, add_generation_prompt=True)
        full_ids = tokenizer.encode(full, add_special_tokens=False).ids
        prompt_ids = tokenizer.encode(prompt, add_special_tokens=False).ids
        if full_ids[:len(prompt_ids)] != prompt_ids:
            raise ValueError("Prompt token boundary differs from full example")
        lengths.append(len(full_ids))
        answers.append(len(full_ids) - len(prompt_ids))
    return {"tokenizer": "Qwen/Qwen2.5-1.5B-Instruct", "examples": len(examples),
            "tokenizer_sha256": sha256(directory / "tokenizer.json"),
            "template_sha256": sha256(directory / "tokenizer_config.json"),
            "min_tokens": min(lengths), "max_tokens": max(lengths), "mean_tokens": statistics.mean(lengths),
            "min_answer_tokens": min(answers), "over_1536": sum(n > 1536 for n in lengths),
            "over_2048": sum(n > 2048 for n in lengths),
            "recommended_max_length": max(2048, ((max(lengths) + 511) // 512) * 512)}


def create_notebook():
    def cell(kind, text):
        result = {"cell_type": kind, "id": hashlib.sha256(text.encode()).hexdigest()[:12],
                  "metadata": {}, "source": text.splitlines(keepends=True)}
        if kind == "code":
            result.update(execution_count=None, outputs=[])
        return result

    return {"nbformat": 4, "nbformat_minor": 5, "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "colab": {"name": "VerdictOps scorer training", "provenance": []}, "accelerator": "GPU"},
        "cells": [
            cell("markdown", "# VerdictOps GPU training\nSelect a GPU runtime. Upload gpu-training-bundle.zip. "
                 "This contains AI drafts, not human-checked evaluation labels. Review annotations.jsonl first; "
                 "the training gate requires 300 training rows and 60 genuinely checked held-out rows. "
                 "Do not set human_checked automatically or invent reviewer identities."),
            cell("code", "from google.colab import files\nfrom pathlib import Path\nfrom zipfile import ZipFile\n"
                 "uploaded = files.upload()\nassert 'gpu-training-bundle.zip' in uploaded\n"
                 "with ZipFile('gpu-training-bundle.zip') as bundle:\n    bundle.extractall('verdictops')\n"
                 "%cd /content/verdictops\n"),
            cell("code", "%pip install -r requirements.txt -r requirements-ml.txt\n"),
            cell("markdown", "## Upload actual reviewed annotations\nDownload/edit the review bank with the students. "
                 "Preserve all fields, IDs and family splits. For every checked held-out row, record annotator, "
                 "a separate reviewer and reviewed_at. For all rows, confirm context_confirmed. Save as "
                 "reviewed-annotations.jsonl. Alternatively edit review.csv and apply it with "
                 "jobs.finetune.apply_reviews. JSONL remains the authoritative training input."),
            cell("code", "import subprocess, sys\nuploaded = files.upload()\n"
                 "annotation_paths = list(Path('data/training').glob('*/annotations.jsonl'))\n"
                 "assert len(annotation_paths) == 1\n"
                 "if 'review.csv' in uploaded:\n    subprocess.run([sys.executable, '-m', "
                 "'jobs.finetune.apply_reviews', str(annotation_paths[0]), 'review.csv', "
                 "'--output', 'reviewed-annotations.jsonl'], check=True)\n"
                 "assert Path('reviewed-annotations.jsonl').exists(), 'Upload reviewed JSONL or review.csv'\n"
                 "subprocess.run([sys.executable, '-m', 'jobs.finetune.export', 'reviewed-annotations.jsonl', "
                 "'--output', 'data/runtime/reviewed'], check=True)\n"),
            cell("code", "subprocess.run(['nvidia-smi'], check=True)\n"
                 "subprocess.run([sys.executable, '-m', 'jobs.finetune.train', 'reviewed-annotations.jsonl', "
                 "'--qlora', '--max-length', '2048', '--output', 'data/models/scorer-lora'], check=True)\n"),
            cell("code", "subprocess.run([sys.executable, '-m', 'jobs.finetune.merge', "
                 "'data/models/scorer-lora', 'data/models/scorer-merged'], check=True)\n"),
            cell("markdown", "## Retain artifacts and compare\nSave training-settings.json, adapter/tokenizer, "
                 "environment/GPU metadata and held-out test predictions. Run base, fine-tuned and hosted "
                 "models on the same hand-checked cases; use jobs.finetune.compare. Training loss alone "
                 "does not establish better judgment. Model weights stay outside Git."),
        ]}


def bundle(output, destination):
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        raise ValueError("Existing GPU bundle preserved; choose a new output before rebuilding")
    include = [ROOT / name for name in ("requirements.txt", "requirements-ml.txt", "eval/verdict_labels.json")]
    for folder, pattern in (("app", "*.py"), ("jobs", "*.py"), ("jobs/finetune", "*.py"), ("rubrics", "*.json")):
        include.extend((ROOT / folder).glob(pattern))
    include.extend(ROOT / name for name in ("config/verdict.json", "jobs/finetune/draft_specs.json",
                                           "jobs/finetune/contrast_cases.json"))
    include.extend(p for p in output.iterdir() if p.is_file())
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(set(include)):
            archive.write(path, path.relative_to(ROOT).as_posix())
    return destination


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--tokenizer-dir", type=Path)
    parser.add_argument("--bundle", type=Path, default=ROOT / "artifacts/gpu-training-bundle.zip")
    args = parser.parse_args()
    args.output = args.output.resolve()
    if args.output.exists():
        parser.error("Output exists; preserve reviews by choosing a new --output")
    if args.bundle.exists():
        parser.error("Bundle exists; preserve it by choosing a new --bundle")
    rows, sources = build_rows()
    manifest = audit(rows, sources)
    examples = [training_example(row) for row in rows]
    if args.tokenizer_dir:
        manifest["token_lengths"] = token_audit(examples, args.tokenizer_dir)
    else:
        manifest["token_lengths"] = {"status": "Not measured; pass --tokenizer-dir or run the GPU preflight"}
    args.output.mkdir(parents=True)
    write_jsonl(args.output / "annotations.jsonl", rows)
    write_jsonl(args.output / "train.draft.jsonl", [r for r in examples if r["split"] == "train"])
    write_jsonl(args.output / "evaluation.draft.jsonl", [r for r in examples if r["split"] == "evaluation"])
    write_jsonl(args.output / "sources.jsonl", list(sources.values()))
    with (args.output / "review.csv").open("w", encoding="utf-8-sig", newline="") as stream:
        fields = ["example_id", "group_id", "split", "dimension", "score", "confidence", "reason",
                  "selected_evidence_ids", "context_confirmed", "human_checked", "annotator", "reviewer", "reviewed_at"]
        writer = csv.DictWriter(stream, fields)
        writer.writeheader()
        writer.writerows({field: json.dumps(row[field]) if field == "selected_evidence_ids" else row.get(field)
                          for field in fields} for row in rows)
    (args.output / "train_colab.ipynb").write_text(json.dumps(create_notebook(), indent=2), encoding="utf-8")
    (args.output / "README.txt").write_text(
        "VerdictOps scorer dataset - AI-drafted labels, human review pending\n\n"
        f"{manifest['rows']} labeled draft examples: {manifest['train_rows']} train / "
        f"{manifest['evaluation_rows']} held-out, split by {manifest['families']} idea families.\n"
        f"{manifest['ideas']} synthetic scopes/profiles, six dimensions each. Exact public snapshot excerpts.\n"
        "No human checks or context confirmations are claimed. Null scores are explicit abstentions.\n"
        "train.draft.jsonl and evaluation.draft.jsonl are previews of the inference-matched chat format.\n"
        "Do not use the evaluation file as training data. Read manifest.json for coverage limitations.\n\n"
        "1. Inspect every scope, effort assumption, source, citation and AI label in annotations.jsonl.\n"
        "2. Confirm context_confirmed only after real inspection. Correct labels and record annotator.\n"
        "3. Have a separate student check at least 60 held-out rows across all dimensions; record reviewer,\n"
        "   reviewed_at (ISO date/time) and human_checked:true only after that actual check.\n"
        "4. Preserve example_id, group_id and split. Save edited file as reviewed-annotations.jsonl.\n"
        "   Or edit review.csv, then apply only your actual reviews:\n"
        f"   python -m jobs.finetune.apply_reviews {args.output.relative_to(ROOT).as_posix()}/annotations.jsonl review.csv\n"
        "       --output reviewed-annotations.jsonl\n"
        "5. python -m jobs.finetune.export reviewed-annotations.jsonl --output data/runtime/reviewed\n"
        "6. On CUDA: python -m jobs.finetune.train reviewed-annotations.jsonl --qlora --max-length 2048\n\n"
        "Clone/cosmetic/minor-improvement contrasts add differentiation labels; high-demand/growth\n"
        "and strong unmet-feature claims remain unsupported. Additional\n"
        "curated competitor/feature/growth evidence is needed for full per-dimension anchor coverage.\n"
        "Effort estimates are assumptions. Source snippets are reused across some families; evaluate\n"
        "generalization cautiously. sources.jsonl retains public URLs and original attribution text.\n"
        "Do not treat inclusion as a blanket license to redistribute all upstream product content.\n",
        encoding="utf-8",
    )
    manifest["provenance"] = {"label_origin": "ai_draft", "labeler": "Codex",
                              "specification_sha256": sha256(ROOT / "jobs/finetune/draft_specs.json"),
                              "contrast_specification_sha256": sha256(ROOT / "jobs/finetune/contrast_cases.json"),
                              "snapshot_sha256": sha256(ROOT / "data/snapshots/public-cards.json.gz")}
    manifest["pipeline_sha256"] = {name: sha256(ROOT / name) for name in (
        "jobs/finetune/package_data.py", "jobs/finetune/train.py", "jobs/finetune/dataset.py",
        "jobs/finetune/export.py", "app/scoring_context.py",
        "jobs/finetune/apply_reviews.py",
    )}
    manifest["rubric_sha256"] = {p.name: sha256(p) for p in (ROOT / "rubrics").glob("*.json")}
    manifest["files"] = {p.name: sha256(p) for p in args.output.iterdir() if p.is_file()}
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    archive = bundle(args.output, args.bundle)
    print(json.dumps({"dataset": str(args.output), "bundle": str(archive), **manifest}, indent=2))


if __name__ == "__main__":
    main()

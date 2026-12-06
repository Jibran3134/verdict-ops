import hashlib
import json
from pathlib import Path

from app.schemas import DIMENSIONS, DimensionScore, Evidence, IdeaInput, Profile


def encode_training_example(row, tokenizer, max_length, pad_to_max_length=True):
    """Reject oversized sequences before training; never cut away the target JSON."""
    messages = row["messages"]
    prompt_ids = tokenizer.apply_chat_template(messages[:-1], tokenize=True, add_generation_prompt=True, return_dict=False)
    full_ids = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=False, return_dict=False)
    identifier = row.get("example_id", row.get("idea_id", "unknown"))
    if len(full_ids) > max_length:
        raise ValueError(f"Example {identifier} needs {len(full_ids)} tokens; --max-length is {max_length}. "
                         "Curate shorter context or increase the sequence budget; no target was truncated.")
    if full_ids[:len(prompt_ids)] != prompt_ids or len(prompt_ids) >= len(full_ids):
        raise ValueError(f"Example {identifier} has an invalid assistant boundary or no supervised target")
    pad_count = max_length - len(full_ids) if pad_to_max_length else 0
    return {
        "input_ids": full_ids + [tokenizer.pad_token_id] * pad_count,
        "attention_mask": [1] * len(full_ids) + [0] * pad_count,
        "labels": [-100] * len(prompt_ids) + full_ids[len(prompt_ids):] + [-100] * pad_count,
    }


def validate_and_split(path: Path, verdict_idea_ids: set[str] | None = None):
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if len({(row["idea_id"], row["dimension"]) for row in rows}) != len(rows):
        raise ValueError("Duplicate idea/dimension rows would inflate the dataset")
    forbidden = verdict_idea_ids or set()
    train, test = [], []
    dimensions = set()
    checked = 0
    def group(row):
        return row.get("group_id", row["idea_id"])
    reviewed_ids = {group(row) for row in rows if row.get("human_checked")}
    assignments = {}
    for row in rows:
        if row.get("split") in ("train", "evaluation", "validation", "test"):
            if group(row) in assignments and assignments[group(row)] != row["split"]:
                raise ValueError("An idea family cannot cross training and evaluation splits")
            assignments[group(row)] = row["split"]
    for row in rows:
        if row["idea_id"] in forbidden or group(row) in forbidden:
            raise ValueError("Verdict evaluation ideas must never enter scoring training/evaluation data")
        if row.get("label_status") != "labeled" or "score" not in row or not row.get("reason", "").strip():
            raise ValueError("Dataset contains unlabeled tasks")
        profile = Profile.model_validate(row.get("profile"))
        idea = IdeaInput.model_validate(row["idea"])
        evidence = [Evidence.model_validate(item).model_dump(mode="json") for item in row["evidence"]]
        if len(evidence) > 6 or any(len(item["quote"]) > 450 for item in evidence):
            raise ValueError("Curate at most six excerpts of at most 450 characters to match inference")
        if len({item["evidence_id"] for item in evidence}) != len(evidence):
            raise ValueError("Duplicate evidence excerpts")
        if row.get("annotation_purpose") == "practice":
            raise ValueError("Practice annotations are never training data")
        if row.get("annotation_schema_version"):
            if not row.get("context_confirmed"):
                raise ValueError("Annotation context has not been confirmed")
        if row["score"] is None and row.get("confidence") != 0:
            raise ValueError("An explicitly labeled abstention must have confidence zero")
        supplied = {item["evidence_id"] for item in evidence}
        citations = row.get("selected_evidence_ids", [item["evidence_id"] for item in evidence]) if row["score"] is not None else []
        if not set(citations) <= supplied:
            raise ValueError("Label cites evidence outside its supplied context")
        if row["dimension"] == "feasibility" and row["score"] is not None and not idea.estimated_hours:
            raise ValueError("Feasibility needs an effort estimate or an explicit abstention")
        score = DimensionScore(
            dimension=row["dimension"],
            score=row["score"],
            confidence=row["confidence"],
            evidence_ids=citations,
            reason=row["reason"],
            model="scorer",
        )
        if row.get("human_checked") and row.get("split") in ("train", "validation"):
            raise ValueError("Checked gold belongs in the final test/evaluation split")
        checked += bool(row.get("human_checked"))
        dimensions.add(row["dimension"])
        from app.agents import GROUPS, feature_scores
        from app.scoring_context import scoring_messages

        scorer_group = next(name for name, dimensions in GROUPS.items() if score.dimension in dimensions)
        features = next(item["features"] for item in feature_scores(scorer_group, idea, profile, evidence)["scores"] if item["dimension"] == score.dimension)
        output = {
            "example_id": row.get("example_id", f"{row['idea_id']}:{row['dimension']}"),
            "idea_id": row["idea_id"],
            "dimension": row["dimension"],
            "group_id": group(row),
            "human_checked": row.get("human_checked", False),
            "split": assignments.get(group(row), "evaluation" if group(row) in reviewed_ids else "train"),
            "messages": scoring_messages(score.dimension, idea, profile, evidence, features)
            + [{"role": "assistant", "content": score.model_dump_json()}],
        }
        # Human-reviewed ideas are reserved for evaluation as a group, never split by dimension row.
        assigned = assignments.get(group(row))
        if assigned == "train" and group(row) in reviewed_ids:
            raise ValueError("Hand-checked evaluation families cannot enter training")
        is_test = assigned != "train" if assigned else (
            group(row) in reviewed_ids or int(hashlib.sha256(group(row).encode()).hexdigest()[:8], 16) % 5 == 0
        )
        output["split"] = assigned or ("evaluation" if is_test else "train")
        (test if is_test else train).append(output)
    if len(rows) < 300 or checked < 60 or len(dimensions) != 6:
        raise ValueError("Need 300 labeled examples, 60 hand-checked examples, and all six dimensions")
    if not train or not test:
        raise ValueError("Need disjoint train and test ideas")
    if len(train) < 300:
        raise ValueError(
            "Need at least 300 training examples after holding evaluation ideas out; label more ideas"
        )
    assert not {r["idea_id"] for r in train} & {r["idea_id"] for r in test}
    assert not {row["group_id"] for row in train} & {row["group_id"] for row in test}
    return train, test


def validate_project_three_way(path: Path, verdict_idea_ids: set[str] | None = None):
    """PDF guide §6.1 p4: counts, dimensions, score levels and checked evaluation.

    Dates, two named reviewers, every anchor per dimension/split, 60 validation
    rows and fixed class ceilings are not PDF requirements. Distribution
    diagnostics remain separate; schema/evidence and isolation guards remain.
    """
    original = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if {row.get("split") for row in original} != {"train", "validation", "test"}:
        raise ValueError("Three-way data requires explicit train, validation and test assignments")
    train, held = validate_and_split(path, verdict_idea_ids)
    validation = [row for row in held if row["split"] == "validation"]
    test = [row for row in held if row["split"] == "test"]
    if not validation or sum(bool(row["human_checked"]) for row in test) < 60:
        raise ValueError("Need a validation split and at least 60 hand-checked final-test examples")
    training = [row for row in original if row["split"] == "train"]
    if not set(range(6)) <= {row["score"] for row in training if row["score"] is not None}:
        raise ValueError("Training data must cover all score levels 0-5 overall")
    if {row["dimension"] for row in training} != {d.value for d in DIMENSIONS}:
        raise ValueError("Training data must cover all six dimensions")
    source_sets = {split: {e["card_id"] for row in original if row["split"] == split for e in row["evidence"]}
                   for split in ("train", "validation", "test")}
    if any(source_sets[a] & source_sets[b] for a, b in (("train", "validation"), ("train", "test"), ("validation", "test"))):
        raise ValueError("Source cards cross train/validation/test splits")
    return train, validation, test


def validate_three_way(path: Path, verdict_idea_ids: set[str] | None = None):
    """Keep final-test labels out of model fitting, validation loss and checkpoint selection."""
    original = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
    if {row.get("split") for row in original} != {"train", "validation", "test"}:
        raise ValueError("Three-way data requires explicit train, validation and test assignments")
    train, held = validate_and_split(path, verdict_idea_ids)
    validation = [r for r in held if r["split"] == "validation"]
    test = [r for r in held if r["split"] == "test"]
    if len(validation) < 60 or len(test) < 60 or sum(bool(r["human_checked"]) for r in test) < 60:
        raise ValueError("Need 60 validation rows and 60 independently checked final-test rows")
    for split in ("train", "validation", "test"):
        rows = [r for r in original if r["split"] == split]
        for dimension in ("demand_pain", "competition", "differentiation", "feasibility", "risk", "learning"):
            labels = [r for r in rows if r["dimension"] == dimension]
            if not labels or not set(range(6)) <= {r["score"] for r in labels if r["score"] is not None}:
                raise ValueError(f"{split}/{dimension} lacks numeric score anchors 0-5")
            if sum(r["score"] is None for r in labels) / len(labels) > 0.20:
                raise ValueError(f"{split}/{dimension} has too many abstentions")
            from collections import Counter
            if max(Counter(r["score"] for r in labels).values()) / len(labels) > .35:
                raise ValueError(f"{split}/{dimension} has a dominant score class above 35%")
    for dimension in ("demand_pain", "competition", "differentiation", "feasibility", "risk", "learning"):
        gold = [r for r in original if r["split"] == "test" and r.get("human_checked") and r["dimension"] == dimension]
        if not set(range(6)) <= {r["score"] for r in gold if r["score"] is not None}:
            raise ValueError(f"Checked final-test labels lack score coverage for {dimension}")
    source_sets = {
        split: {e["card_id"] for r in original if r["split"] == split for e in r["evidence"]}
        for split in ("train", "validation", "test")
    }
    if any(source_sets[a] & source_sets[b] for a, b in (("train", "validation"), ("train", "test"), ("validation", "test"))):
        raise ValueError("Source cards cross train/validation/test splits")
    return train, validation, test

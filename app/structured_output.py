"""Strict hosted JSON schemas for one-dimension scorer responses."""

from app.schemas import DIMENSIONS


def dimension_score_schema(dimension: str | None, *, include_assessment: bool = False) -> dict:
    allowed = {item.value for item in DIMENSIONS}
    if dimension is not None and dimension not in allowed:
        raise ValueError("Unknown scorer dimension")

    properties = {
        "dimension": {"type": "string", "enum": [dimension] if dimension is not None else sorted(allowed)},
        "score": {
            "anyOf": [
                {"type": "number", "minimum": 0, "maximum": 5},
                {"type": "null"},
            ]
        },
        "confidence": {"type": "number", "minimum": 0, "maximum": 1},
        "evidence_ids": {"type": "array", "items": {"type": "string"}},
        "features": {"type": "object", "properties": {}, "additionalProperties": False},
        "reason": {"type": "string"},
        "rubric_version": {"type": "string", "enum": ["v1"]},
        "model": {"type": "string"},
    }
    required = list(properties)
    if include_assessment:
        properties["assessment"] = {
            "type": "object",
            "properties": {
                "risk_blocker": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                "duplicate_product": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                "claim": {"anyOf": [{"type": "string"}, {"type": "null"}]},
            },
            "required": ["risk_blocker", "duplicate_product", "claim"],
            "additionalProperties": False,
        }
        required.append("assessment")

    return {
        "type": "object",
        "properties": properties,
        "required": required,
        "additionalProperties": False,
    }


def groq_json_schema(dimension: str | None, *, include_assessment: bool = False) -> dict:
    return {
        "type": "json_schema",
        "json_schema": {
            "name": f"{dimension}_dimension_score" if dimension else "dimension_score",
            "strict": True,
            "schema": dimension_score_schema(dimension, include_assessment=include_assessment),
        },
    }

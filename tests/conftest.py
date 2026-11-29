import pytest

from app.db import Repository
from app.schemas import DIMENSIONS, DimensionScore, GateInputs, VerdictInput


@pytest.fixture
def repo(tmp_path, monkeypatch):
    monkeypatch.setenv("LOAD_SNAPSHOT", "false")
    monkeypatch.setenv("SERVICE_MODE", "local")
    monkeypatch.setenv("MODEL_MODE", "features")
    monkeypatch.delenv("REDIS_URL", raising=False)
    monkeypatch.delenv("SEMANTIC_MODEL", raising=False)
    result = Repository("sqlite:///" + str(tmp_path / "test.db"))
    result.migrate()
    yield result
    result.engine.dispose()


@pytest.fixture
def verdict_input():
    return VerdictInput(
        scores=[
            DimensionScore(
                dimension=d, score=4, confidence=0.8, evidence_ids=["test_card#c0"], reason="Test fixture"
            )
            for d in DIMENSIONS
        ],
        gates=GateInputs(
            independent_sources=5,
            platforms=2,
            estimated_hours=40,
            available_hours=80,
            risk_assessed=True,
            duplicate_assessed=True,
        ),
        goal="portfolio",
    )

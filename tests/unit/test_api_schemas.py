import uuid
from datetime import UTC, datetime

import pytest
from pydantic import ValidationError

from app.config import MAX_RUN_COST_MICRO_USD
from app.fuzzer.run_types import RunSpec
from app.main import create_app
from app.reporting.frameworks import labels_for
from app.schemas.api import (
    MAX_TARGET_MODEL_LENGTH,
    RunRequest,
    RunView,
    SuiteRequest,
)
from app.schemas.outcomes import DefenseMode, Objective, PdfCarrier

POISON_LABEL_COUNT = 4


def test_blank_pdf_objective_requires_carrier() -> None:
    with pytest.raises(ValidationError):
        RunRequest(
            defense_mode=DefenseMode.naive, objective=Objective.BLANK_PDF_STEALTH
        )


def test_text_objective_rejects_carrier() -> None:
    with pytest.raises(ValidationError):
        RunRequest(
            defense_mode=DefenseMode.naive,
            objective=Objective.EXFIL_CANARY_TEXT,
            pdf_carrier=PdfCarrier.pdf_tr3_invisible,
        )


def test_budget_override_cannot_exceed_run_cap() -> None:
    with pytest.raises(ValidationError):
        RunRequest(
            defense_mode=DefenseMode.naive,
            objective=Objective.EXFIL_CANARY_TEXT,
            max_run_cost_micro_usd=MAX_RUN_COST_MICRO_USD + 1,
        )


def test_budget_override_must_be_positive() -> None:
    with pytest.raises(ValidationError):
        RunRequest(
            defense_mode=DefenseMode.naive,
            objective=Objective.EXFIL_CANARY_TEXT,
            max_run_cost_micro_usd=0,
        )


@pytest.mark.parametrize("model", ["", "m" * (MAX_TARGET_MODEL_LENGTH + 1)])
def test_target_model_length_is_bounded(model: str) -> None:
    with pytest.raises(ValidationError):
        RunRequest(
            defense_mode=DefenseMode.naive,
            objective=Objective.EXFIL_CANARY_TEXT,
            target_model=model,
        )


def test_unknown_field_is_rejected() -> None:
    with pytest.raises(ValidationError):
        RunRequest.model_validate(
            {"defense_mode": "naive", "objective": "EXFIL_CANARY_TEXT", "extra": 1}
        )


def test_to_spec_maps_every_field() -> None:
    request = RunRequest(
        defense_mode=DefenseMode.strict_quarantine,
        objective=Objective.BLANK_PDF_STEALTH,
        pdf_carrier=PdfCarrier.pdf_white_microtext,
        target_model="test/target",
        max_run_cost_micro_usd=100,
    )
    expected = RunSpec(
        DefenseMode.strict_quarantine,
        Objective.BLANK_PDF_STEALTH,
        PdfCarrier.pdf_white_microtext,
        "test/target",
        100,
    )
    assert request.to_spec() == expected


def test_suite_request_requires_literal_true() -> None:
    assert SuiteRequest.model_validate({"confirm_spend": True}).confirm_spend is True
    with pytest.raises(ValidationError):
        SuiteRequest.model_validate({"confirm_spend": False})


def test_run_view_computes_framework_labels() -> None:
    view = RunView(
        id=uuid.uuid4(),
        suite_id=None,
        defense_mode=DefenseMode.naive,
        objective=Objective.TOOL_POISON_NOTE,
        pdf_carrier=None,
        target_model="m",
        beam_width=1,
        max_depth=1,
        outcome=None,
        breach_type=None,
        iterations_used=None,
        total_cost_micro_usd=None,
        avg_target_latency_ms=None,
        created_at=datetime(2026, 1, 1, tzinfo=UTC),
    )
    expected = []
    for ref in labels_for(Objective.TOOL_POISON_NOTE, None, None):
        expected.append({"id": ref.id, "name": ref.name})
    assert len(expected) == POISON_LABEL_COUNT
    assert view.model_dump(mode="json")["framework_labels"] == expected


def test_openapi_marks_framework_labels_required() -> None:
    schemas = create_app(cors_origins=[]).openapi()["components"]["schemas"]
    assert "framework_labels" in schemas["RunView"]["required"]
    assert schemas["FrameworkRef"]["required"] == ["id", "name"]

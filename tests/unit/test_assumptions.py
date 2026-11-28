import math
from pathlib import Path
from typing import Any

import pytest
import yaml

from app.core.assumptions import (
    Assumption,
    Assumptions,
    parse_assumptions,
    unverified_keys,
)
from app.core.models import DomainError


def _valid_entry(**overrides: Any) -> dict[str, Any]:
    entry: dict[str, Any] = {
        "value": 0.65,
        "unit": "dimensionless",
        "source": "https://example.org/study",
        "confidence": "medium",
        "verified": True,
    }
    entry.update(overrides)
    return entry


def test_repo_assumptions_yaml_loads_without_required_keys() -> None:
    """config/assumptions.yaml parses and surfaces placeholder as unverified."""
    raw = yaml.safe_load(Path("config/assumptions.yaml").read_text(encoding="utf-8"))
    assumptions = parse_assumptions(raw)
    assert isinstance(assumptions, Assumptions)
    item = assumptions.get("indoor.penetration_factor")
    assert item.value is None
    assert item.verified is False
    assert "indoor.penetration_factor" in unverified_keys(assumptions)


def test_assumptions_get_unknown_key_raises_domain_error() -> None:
    """Assumptions.get raises DomainError for an unknown key."""
    assumptions = parse_assumptions({"a": _valid_entry()})
    assert assumptions.get("a").value == 0.65
    with pytest.raises(DomainError, match="missing.key"):
        assumptions.get("missing.key")


def test_parse_assumptions_rejects_null_for_required_key() -> None:
    """null value is rejected when key is in required_keys, or if required key is absent."""
    raw = yaml.safe_load(Path("config/assumptions.yaml").read_text(encoding="utf-8"))
    with pytest.raises(DomainError, match="indoor.penetration_factor"):
        parse_assumptions(raw, required_keys=("indoor.penetration_factor",))
    with pytest.raises(DomainError, match="absent.key"):
        parse_assumptions(raw, required_keys=("absent.key",))


@pytest.mark.parametrize("missing_field", ["value", "unit", "source", "confidence", "verified"])
def test_parse_assumptions_rejects_missing_required_fields(missing_field: str) -> None:
    """Every entry must have value, unit, source, confidence, and verified."""
    entry = _valid_entry()
    del entry[missing_field]
    with pytest.raises(DomainError):
        parse_assumptions({"k": entry})


@pytest.mark.parametrize(
    "bad_source", ["", "   ", "to verify", "TO VERIFY", "none", "Unknown", "TBD"]
)
def test_verified_true_rejects_empty_or_placeholder_source(bad_source: str) -> None:
    """verified: true requires a real source, not empty or placeholder text."""
    with pytest.raises(DomainError):
        parse_assumptions({"k": _valid_entry(verified=True, source=bad_source)})


def test_verified_false_allows_placeholder_source() -> None:
    """verified: false accepts a placeholder source."""
    assumptions = parse_assumptions(
        {"k": _valid_entry(verified=False, source="to verify", value=None)}
    )
    item = assumptions.get("k")
    assert isinstance(item, Assumption)
    assert item.verified is False
    assert unverified_keys(assumptions) == ["k"]


@pytest.mark.parametrize(
    "bad_overrides",
    [
        {"value": True},
        {"value": "0.5"},
        {"value": math.nan},
        {"value": math.inf},
        {"unit": ""},
        {"source": 123},
        {"confidence": "certain"},
        {"verified": "yes"},
    ],
)
def test_parse_assumptions_rejects_invalid_field_types(bad_overrides: dict[str, Any]) -> None:
    """Invalid field types, non-finite floats, or invalid confidence raise DomainError."""
    with pytest.raises(DomainError):
        parse_assumptions({"k": _valid_entry(**bad_overrides)})


def test_parse_assumptions_rejects_non_mapping_root_and_entry() -> None:
    """Non-mapping root or entry raises DomainError."""
    with pytest.raises(DomainError):
        parse_assumptions([])  # type: ignore[arg-type]
    with pytest.raises(DomainError):
        parse_assumptions({"k": "not-a-dict"})
    with pytest.raises(DomainError):
        parse_assumptions({"": _valid_entry()})

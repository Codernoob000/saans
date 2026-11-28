import math

import pytest
from hypothesis import given, settings
from hypothesis import strategies as st

from app.core.assumptions import parse_assumptions
from app.core.models import DomainError

_KEYS = st.text(
    alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd"), whitelist_characters="._"),
    min_size=1,
    max_size=30,
)
_NON_EMPTY_STR = st.text(
    alphabet=st.characters(whitelist_categories=("Ll", "Lu", "Nd"), whitelist_characters=" .:/-_"),
    min_size=1,
    max_size=40,
).filter(lambda s: s.strip().lower() not in {"", "to verify", "none", "unknown", "tbd"})


@given(
    key=_KEYS,
    value=st.floats(min_value=-1e6, max_value=1e6, allow_nan=False, allow_infinity=False),
    unit=_NON_EMPTY_STR,
    source=_NON_EMPTY_STR,
    confidence=st.sampled_from(["low", "medium", "high"]),
    verified=st.booleans(),
)
@settings(max_examples=250)
def test_valid_assumption_round_trips_unchanged(
    key: str,
    value: float,
    unit: str,
    source: str,
    confidence: str,
    verified: bool,
) -> None:
    """Valid assumption entries round-trip through parse_assumptions unchanged."""
    raw = {
        key: {
            "value": value,
            "unit": unit,
            "source": source,
            "confidence": confidence,
            "verified": verified,
        }
    }
    parsed = parse_assumptions(raw)
    item = parsed.get(key)
    assert item.key == key
    assert item.value == value
    assert item.unit == unit
    assert item.source == source
    assert item.confidence == confidence
    assert item.verified is verified


@given(bad_val=st.sampled_from([math.nan, math.inf, -math.inf]))
@settings(max_examples=250)
def test_non_finite_values_raise_domain_error(bad_val: float) -> None:
    """Non-finite float values always raise DomainError."""
    raw = {
        "k": {
            "value": bad_val,
            "unit": "dimensionless",
            "source": "https://example.org",
            "confidence": "low",
            "verified": False,
        }
    }
    with pytest.raises(DomainError):
        parse_assumptions(raw)

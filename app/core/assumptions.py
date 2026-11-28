"""Pure loader and validator for config/assumptions.yaml (no I/O, no YAML, no clock)."""

from __future__ import annotations

import math
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from types import MappingProxyType

from app.core.models import DomainError

REQUIRED_ENTRY_KEYS: frozenset[str] = frozenset(
    {"value", "unit", "source", "confidence", "verified"}
)
VALID_CONFIDENCE: frozenset[str] = frozenset({"low", "medium", "high"})
_PLACEHOLDER_SOURCES: frozenset[str] = frozenset({"to verify", "none", "unknown", "tbd"})


@dataclass(frozen=True, slots=True)
class Assumption:
    """Single validated physical or emission assumption entry."""

    key: str
    value: float | None
    unit: str
    source: str
    confidence: str
    verified: bool


@dataclass(frozen=True, slots=True)
class Assumptions:
    """Immutable mapping of assumption keys to validated Assumption entries."""

    entries: Mapping[str, Assumption]

    def get(self, key: str) -> Assumption:
        """Return Assumption for key, or raise DomainError if unknown."""
        item = self.entries.get(key)
        if item is None:
            raise DomainError(f"Unknown assumption key: {key}")
        return item


def _parse_value(raw_val: object, key: str) -> float | None:
    """Validate an assumption numeric value (finite float/int, or None)."""
    if raw_val is None:
        return None
    if isinstance(raw_val, bool) or not isinstance(raw_val, (int, float)):
        raise DomainError(f"Assumption '{key}' value must be numeric or null, got {raw_val!r}")
    num = float(raw_val)
    if not math.isfinite(num):
        raise DomainError(f"Assumption '{key}' value must be finite, got {raw_val!r}")
    return num


def _parse_entry(key: str, raw_entry: object) -> Assumption:
    """Validate and construct a single Assumption from a raw config mapping."""
    if not isinstance(raw_entry, Mapping):
        raise DomainError(f"Assumption '{key}' must be a mapping")
    missing = REQUIRED_ENTRY_KEYS - set(raw_entry.keys())
    if missing:
        raise DomainError(f"Assumption '{key}' missing keys: {sorted(missing)}")

    value = _parse_value(raw_entry["value"], key)
    unit = raw_entry["unit"]
    source = raw_entry["source"]
    confidence = raw_entry["confidence"]
    verified = raw_entry["verified"]

    if not isinstance(unit, str) or not unit.strip():
        raise DomainError(f"Assumption '{key}' unit must be a non-empty string")
    if not isinstance(source, str):
        raise DomainError(f"Assumption '{key}' source must be a string")
    if not isinstance(confidence, str) or confidence not in VALID_CONFIDENCE:
        raise DomainError(f"Assumption '{key}' invalid confidence: {confidence!r}")
    if not isinstance(verified, bool):
        raise DomainError(f"Assumption '{key}' verified must be a bool")
    if verified and (not source.strip() or source.strip().lower() in _PLACEHOLDER_SOURCES):
        raise DomainError(f"Assumption '{key}' verified=true requires a real source")

    return Assumption(
        key=key,
        value=value,
        unit=unit,
        source=source,
        confidence=confidence,
        verified=verified,
    )


def parse_assumptions(
    raw: Mapping[str, object],
    required_keys: Iterable[str] = (),
) -> Assumptions:
    """Validate raw assumptions mapping; reject null values for keys in required_keys."""
    if not isinstance(raw, Mapping):
        raise DomainError("Assumptions config root must be a mapping")

    entries: dict[str, Assumption] = {}
    for key, raw_entry in raw.items():
        if not isinstance(key, str) or not key:
            raise DomainError(f"Assumption key must be a non-empty string, got {key!r}")
        entries[key] = _parse_entry(key, raw_entry)

    for req in required_keys:
        item = entries.get(req)
        if item is None or item.value is None:
            raise DomainError(f"Required assumption '{req}' is missing or null")

    return Assumptions(entries=MappingProxyType(entries))


def unverified_keys(assumptions: Assumptions) -> list[str]:
    """Return sorted keys whose entries have verified=False."""
    return sorted(k for k, v in assumptions.entries.items() if not v.verified)

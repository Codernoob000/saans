"""Pure sensitivity-shift and advice-matrix rules (no I/O, no YAML, no clock)."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

from app.core.models import Activity, Advice, Band, DomainError, Household

ADVICE_LEVEL_ORDER: dict[str, int] = {
    "normal": 0,
    "caution": 1,
    "limit": 2,
    "avoid": 3,
}

_BAND_BY_NAME: dict[str, Band] = {b.name.lower(): b for b in Band}


@dataclass(frozen=True, slots=True)
class Thresholds:
    """Validated sensitivity, mask, and (Band, Activity) -> Advice configuration."""

    child_max_age: int
    senior_min_age: int
    shift: int
    mask_min_band: Band
    matrix: Mapping[tuple[Band, Activity], Advice]


def _require_mapping(obj: object, label: str) -> Mapping[str, object]:
    """Ensure obj is a Mapping and return it."""
    if not isinstance(obj, Mapping):
        raise DomainError(f"Expected mapping for {label}")
    return obj


def _parse_advice_entry(entry_obj: object, label: str) -> Advice:
    """Parse and validate a single advice_matrix cell."""
    entry = _require_mapping(entry_obj, label)
    level = entry.get("level")
    allowed = entry.get("allowed")
    note_key = entry.get("note_key")
    if not isinstance(level, str) or level not in ADVICE_LEVEL_ORDER:
        raise DomainError(f"Invalid level in {label}: {level!r}")
    if not isinstance(allowed, bool):
        raise DomainError(f"Invalid allowed flag in {label}: {allowed!r}")
    if not isinstance(note_key, str) or not note_key:
        raise DomainError(f"Invalid note_key in {label}: {note_key!r}")
    return Advice(level=level, allowed=allowed, note_key=note_key)


def _validate_monotonicity(matrix: Mapping[tuple[Band, Activity], Advice]) -> None:
    """Reject any matrix where a higher Band is less restrictive for the same Activity."""
    ordered_bands = tuple(Band)
    for act in Activity:
        for prev_band, next_band in zip(ordered_bands, ordered_bands[1:], strict=False):
            prev_adv = matrix[(prev_band, act)]
            next_adv = matrix[(next_band, act)]
            if ADVICE_LEVEL_ORDER[next_adv.level] < ADVICE_LEVEL_ORDER[prev_adv.level]:
                raise DomainError(
                    f"advice_matrix must be monotone for {act.value}: "
                    f"{prev_band.name} ({prev_adv.level}) -> {next_band.name} ({next_adv.level})"
                )
            if not prev_adv.allowed and next_adv.allowed:
                raise DomainError(
                    f"advice_matrix must be monotone for {act.value}: "
                    f"{prev_band.name} (allowed=False) -> {next_band.name} (allowed=True)"
                )


def parse_thresholds(raw: Mapping[str, object]) -> Thresholds:
    """Validate and parse raw thresholds config dict into Thresholds."""
    sens = _require_mapping(raw.get("sensitivity"), "sensitivity")
    child_age = sens.get("child_max_age")
    senior_age = sens.get("senior_min_age")
    shift = sens.get("shift")
    if not (isinstance(child_age, int) and isinstance(senior_age, int) and isinstance(shift, int)):
        raise DomainError("sensitivity fields must be integers")
    if shift < 0:
        raise DomainError("sensitivity.shift must be >= 0")

    mask = _require_mapping(raw.get("mask_rules"), "mask_rules")
    mask_band_name = mask.get("min_effective_band")
    if not isinstance(mask_band_name, str) or mask_band_name not in _BAND_BY_NAME:
        raise DomainError(f"Invalid mask_rules.min_effective_band: {mask_band_name!r}")

    raw_matrix = _require_mapping(raw.get("advice_matrix"), "advice_matrix")
    matrix: dict[tuple[Band, Activity], Advice] = {}
    for band in Band:
        band_map = _require_mapping(raw_matrix.get(band.name.lower()), f"advice_matrix.{band.name}")
        for act in Activity:
            matrix[(band, act)] = _parse_advice_entry(
                band_map.get(act.value), f"advice_matrix.{band.name}.{act.value}"
            )

    _validate_monotonicity(matrix)
    return Thresholds(
        child_max_age=child_age,
        senior_min_age=senior_age,
        shift=shift,
        mask_min_band=_BAND_BY_NAME[mask_band_name],
        matrix=matrix,
    )


def sensitivity_shift(household: Household, thresholds: Thresholds) -> int:
    """Return configured shift (+1) if any child, senior, or respiratory flag is present."""
    has_vulnerable = (
        household.children_under_12 > 0
        or household.seniors_65_plus > 0
        or household.respiratory_condition
    )
    return thresholds.shift if has_vulnerable else 0


def effective_band(band: Band, shift: int) -> Band:
    """Shift band upward by shift (rejected if < 0), capped at Band.SEVERE."""
    if shift < 0:
        raise DomainError(f"shift must be >= 0, got {shift}")
    return Band(min(int(band) + shift, int(Band.SEVERE)))


def advice(band: Band, activity: Activity, thresholds: Thresholds) -> Advice:
    """Return Advice for (effective_band, activity) from validated Thresholds."""
    return thresholds.matrix[(band, activity)]


def mask_recommended(band: Band, thresholds: Thresholds) -> bool:
    """Return True when effective_band meets or exceeds configured mask_min_band."""
    return band >= thresholds.mask_min_band

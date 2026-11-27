from pathlib import Path
from typing import Any

import pytest
import yaml

from app.core.models import Activity, Band, DomainError, Household
from app.core.rules import (
    Thresholds,
    advice,
    effective_band,
    mask_recommended,
    parse_thresholds,
    sensitivity_shift,
)


def _load_raw_thresholds() -> dict[str, Any]:
    raw = yaml.safe_load(Path("config/thresholds.yaml").read_text(encoding="utf-8"))
    assert isinstance(raw, dict)
    return raw


def test_parse_thresholds_loads_repo_config() -> None:
    """config/thresholds.yaml parses into a valid Thresholds object."""
    thresholds = parse_thresholds(_load_raw_thresholds())
    assert isinstance(thresholds, Thresholds)
    assert thresholds.child_max_age == 12
    assert thresholds.senior_min_age == 65
    assert thresholds.mask_min_band == Band.POOR


def test_parse_thresholds_rejects_non_monotone_matrix() -> None:
    """A matrix where a higher band is less restrictive raises DomainError."""
    raw = _load_raw_thresholds()
    raw["advice_matrix"]["poor"]["outdoor_play"] = {
        "level": "normal",
        "allowed": True,
        "note_key": "advice.outdoor_play.normal",
        "verified": False,
    }
    with pytest.raises(DomainError, match="monotone"):
        parse_thresholds(raw)


def test_parse_thresholds_rejects_invalid_shape() -> None:
    """Missing band or activity in config raises DomainError."""
    raw = _load_raw_thresholds()
    del raw["advice_matrix"]["severe"]
    with pytest.raises(DomainError):
        parse_thresholds(raw)

    raw2 = _load_raw_thresholds()
    del raw2["advice_matrix"]["good"]["commute"]
    with pytest.raises(DomainError):
        parse_thresholds(raw2)


def test_parse_thresholds_rejects_invalid_fields_and_allowed_flip() -> None:
    """Invalid cell fields, sensitivity values, mask band, or allowed flip raise DomainError."""
    bad_level = _load_raw_thresholds()
    bad_level["advice_matrix"]["good"]["commute"]["level"] = "invalid"
    with pytest.raises(DomainError):
        parse_thresholds(bad_level)

    bad_allowed = _load_raw_thresholds()
    bad_allowed["advice_matrix"]["good"]["commute"]["allowed"] = "yes"
    with pytest.raises(DomainError):
        parse_thresholds(bad_allowed)

    bad_note = _load_raw_thresholds()
    bad_note["advice_matrix"]["good"]["commute"]["note_key"] = ""
    with pytest.raises(DomainError):
        parse_thresholds(bad_note)

    bad_flip = _load_raw_thresholds()
    bad_flip["advice_matrix"]["poor"]["outdoor_play"]["allowed"] = False
    bad_flip["advice_matrix"]["very_poor"]["outdoor_play"] = {
        "level": "avoid",
        "allowed": True,
        "note_key": "advice.outdoor_play.avoid",
    }
    with pytest.raises(DomainError, match="monotone"):
        parse_thresholds(bad_flip)

    bad_sens_type = _load_raw_thresholds()
    bad_sens_type["sensitivity"]["shift"] = "one"
    with pytest.raises(DomainError):
        parse_thresholds(bad_sens_type)

    bad_sens_neg = _load_raw_thresholds()
    bad_sens_neg["sensitivity"]["shift"] = -1
    with pytest.raises(DomainError):
        parse_thresholds(bad_sens_neg)

    bad_mask = _load_raw_thresholds()
    bad_mask["mask_rules"]["min_effective_band"] = "unknown"
    with pytest.raises(DomainError):
        parse_thresholds(bad_mask)


@pytest.mark.parametrize(
    ("household", "expected_shift"),
    [
        (
            Household(
                adults=2, children_under_12=0, seniors_65_plus=0, respiratory_condition=False
            ),
            0,
        ),
        (
            Household(
                adults=1, children_under_12=1, seniors_65_plus=0, respiratory_condition=False
            ),
            1,
        ),
        (
            Household(
                adults=1, children_under_12=0, seniors_65_plus=1, respiratory_condition=False
            ),
            1,
        ),
        (
            Household(adults=1, children_under_12=0, seniors_65_plus=0, respiratory_condition=True),
            1,
        ),
        (
            Household(adults=2, children_under_12=2, seniors_65_plus=1, respiratory_condition=True),
            1,
        ),
    ],
)
def test_sensitivity_shift_is_binary_not_additive(
    household: Household,
    expected_shift: int,
) -> None:
    """Sensitivity shift is +1 for any vulnerable group, never additive."""
    thresholds = parse_thresholds(_load_raw_thresholds())
    assert sensitivity_shift(household, thresholds) == expected_shift


def test_effective_band_caps_at_severe_and_rejects_negative_shift() -> None:
    """effective_band caps at Band.SEVERE and raises DomainError on negative shift."""
    assert effective_band(Band.MODERATE, 0) == Band.MODERATE
    assert effective_band(Band.MODERATE, 1) == Band.POOR
    assert effective_band(Band.SEVERE, 1) == Band.SEVERE
    with pytest.raises(DomainError):
        effective_band(Band.GOOD, -1)


def test_advice_and_mask_recommended() -> None:
    """advice and mask_recommended reflect the configured matrix and mask band."""
    thresholds = parse_thresholds(_load_raw_thresholds())
    good_play = advice(Band.GOOD, Activity.OUTDOOR_PLAY, thresholds)
    severe_play = advice(Band.SEVERE, Activity.OUTDOOR_PLAY, thresholds)
    assert good_play.allowed is True
    assert severe_play.allowed is False
    assert mask_recommended(Band.MODERATE, thresholds) is False
    assert mask_recommended(Band.POOR, thresholds) is True

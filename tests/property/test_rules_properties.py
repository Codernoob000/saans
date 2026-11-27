from pathlib import Path

import yaml
from hypothesis import given, settings
from hypothesis import strategies as st

from app.core.models import Activity, Band, Household
from app.core.rules import (
    ADVICE_LEVEL_ORDER,
    advice,
    effective_band,
    parse_thresholds,
    sensitivity_shift,
)

_THRESHOLDS = parse_thresholds(
    yaml.safe_load(Path("config/thresholds.yaml").read_text(encoding="utf-8"))
)
_BANDS = st.sampled_from(list(Band))
_ACTIVITIES = st.sampled_from(list(Activity))
_HOUSEHOLDS = st.builds(
    Household,
    adults=st.integers(min_value=1, max_value=10),
    children_under_12=st.integers(min_value=0, max_value=10),
    seniors_65_plus=st.integers(min_value=0, max_value=10),
    respiratory_condition=st.booleans(),
)


@given(band_lo=_BANDS, band_hi=_BANDS, household=_HOUSEHOLDS, activity=_ACTIVITIES)
@settings(max_examples=250)
def test_worse_air_never_yields_less_restrictive_advice(
    band_lo: Band,
    band_hi: Band,
    household: Household,
    activity: Activity,
) -> None:
    """For a fixed household and activity, higher band never loosens advice."""
    lo, hi = (band_lo, band_hi) if band_lo <= band_hi else (band_hi, band_lo)
    shift = sensitivity_shift(household, _THRESHOLDS)
    adv_lo = advice(effective_band(lo, shift), activity, _THRESHOLDS)
    adv_hi = advice(effective_band(hi, shift), activity, _THRESHOLDS)

    assert ADVICE_LEVEL_ORDER[adv_hi.level] >= ADVICE_LEVEL_ORDER[adv_lo.level]
    if not adv_lo.allowed:
        assert not adv_hi.allowed


@given(band=_BANDS, household=_HOUSEHOLDS, activity=_ACTIVITIES)
@settings(max_examples=250)
def test_adding_vulnerable_member_never_loosens_advice(
    band: Band,
    household: Household,
    activity: Activity,
) -> None:
    """Adding a child, senior, or respiratory flag never yields less restrictive advice."""
    more_vulnerable = Household(
        adults=household.adults,
        children_under_12=household.children_under_12 + 1,
        seniors_65_plus=household.seniors_65_plus,
        respiratory_condition=True,
    )
    adv_base = advice(
        effective_band(band, sensitivity_shift(household, _THRESHOLDS)),
        activity,
        _THRESHOLDS,
    )
    adv_vuln = advice(
        effective_band(band, sensitivity_shift(more_vulnerable, _THRESHOLDS)),
        activity,
        _THRESHOLDS,
    )

    assert ADVICE_LEVEL_ORDER[adv_vuln.level] >= ADVICE_LEVEL_ORDER[adv_base.level]
    if not adv_base.allowed:
        assert not adv_vuln.allowed

from pathlib import Path

import yaml
from hypothesis import given, settings
from hypothesis import strategies as st

from app.core.models import Activity, HourlyReading
from app.core.rules import parse_thresholds
from app.core.windows import (
    WAKING_END_HOUR,
    WAKING_START_HOUR,
    best_window,
    score_hours,
)

_THRESHOLDS = parse_thresholds(
    yaml.safe_load(Path("config/thresholds.yaml").read_text(encoding="utf-8"))
)
_ACTIVITIES = st.sampled_from([Activity.OUTDOOR_PLAY, Activity.COMMUTE, Activity.VENTILATION])


@st.composite
def _hourly_series(draw: st.DrawFn) -> list[HourlyReading]:
    pm25_vals = draw(
        st.lists(
            st.floats(min_value=0.0, max_value=450.0, allow_nan=False, allow_infinity=False),
            min_size=24,
            max_size=24,
        )
    )
    forecast_flags = draw(st.lists(st.booleans(), min_size=24, max_size=24))
    return [
        HourlyReading(
            time_iso=f"2026-11-28T{h:02d}:00+05:30",
            hour=h,
            pm25_ugm3=pm25_vals[h],
            pm10_ugm3=pm25_vals[h] * 1.2,
            is_forecast=forecast_flags[h],
        )
        for h in range(24)
    ]


@given(
    hourly=_hourly_series(),
    activity=_ACTIVITIES,
    shift=st.integers(min_value=0, max_value=1),
    min_len=st.integers(min_value=1, max_value=3),
)
@settings(max_examples=250)
def test_best_window_invariants(
    hourly: list[HourlyReading],
    activity: Activity,
    shift: int,
    min_len: int,
) -> None:
    """Returned window is inside waking hours, forecast-only, allowed, and >= min_len."""
    scores = score_hours(hourly, shift=shift, thresholds=_THRESHOLDS)
    win = best_window(scores, activity, min_len)
    if win is None:
        return

    assert WAKING_START_HOUR <= win.start_hour <= win.end_hour <= WAKING_END_HOUR
    assert win.end_hour - win.start_hour + 1 >= min_len

    by_hour = {s.hour: s for s in scores}
    for h in range(win.start_hour, win.end_hour + 1):
        slot = by_hour[h]
        assert slot.is_forecast
        if activity == Activity.OUTDOOR_PLAY:
            assert slot.play_ok
        elif activity == Activity.COMMUTE:
            assert slot.commute_ok
        else:
            assert slot.vent_ok


@given(
    hourly=_hourly_series(),
    activity=_ACTIVITIES,
    bump_hour=st.integers(min_value=0, max_value=23),
    bump_pm25=st.floats(min_value=0.0, max_value=200.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=250)
def test_raising_pm25_never_creates_new_window(
    hourly: list[HourlyReading],
    activity: Activity,
    bump_hour: int,
    bump_pm25: float,
) -> None:
    """Raising PM2.5 in one hour never makes a window newly appear when none existed."""
    min_len = 1 if activity == Activity.VENTILATION else 2
    base_scores = score_hours(hourly, shift=0, thresholds=_THRESHOLDS)
    if best_window(base_scores, activity, min_len) is not None:
        return

    worse_hourly = [
        HourlyReading(
            time_iso=r.time_iso,
            hour=r.hour,
            pm25_ugm3=r.pm25_ugm3 + bump_pm25 if r.hour == bump_hour else r.pm25_ugm3,
            pm10_ugm3=r.pm10_ugm3,
            is_forecast=r.is_forecast,
        )
        for r in hourly
    ]
    worse_scores = score_hours(worse_hourly, shift=0, thresholds=_THRESHOLDS)
    assert best_window(worse_scores, activity, min_len) is None

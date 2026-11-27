from pathlib import Path

import pytest
import yaml

from app.core.models import Activity, Band, DomainError, HourlyReading, HourScore
from app.core.rules import Thresholds, parse_thresholds
from app.core.windows import (
    COMMUTE_MIN_LEN,
    PLAY_MIN_LEN,
    VENTILATION_MIN_LEN,
    WAKING_END_HOUR,
    WAKING_START_HOUR,
    best_window,
    best_windows,
    rank_hours,
    score_hours,
)


def _thresholds() -> Thresholds:
    raw = yaml.safe_load(Path("config/thresholds.yaml").read_text(encoding="utf-8"))
    return parse_thresholds(raw)


def _reading(
    hour: int,
    pm25: float,
    pm10: float = 40.0,
    *,
    is_forecast: bool = True,
) -> HourlyReading:
    return HourlyReading(
        time_iso=f"2026-11-28T{hour:02d}:00+05:30",
        hour=hour,
        pm25_ugm3=pm25,
        pm10_ugm3=pm10,
        is_forecast=is_forecast,
    )


def _score(
    hour: int,
    pm25: float,
    *,
    is_forecast: bool = True,
    play_ok: bool = True,
    commute_ok: bool = True,
    vent_ok: bool = True,
) -> HourScore:
    return HourScore(
        time_iso=f"2026-11-28T{hour:02d}:00+05:30",
        hour=hour,
        pm25_ugm3=pm25,
        pm10_ugm3=40.0,
        band=Band.GOOD if play_ok else Band.SEVERE,
        is_forecast=is_forecast,
        play_ok=play_ok,
        commute_ok=commute_ok,
        vent_ok=vent_ok,
    )


def test_score_and_rank_hours_handles_unsorted_and_ties() -> None:
    """score_hours sorts by hour; rank_hours sorts by pm25 ascending then hour."""
    th = _thresholds()
    readings = [_reading(10, 20.0), _reading(8, 20.0), _reading(9, 10.0)]
    scored = score_hours(readings, shift=0, thresholds=th)
    assert [s.hour for s in scored] == [8, 9, 10]
    assert scored[0].play_ok is True

    ranked = rank_hours(readings, Activity.OUTDOOR_PLAY, shift=0, thresholds=th)
    assert [(r.hour, r.pm25_ugm3) for r in ranked] == [(9, 10.0), (8, 20.0), (10, 20.0)]


def test_best_window_all_bad_returns_none() -> None:
    """When all waking forecast hours are disallowed, best_window returns None."""
    scores = [_score(h, 300.0, play_ok=False, commute_ok=False, vent_ok=False) for h in range(24)]
    assert best_window(scores, Activity.OUTDOOR_PLAY, PLAY_MIN_LEN) is None
    wins = best_windows(scores)
    assert wins.best_play is None
    assert wins.best_commute is None
    assert wins.best_ventilation is None


def test_best_window_all_good_picks_lowest_mean_pm25_and_earliest_tie() -> None:
    """best_window picks lowest mean pm25_ugm3; ties break to earliest start."""
    scores = [_score(h, 40.0) for h in range(WAKING_START_HOUR, WAKING_END_HOUR + 1)]
    # Two tied windows of 20.0: hours 8..9 and hours 15..16 -> 8..9 wins
    scores[8 - WAKING_START_HOUR] = _score(8, 20.0)
    scores[9 - WAKING_START_HOUR] = _score(9, 20.0)
    scores[15 - WAKING_START_HOUR] = _score(15, 20.0)
    scores[16 - WAKING_START_HOUR] = _score(16, 20.0)

    win = best_window(scores, Activity.OUTDOOR_PLAY, PLAY_MIN_LEN)
    assert win is not None
    assert win.start_hour == 8
    assert win.end_hour == 9
    assert win.mean_pm25_ugm3 == pytest.approx(20.0)


def test_best_window_at_days_end_hour_22() -> None:
    """Window ending at WAKING_END_HOUR (22) is valid and selected when best."""
    scores = [
        _score(h, 50.0, play_ok=(h in (21, 22)))
        for h in range(WAKING_START_HOUR, WAKING_END_HOUR + 1)
    ]
    scores[-2] = _score(21, 15.0, play_ok=True)
    scores[-1] = _score(22, 17.0, play_ok=True)

    win = best_window(scores, Activity.OUTDOOR_PLAY, PLAY_MIN_LEN)
    assert win is not None
    assert (win.start_hour, win.end_hour) == (21, 22)
    assert win.mean_pm25_ugm3 == pytest.approx(16.0)


def test_best_window_ignores_night_and_non_forecast_and_breaks_on_missing_hour() -> None:
    """Night, non-forecast, and non-contiguous hours (missing hour) do not form a window."""
    scores = [
        _score(3, 5.0),  # night
        _score(4, 5.0),  # night
        _score(10, 10.0, is_forecast=False),  # historical
        _score(11, 10.0),
        # hour 12 is missing -> 11 and 13 are not contiguous
        _score(13, 10.0),
    ]
    assert best_window(scores, Activity.OUTDOOR_PLAY, PLAY_MIN_LEN) is None
    # Unsorted valid pair 15, 16 works for min_len=2 (hour 14 still missing)
    scores.extend([_score(16, 18.0), _score(15, 14.0)])
    wins = best_windows(scores)
    assert wins.best_play is not None
    assert (wins.best_play.start_hour, wins.best_play.end_hour) == (15, 16)
    assert wins.best_commute is not None
    assert COMMUTE_MIN_LEN == 2
    assert VENTILATION_MIN_LEN == 1
    assert wins.best_ventilation is not None
    assert (wins.best_ventilation.start_hour, wins.best_ventilation.end_hour) == (11, 11)


def test_duplicate_and_out_of_range_hours_raise_domain_error() -> None:
    """Duplicate hours or hours outside 0..23 raise DomainError across all entry points."""
    th = _thresholds()
    dup_readings = [_reading(10, 20.0), _reading(10, 25.0)]
    with pytest.raises(DomainError, match="10"):
        score_hours(dup_readings, shift=0, thresholds=th)
    with pytest.raises(DomainError, match="10"):
        rank_hours(dup_readings, Activity.OUTDOOR_PLAY, shift=0, thresholds=th)

    dup_scores = [_score(10, 20.0), _score(10, 25.0)]
    with pytest.raises(DomainError, match="10"):
        best_window(dup_scores, Activity.OUTDOOR_PLAY, PLAY_MIN_LEN)

    with pytest.raises(DomainError, match="0..23"):
        score_hours([_reading(24, 20.0)], shift=0, thresholds=th)
    with pytest.raises(DomainError, match="0..23"):
        best_window([_score(-1, 20.0)], Activity.VENTILATION, VENTILATION_MIN_LEN)
    with pytest.raises(DomainError):
        best_window([_score(10, 20.0)], Activity.OUTDOOR_PLAY, 0)

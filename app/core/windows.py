"""Pure hourly scoring, ranking, and best waking-hour window selection.

No I/O, no clock, no YAML, and no datetime.
"""

from __future__ import annotations

from collections.abc import Sequence
from typing import Protocol

from app.core.aqi import aqi
from app.core.models import Activity, DomainError, HourlyReading, HourScore, Window, Windows
from app.core.rules import Thresholds, advice, effective_band

WAKING_START_HOUR = 6  # project assumption, unverified
WAKING_END_HOUR = 22  # project assumption, unverified
PLAY_MIN_LEN = 2  # project assumption, unverified
COMMUTE_MIN_LEN = 2  # project assumption, unverified
VENTILATION_MIN_LEN = 1  # project assumption, unverified


class _HasHour(Protocol):
    @property
    def hour(self) -> int: ...


def _validate_and_sort_hours[T: _HasHour](items: Sequence[T]) -> list[T]:
    """Validate hours are unique within 0..23 and return items sorted by hour."""
    seen: set[int] = set()
    for item in items:
        if not 0 <= item.hour <= 23:
            raise DomainError(f"hour must be within 0..23, got {item.hour}")
        if item.hour in seen:
            raise DomainError(f"Duplicate hour {item.hour} in hourly readings")
        seen.add(item.hour)
    return sorted(items, key=lambda x: x.hour)


def _is_allowed(score: HourScore, activity: Activity) -> bool:
    """Return True if the scored hour allows the given activity."""
    if activity == Activity.COMMUTE:
        return score.commute_ok
    if activity == Activity.VENTILATION:
        return score.vent_ok
    return score.play_ok


def score_hours(
    hourly: Sequence[HourlyReading],
    shift: int,
    thresholds: Thresholds,
) -> list[HourScore]:
    """Score hourly readings using estimated AQI breakpoints and sensitivity shift.

    Units: pm25_ugm3 and pm10_ugm3 in ug/m^3; hour in 0..23 local.
    """
    ordered = _validate_and_sort_hours(hourly)
    scores: list[HourScore] = []
    for reading in ordered:
        hourly_band = aqi(reading.pm25_ugm3, reading.pm10_ugm3).band
        eff = effective_band(hourly_band, shift)
        scores.append(
            HourScore(
                time_iso=reading.time_iso,
                hour=reading.hour,
                pm25_ugm3=reading.pm25_ugm3,
                pm10_ugm3=reading.pm10_ugm3,
                band=hourly_band,
                is_forecast=reading.is_forecast,
                play_ok=advice(eff, Activity.OUTDOOR_PLAY, thresholds).allowed,
                commute_ok=advice(eff, Activity.COMMUTE, thresholds).allowed,
                vent_ok=advice(eff, Activity.VENTILATION, thresholds).allowed,
            )
        )
    return scores


def rank_hours(
    hourly: Sequence[HourlyReading],
    activity: Activity,
    shift: int,
    thresholds: Thresholds,
) -> list[HourScore]:
    """Return scored hours sorted by pm25_ugm3 ascending, ties broken by hour."""
    del activity
    scored = score_hours(hourly, shift=shift, thresholds=thresholds)
    return sorted(scored, key=lambda s: (s.pm25_ugm3, s.hour))


def best_window(
    scores: Sequence[HourScore],
    activity: Activity,
    min_len: int,
) -> Window | None:
    """Pick the contiguous waking-hour forecast window with the lowest mean pm25_ugm3.

    Contiguity is checked by hour value (missing hours break a window). Ties break to
    the earliest start_hour. Returns None if no eligible contiguous run exists.
    """
    if min_len < 1:
        raise DomainError(f"min_len must be >= 1, got {min_len}")
    ordered = _validate_and_sort_hours(scores)
    eligible = [
        s
        for s in ordered
        if s.is_forecast
        and WAKING_START_HOUR <= s.hour <= WAKING_END_HOUR
        and _is_allowed(s, activity)
    ]

    best: Window | None = None
    for idx in range(len(eligible) - min_len + 1):
        run = eligible[idx : idx + min_len]
        if run[-1].hour - run[0].hour != min_len - 1:
            continue
        mean_pm25 = sum(s.pm25_ugm3 for s in run) / min_len
        if best is None or mean_pm25 < best.mean_pm25_ugm3:
            best = Window(
                start_hour=run[0].hour,
                end_hour=run[-1].hour,
                mean_pm25_ugm3=mean_pm25,
            )
    return best


def best_windows(scores: Sequence[HourScore]) -> Windows:
    """Compute best waking-hour forecast windows for play, commute, and ventilation."""
    return Windows(
        best_play=best_window(scores, Activity.OUTDOOR_PLAY, PLAY_MIN_LEN),
        best_commute=best_window(scores, Activity.COMMUTE, COMMUTE_MIN_LEN),
        best_ventilation=best_window(scores, Activity.VENTILATION, VENTILATION_MIN_LEN),
    )

"""CPCB sub-index, overall AQI, and band calculations.

Assumptions documented for /method:
- Uses estimated CPCB breakpoints, pending verification (see tracker.md).
- Partial AQI: evaluates only PM2.5 and PM10 (ug/m^3); full CPCB AQI uses >= 3 pollutants.
- Gap rule: each concentration (ug/m^3) is rounded half-up via ``floor(x + 0.5)``
  to the nearest integer before bracket lookup; overall AQI is rounded half-up and
  capped at 500; ties set ``dominant = "pm25"``.
"""

from __future__ import annotations

import math
from collections.abc import Sequence
from typing import Literal

from app.core.models import AqiResult, Band, DomainError

Pollutant = Literal["pm25", "pm10"]
# Tuple: (bp_lo_ugm3, bp_hi_ugm3, i_lo, i_hi, band)
Breakpoint = tuple[int, int, int, int, Band]

MAX_AQI = 500
TRAILING_HOURS = 24
MIN_VALID_TRAILING_HOURS = 18  # project assumption, unverified

# UNVERIFIED (verified: false): estimated CPCB breakpoints, pending verification
# against the official CPCB technical document (including Severe upper bounds 380 and 510).
ESTIMATED_CPCB_BREAKPOINTS: dict[Pollutant, tuple[Breakpoint, ...]] = {
    "pm25": (
        (0, 30, 0, 50, Band.GOOD),
        (31, 60, 51, 100, Band.SATISFACTORY),
        (61, 90, 101, 200, Band.MODERATE),
        (91, 120, 201, 300, Band.POOR),
        (121, 250, 301, 400, Band.VERY_POOR),
        (251, 380, 401, 500, Band.SEVERE),
    ),
    "pm10": (
        (0, 50, 0, 50, Band.GOOD),
        (51, 100, 51, 100, Band.SATISFACTORY),
        (101, 250, 101, 200, Band.MODERATE),
        (251, 350, 201, 300, Band.POOR),
        (351, 430, 301, 400, Band.VERY_POOR),
        (431, 510, 401, 500, Band.SEVERE),
    ),
}

_BAND_THRESHOLDS: tuple[tuple[int, Band], ...] = (
    (50, Band.GOOD),
    (100, Band.SATISFACTORY),
    (200, Band.MODERATE),
    (300, Band.POOR),
    (400, Band.VERY_POOR),
)


def _round_half_up(value: float) -> int:
    """Round a non-negative finite float half-up (floor(x + 0.5)) to int."""
    return math.floor(value + 0.5)


def _validate_concentration(conc_ugm3: float) -> None:
    """Reject negative, NaN, or infinite concentrations (ug/m^3)."""
    if not math.isfinite(conc_ugm3) or conc_ugm3 < 0.0:
        raise DomainError(f"Concentration must be finite and >= 0 ug/m^3, got {conc_ugm3!r}")


def sub_index(pollutant: Pollutant, conc_ugm3: float) -> float:
    """Compute the CPCB sub-index (0..500) for PM2.5 or PM10 in ug/m^3."""
    _validate_concentration(conc_ugm3)
    rounded = _round_half_up(conc_ugm3)
    brackets = ESTIMATED_CPCB_BREAKPOINTS[pollutant]
    for bp_lo, bp_hi, i_lo, i_hi, _band in brackets:
        if rounded <= bp_hi:
            raw = ((i_hi - i_lo) / (bp_hi - bp_lo)) * (rounded - bp_lo) + i_lo
            return float(min(MAX_AQI, raw))
    return float(MAX_AQI)


def band_for(aqi_value: int) -> Band:
    """Map an integer AQI value (0..500) to its Band."""
    if aqi_value < 0 or aqi_value > MAX_AQI:
        raise DomainError(f"AQI value must be within 0..{MAX_AQI}, got {aqi_value}")
    for upper, band in _BAND_THRESHOLDS:
        if aqi_value <= upper:
            return band
    return Band.SEVERE


def aqi(pm25_ugm3: float, pm10_ugm3: float) -> AqiResult:
    """Compute overall AQI (0..500) from 24-hour mean PM2.5 and PM10 in ug/m^3.

    Assumptions: partial AQI (PM2.5 and PM10 only); half-up rounding; ties go to ``pm25``.
    """
    sub_pm25 = sub_index("pm25", pm25_ugm3)
    sub_pm10 = sub_index("pm10", pm10_ugm3)
    dominant: Pollutant = "pm25" if sub_pm25 >= sub_pm10 else "pm10"
    value = min(MAX_AQI, _round_half_up(max(sub_pm25, sub_pm10)))
    return AqiResult(
        value=value,
        band=band_for(value),
        dominant=dominant,
        pm25_24h_ugm3=pm25_ugm3,
        pm10_24h_ugm3=pm10_ugm3,
    )


def trailing_24h_mean(values_ugm3: Sequence[float | None]) -> float:
    """Return the mean of valid concentrations (ug/m^3) over the last 24 list positions.

    The caller must pass readings ordered oldest to newest. ``None`` gaps are skipped;
    every non-``None`` entry in the trailing window is validated with
    ``_validate_concentration``. Raises ``DomainError`` if fewer than
    ``MIN_VALID_TRAILING_HOURS`` (18) valid readings are present.
    """
    trailing = values_ugm3[-TRAILING_HOURS:]
    valid: list[float] = []
    for val in trailing:
        if val is None:
            continue
        _validate_concentration(val)
        valid.append(val)
    if len(valid) < MIN_VALID_TRAILING_HOURS:
        raise DomainError(
            f"Need at least {MIN_VALID_TRAILING_HOURS} valid readings in trailing "
            f"{TRAILING_HOURS}h window, got {len(valid)}"
        )
    return sum(valid) / len(valid)

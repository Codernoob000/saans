import math
from typing import Literal

import pytest

from app.core.aqi import MIN_VALID_TRAILING_HOURS, aqi, band_for, sub_index, trailing_24h_mean
from app.core.models import Band, DomainError


@pytest.mark.parametrize(
    ("pollutant", "conc_ugm3", "expected_sub", "expected_band"),
    [
        # PM2.5 boundaries
        ("pm25", 0.0, 0.0, Band.GOOD),
        ("pm25", 30.0, 50.0, Band.GOOD),
        ("pm25", 31.0, 51.0, Band.SATISFACTORY),
        ("pm25", 60.0, 100.0, Band.SATISFACTORY),
        ("pm25", 61.0, 101.0, Band.MODERATE),
        ("pm25", 90.0, 200.0, Band.MODERATE),
        ("pm25", 91.0, 201.0, Band.POOR),
        ("pm25", 120.0, 300.0, Band.POOR),
        ("pm25", 121.0, 301.0, Band.VERY_POOR),
        ("pm25", 250.0, 400.0, Band.VERY_POOR),
        ("pm25", 251.0, 401.0, Band.SEVERE),
        ("pm25", 380.0, 500.0, Band.SEVERE),
        ("pm25", 600.0, 500.0, Band.SEVERE),
        # PM10 boundaries
        ("pm10", 0.0, 0.0, Band.GOOD),
        ("pm10", 50.0, 50.0, Band.GOOD),
        ("pm10", 51.0, 51.0, Band.SATISFACTORY),
        ("pm10", 100.0, 100.0, Band.SATISFACTORY),
        ("pm10", 101.0, 101.0, Band.MODERATE),
        ("pm10", 250.0, 200.0, Band.MODERATE),
        ("pm10", 251.0, 201.0, Band.POOR),
        ("pm10", 350.0, 300.0, Band.POOR),
        ("pm10", 351.0, 301.0, Band.VERY_POOR),
        ("pm10", 430.0, 400.0, Band.VERY_POOR),
        ("pm10", 431.0, 401.0, Band.SEVERE),
        ("pm10", 510.0, 500.0, Band.SEVERE),
        ("pm10", 900.0, 500.0, Band.SEVERE),
    ],
)
def test_sub_index_and_band_at_boundaries(
    pollutant: Literal["pm25", "pm10"],
    conc_ugm3: float,
    expected_sub: float,
    expected_band: Band,
) -> None:
    """Sub-index and band match estimated breakpoints at every boundary."""
    sub = sub_index(pollutant, conc_ugm3)
    assert sub == pytest.approx(expected_sub, abs=1e-6)
    assert band_for(round(sub)) == expected_band


@pytest.mark.parametrize(
    ("pm25", "pm10", "expected_val", "expected_band"),
    [
        (30.4, 0.0, 50, Band.GOOD),
        (30.5, 0.0, 51, Band.SATISFACTORY),
        (0.0, 50.4, 50, Band.GOOD),
        (0.0, 50.5, 51, Band.SATISFACTORY),
    ],
)
def test_half_up_rounding_edges(
    pm25: float,
    pm10: float,
    expected_val: int,
    expected_band: Band,
) -> None:
    """Concentrations round half-up (floor(x + 0.5)) before bracket lookup."""
    res = aqi(pm25, pm10)
    assert res.value == expected_val
    assert res.band == expected_band


@pytest.mark.parametrize("bad_val", [-0.1, -100.0, math.nan, math.inf, -math.inf])
def test_invalid_concentrations_raise_domain_error(bad_val: float) -> None:
    """Negative, NaN, and infinite concentrations raise DomainError."""
    with pytest.raises(DomainError):
        sub_index("pm25", bad_val)
    with pytest.raises(DomainError):
        sub_index("pm10", bad_val)


def test_aqi_tie_goes_to_pm25_and_caps_at_500() -> None:
    """Equal sub-indices select pm25 as dominant; values above top bound cap at 500."""
    tied = aqi(30.0, 50.0)
    assert tied.value == 50
    assert tied.dominant == "pm25"

    capped = aqi(500.0, 700.0)
    assert capped.value == 500
    assert capped.band == Band.SEVERE


@pytest.mark.parametrize("bad_aqi", [-1, 501])
def test_band_for_out_of_range_raises_domain_error(bad_aqi: int) -> None:
    """band_for rejects AQI values outside 0..500."""
    with pytest.raises(DomainError):
        band_for(bad_aqi)


def test_trailing_24h_mean_uses_last_24_oldest_to_newest() -> None:
    """Ascending 36-hour series uses only the trailing 24 positions (13..36)."""
    series: list[float | None] = [float(i) for i in range(1, 37)]
    assert trailing_24h_mean(series) == pytest.approx(24.5)


def test_trailing_24h_mean_strict_min_valid_boundaries() -> None:
    """Fewer than 18 valid readings raise DomainError; 18 or more succeed."""
    assert MIN_VALID_TRAILING_HOURS == 18
    with pytest.raises(DomainError):
        trailing_24h_mean([])
    with pytest.raises(DomainError):
        trailing_24h_mean([None] * 24)
    with pytest.raises(DomainError):
        trailing_24h_mean([10.0] * 17)
    with pytest.raises(DomainError):
        trailing_24h_mean([10.0] * 17 + [None] * 7)

    assert trailing_24h_mean([20.0] * 18) == pytest.approx(20.0)
    mixed: list[float | None] = [None] * 6 + [float(i) for i in range(1, 19)]
    assert trailing_24h_mean(mixed) == pytest.approx(9.5)


@pytest.mark.parametrize("bad_val", [-0.1, math.nan, math.inf])
def test_trailing_24h_mean_rejects_invalid_values_in_trailing_window(bad_val: float) -> None:
    """Negative, NaN, or inf values inside the trailing 24 positions raise DomainError."""
    series: list[float | None] = [10.0] * 23 + [bad_val]
    with pytest.raises(DomainError):
        trailing_24h_mean(series)

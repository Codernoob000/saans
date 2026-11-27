from hypothesis import given, settings
from hypothesis import strategies as st

from app.core.aqi import aqi


@given(
    pm25_lo=st.floats(min_value=0.0, max_value=600.0, allow_nan=False, allow_infinity=False),
    pm25_delta=st.floats(min_value=0.0, max_value=200.0, allow_nan=False, allow_infinity=False),
    pm10_lo=st.floats(min_value=0.0, max_value=800.0, allow_nan=False, allow_infinity=False),
    pm10_delta=st.floats(min_value=0.0, max_value=200.0, allow_nan=False, allow_infinity=False),
)
@settings(max_examples=250)
def test_aqi_monotonic_and_bounded(
    pm25_lo: float,
    pm25_delta: float,
    pm10_lo: float,
    pm10_delta: float,
) -> None:
    """AQI never decreases when concentrations increase and stays within 0..500."""
    res_lo = aqi(pm25_lo, pm10_lo)
    res_hi = aqi(pm25_lo + pm25_delta, pm10_lo + pm10_delta)

    assert 0 <= res_lo.value <= 500
    assert 0 <= res_hi.value <= 500
    assert res_hi.value >= res_lo.value

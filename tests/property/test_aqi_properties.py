from hypothesis import given, settings
from hypothesis import strategies as st

from app.core.aqi import MIN_VALID_TRAILING_HOURS, aqi, trailing_24h_mean

_CONC = st.floats(min_value=0.0, max_value=1000.0, allow_nan=False, allow_infinity=False)


@st.composite
def _trailing_series(draw: st.DrawFn) -> list[float | None]:
    prefix: list[float | None] = draw(
        st.lists(st.one_of(st.none(), _CONC), min_size=0, max_size=24)
    )
    n_valid = draw(st.integers(min_value=MIN_VALID_TRAILING_HOURS, max_value=24))
    n_none = draw(st.integers(min_value=0, max_value=24 - n_valid))
    valid_vals: list[float | None] = list(draw(st.lists(_CONC, min_size=n_valid, max_size=n_valid)))
    tail = draw(st.permutations(valid_vals + [None] * n_none))
    return prefix + list(tail)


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


@given(values=_trailing_series())
@settings(max_examples=250)
def test_trailing_24h_mean_bounded_by_valid_min_and_max(values: list[float | None]) -> None:
    """Mean of trailing 24 positions lies between min and max of valid trailing entries."""
    valid = [v for v in values[-24:] if v is not None]
    mean = trailing_24h_mean(values)
    assert min(valid) - 1e-9 <= mean <= max(valid) + 1e-9

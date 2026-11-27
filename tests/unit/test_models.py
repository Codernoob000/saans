from dataclasses import FrozenInstanceError

import pytest

from app.core.models import (
    ActionCategory,
    Activity,
    Advice,
    AqiResult,
    Band,
    Budget,
    Commute,
    CommuteMode,
    CookingFuel,
    DataSource,
    DomainError,
    Home,
    HomeSize,
    HourlyReading,
    HourScore,
    Household,
    Lang,
    Location,
    NarrationMode,
    Profile,
    PurifierLevel,
    Window,
    WindowRoutine,
    Windows,
)


def test_enum_wire_values_match_schema() -> None:
    """Every enum member value matches schema.md section 1."""
    assert [e.value for e in Lang] == ["en", "hi"]
    assert [(e.name, int(e)) for e in Band] == [
        ("GOOD", 0),
        ("SATISFACTORY", 1),
        ("MODERATE", 2),
        ("POOR", 3),
        ("VERY_POOR", 4),
        ("SEVERE", 5),
    ]
    assert [e.value for e in CommuteMode] == [
        "walk",
        "two_wheeler",
        "auto",
        "bus",
        "car",
        "metro",
        "wfh",
    ]
    assert [e.value for e in PurifierLevel] == [
        "none",
        "diy_box",
        "one_room",
        "several_rooms",
    ]
    assert [e.value for e in CookingFuel] == ["lpg", "png", "induction", "biomass"]
    assert [e.value for e in HomeSize] == ["lt_400", "400_800", "800_1200", "gt_1200"]
    assert [e.value for e in Budget] == ["zero", "up_to_500", "up_to_2000", "over_2000"]
    assert [e.value for e in WindowRoutine] == ["closed", "vent_best_hour", "open_all_day"]
    assert [e.value for e in Activity] == ["outdoor_play", "commute", "ventilation", "exercise"]
    assert [e.value for e in ActionCategory] == ["indoor", "commute", "cooking", "community"]
    assert [e.value for e in DataSource] == ["live", "snapshot"]
    assert [e.value for e in NarrationMode] == ["llm", "template"]


def test_band_ordering() -> None:
    """Band is ordered from GOOD (0) to SEVERE (5)."""
    assert Band.GOOD < Band.SATISFACTORY < Band.MODERATE < Band.POOR < Band.VERY_POOR < Band.SEVERE


def test_domain_error_is_exception() -> None:
    """DomainError is a bare Exception subclass."""
    err = DomainError("invalid invariant")
    assert isinstance(err, Exception)


def test_dataclasses_are_frozen_and_constructible() -> None:
    """All Phase 1 domain dataclasses are frozen and hold typed fields."""
    loc = Location(name="Noida", lat_deg=28.54, lon_deg=77.39)
    hh = Household(adults=2, children_under_12=1, seniors_65_plus=1, respiratory_condition=False)
    home = Home(
        size=HomeSize.FROM_400_800,
        purifier=PurifierLevel.NONE,
        cooking_fuel=CookingFuel.LPG,
        window_routine=WindowRoutine.CLOSED,
    )
    commute = Commute(mode=CommuteMode.METRO, distance_km=12.5)
    profile = Profile(
        schema_version=1,
        location=loc,
        household=hh,
        home=home,
        commute=commute,
        budget=Budget.UP_TO_500,
    )
    reading = HourlyReading(
        time_iso="2026-11-27T08:00+05:30",
        hour=8,
        pm25_ugm3=142.0,
        pm10_ugm3=210.0,
        wind_speed_kmh=4.5,
        is_forecast=True,
    )
    aqi = AqiResult(
        value=317,
        band=Band.VERY_POOR,
        dominant="pm25",
        pm25_24h_ugm3=142.0,
        pm10_24h_ugm3=210.0,
    )
    advice = Advice(level="avoid", allowed=False, note_key="advice.avoid")
    score = HourScore(
        time_iso=reading.time_iso,
        hour=8,
        pm25_ugm3=142.0,
        pm10_ugm3=210.0,
        band=Band.VERY_POOR,
        is_forecast=True,
        play_ok=False,
        commute_ok=False,
        vent_ok=False,
    )
    win = Window(start_hour=13, end_hour=15, mean_pm25_ugm3=88.5)
    windows = Windows(best_play=None, best_commute=win, best_ventilation=win)

    assert profile.location.name == "Noida"
    assert aqi.band == Band.VERY_POOR
    assert advice.allowed is False
    assert score.hour == 8
    assert windows.best_commute == win

    with pytest.raises(FrozenInstanceError):
        loc.name = "Delhi"  # type: ignore[misc]

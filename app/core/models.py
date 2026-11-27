"""Pure domain enums, exceptions, and dataclasses for the Saans core engine.

This module is the single source of truth for domain enumerations; ``app/api/schemas.py``
imports these enums so dependencies point inward (``api -> services -> core``).
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum, StrEnum
from typing import Literal


class DomainError(Exception):
    """Base exception for domain invariant violations inside app.core."""


class Lang(StrEnum):
    """Supported UI and narration languages."""

    EN = "en"
    HI = "hi"


class Band(IntEnum):
    """CPCB Air Quality Index bands ordered from Good (0) to Severe (5)."""

    GOOD = 0
    SATISFACTORY = 1
    MODERATE = 2
    POOR = 3
    VERY_POOR = 4
    SEVERE = 5


class CommuteMode(StrEnum):
    """Primary daily commute mode."""

    WALK = "walk"
    TWO_WHEELER = "two_wheeler"
    AUTO = "auto"
    BUS = "bus"
    CAR = "car"
    METRO = "metro"
    WFH = "wfh"


class PurifierLevel(StrEnum):
    """Indoor air filtration setup."""

    NONE = "none"
    DIY_BOX = "diy_box"
    ONE_ROOM = "one_room"
    SEVERAL_ROOMS = "several_rooms"


class CookingFuel(StrEnum):
    """Primary household cooking fuel."""

    LPG = "lpg"
    PNG = "png"
    INDUCTION = "induction"
    BIOMASS = "biomass"


class HomeSize(StrEnum):
    """Floor-area band in square feet."""

    LT_400 = "lt_400"
    FROM_400_800 = "400_800"
    FROM_800_1200 = "800_1200"
    GT_1200 = "gt_1200"


class Budget(StrEnum):
    """Monthly air-quality budget band in INR."""

    ZERO = "zero"
    UP_TO_500 = "up_to_500"
    UP_TO_2000 = "up_to_2000"
    OVER_2000 = "over_2000"


class WindowRoutine(StrEnum):
    """Household window-opening routine."""

    CLOSED = "closed"
    VENT_BEST_HOUR = "vent_best_hour"
    OPEN_ALL_DAY = "open_all_day"


class Activity(StrEnum):
    """Activities evaluated by the advice matrix and hourly window ranker."""

    OUTDOOR_PLAY = "outdoor_play"
    COMMUTE = "commute"
    VENTILATION = "ventilation"
    EXERCISE = "exercise"


class ActionCategory(StrEnum):
    """Action recommendation categories."""

    INDOOR = "indoor"
    COMMUTE = "commute"
    COOKING = "cooking"
    COMMUNITY = "community"


class DataSource(StrEnum):
    """Origin of the air-quality series used to build a plan."""

    LIVE = "live"
    SNAPSHOT = "snapshot"


class NarrationMode(StrEnum):
    """Origin of natural-language text returned to the user."""

    LLM = "llm"
    TEMPLATE = "template"


@dataclass(frozen=True, slots=True)
class Location:
    """Geographic location in decimal degrees (WGS84), restricted to India in v1."""

    name: str
    lat_deg: float
    lon_deg: float


@dataclass(frozen=True, slots=True)
class Household:
    """Household composition (member counts and respiratory sensitivity flag)."""

    adults: int
    children_under_12: int
    seniors_65_plus: int
    respiratory_condition: bool = False


@dataclass(frozen=True, slots=True)
class Home:
    """Dwelling characteristics: floor-area band, purifier, cooking fuel, window routine."""

    size: HomeSize
    purifier: PurifierLevel
    cooking_fuel: CookingFuel
    window_routine: WindowRoutine = WindowRoutine.CLOSED


@dataclass(frozen=True, slots=True)
class Commute:
    """One-way daily commute mode and distance in km (0 when mode is WFH)."""

    mode: CommuteMode
    distance_km: float


@dataclass(frozen=True, slots=True)
class Profile:
    """Versioned household profile (schema_version=1, budget in INR/month)."""

    schema_version: int
    location: Location
    household: Household
    home: Home
    commute: Commute
    budget: Budget = Budget.ZERO


@dataclass(frozen=True, slots=True)
class HourlyReading:
    """Single hourly air and wind observation or forecast.

    Units: pm25_ugm3 and pm10_ugm3 in ug/m^3; wind_speed_kmh in km/h; hour in 0..23 local.
    """

    time_iso: str
    hour: int
    pm25_ugm3: float
    pm10_ugm3: float
    wind_speed_kmh: float = 0.0
    is_forecast: bool = True


@dataclass(frozen=True, slots=True)
class AqiResult:
    """Computed CPCB AQI result from trailing 24-hour mean PM2.5 and PM10 (ug/m^3).

    Assumes only PM2.5 and PM10 sub-indices are evaluated; value is 0..500.
    """

    value: int
    band: Band
    dominant: Literal["pm25", "pm10"]
    pm25_24h_ugm3: float
    pm10_24h_ugm3: float


@dataclass(frozen=True, slots=True)
class Advice:
    """Engine advice decision for a given effective band and activity."""

    level: str
    allowed: bool
    note_key: str


@dataclass(frozen=True, slots=True)
class HourScore:
    """Evaluated hourly slot (pm25_ugm3, pm10_ugm3 in ug/m^3; hour in 0..23 local)."""

    time_iso: str
    hour: int
    pm25_ugm3: float
    pm10_ugm3: float
    band: Band
    is_forecast: bool
    play_ok: bool
    commute_ok: bool
    vent_ok: bool


@dataclass(frozen=True, slots=True)
class Window:
    """Contiguous best-hour window in local hours (start_hour..end_hour) and mean PM2.5 (ug/m^3)."""

    start_hour: int
    end_hour: int
    mean_pm25_ugm3: float


@dataclass(frozen=True, slots=True)
class Windows:
    """Best waking-hour windows for outdoor play, commute, and ventilation (None if none safe)."""

    best_play: Window | None
    best_commute: Window | None
    best_ventilation: Window | None

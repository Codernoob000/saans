# Data Schema: Saans

## 0. Decision: no server database in v1

Saans stores **no user data on the server**: no accounts, no profiles, no history. The product handles health-adjacent inputs (children, seniors, respiratory flag), so the safest model is to never hold them. Consequently:

- There are **no SQL tables, migrations, or row-level security (RLS) policies in v1.**
- The "schema" is the set of **validated data models** (Pydantic) exchanged between browser, API, engine, and LLM; the **browser storage** layout; the **in-memory cache keys**; and the **static config** files.
- Section 7 documents a **reserved Postgres schema with RLS**, clearly marked *not built*, so that a v2 with accounts has a locked data model and no migration pain. **Do not implement it in v1** (see `prd.md` non-goals).

Models live in `app/api/schemas.py` (wire models) and `app/core/models.py` (domain models). All wire models use `model_config = ConfigDict(extra="forbid", frozen=True)`.

---

## 1. Enumerations

| Enum | Values |
|---|---|
| `Lang` | `en`, `hi` |
| `Band` | `good`=0, `satisfactory`=1, `moderate`=2, `poor`=3, `very_poor`=4, `severe`=5 (ordered; `IntEnum`) |
| `CommuteMode` | `walk`, `two_wheeler`, `auto`, `bus`, `car`, `metro`, `wfh` |
| `PurifierLevel` | `none`, `diy_box`, `one_room`, `several_rooms` |
| `CookingFuel` | `lpg`, `png`, `induction`, `biomass` |
| `HomeSize` | `lt_400`, `400_800`, `800_1200`, `gt_1200` (sq ft) |
| `Budget` | `zero`, `up_to_500`, `up_to_2000`, `over_2000` (₹ per month) |
| `WindowRoutine` | `closed`, `vent_best_hour`, `open_all_day` |
| `Activity` | `outdoor_play`, `commute`, `ventilation`, `exercise` |
| `ActionCategory` | `indoor`, `commute`, `cooking`, `community` |
| `DataSource` | `live`, `snapshot` |
| `NarrationMode` | `llm`, `template` |

## 2. Request models

### `LocationIn`

| Field | Type | Constraints |
|---|---|---|
| `name` | str | 1–80 chars, stripped, no control characters |
| `lat` | float | −90 ≤ lat ≤ 90 |
| `lon` | float | −180 ≤ lon ≤ 180 |

Additional rule: the location must fall within India's bounding box (lat 6–38, lon 68–98) in v1; otherwise 422 with a message that the app currently covers India only.

### `HouseholdIn`

| Field | Type | Constraints |
|---|---|---|
| `adults` | int | 1–10 |
| `children_under_12` | int | 0–10 |
| `seniors_65_plus` | int | 0–10 |
| `respiratory_condition` | bool | default false |

Rule: total members ≤ 20.

### `HomeIn`

| Field | Type | Constraints |
|---|---|---|
| `size` | `HomeSize` | required |
| `purifier` | `PurifierLevel` | default `none` |
| `cooking_fuel` | `CookingFuel` | required |
| `window_routine` | `WindowRoutine` | default `closed` |

### `CommuteIn`

| Field | Type | Constraints |
|---|---|---|
| `mode` | `CommuteMode` | required |
| `distance_km` | float | 0–60; must be 0 when mode is `wfh` |

### `ProfileIn` (the profile the browser stores and sends)

| Field | Type | Constraints |
|---|---|---|
| `schema_version` | int | must equal 1 |
| `location` | `LocationIn` | required |
| `household` | `HouseholdIn` | required |
| `home` | `HomeIn` | required |
| `commute` | `CommuteIn` | required |
| `budget` | `Budget` | default `zero` |

### `PlanRequest`

| Field | Type | Constraints |
|---|---|---|
| `profile` | `ProfileIn` | required |
| `lang` | `Lang` | default `en` |
| `force_snapshot` | bool | default false (the "use sample data" button) |

### `WhatIfRequest`

| Field | Type | Constraints |
|---|---|---|
| `profile` | `ProfileIn` | required |
| `overrides` | `WhatIfOverrides` | at least one field set |
| `plan_fingerprint` | str | 64 hex chars, from the last `PlanOut` |

`WhatIfOverrides`: optional `commute_mode: CommuteMode`, `purifier: PurifierLevel`, `window_routine: WindowRoutine`.

### `AskRequest`

| Field | Type | Constraints |
|---|---|---|
| `question` | str | 3–300 chars, stripped |
| `history` | list[`Turn`] | max 2 items; each `Turn` is `{q: str ≤ 300, a: str ≤ 1200}` |
| `profile` | `ProfileIn` | required |
| `plan_fingerprint` | str | 64 hex chars |
| `lang` | `Lang` | default `en` |

## 3. Response models

### `HourPoint`

| Field | Type | Notes |
|---|---|---|
| `time_iso` | str | Local ISO 8601 |
| `hour` | int | 0–23 |
| `pm25` | float | µg/m³ |
| `pm10` | float | µg/m³ |
| `band` | `Band` | Hourly band |
| `is_now` | bool | |
| `is_forecast` | bool | |
| `play_ok` / `commute_ok` / `vent_ok` | bool | Engine advice flags per hour |

### `AqiOut`

| Field | Type | Notes |
|---|---|---|
| `value` | int | 0–500 |
| `band` | `Band` | |
| `dominant` | `"pm25"` or `"pm10"` | |
| `pm25_24h` / `pm10_24h` | float | Trailing 24 h means |
| `basis` | str | `"trailing_24h_mean"`, shown on `/method` |

### `VerdictOut`

| Field | Type | Notes |
|---|---|---|
| `effective_band` | `Band` | After the sensitivity shift |
| `shift_applied` | int | 0 or 1 |
| `shift_reasons` | list[str] | Ids: `child`, `senior`, `respiratory` |
| `headline_key` | str | i18n key for the template headline |
| `headline_params` | dict[str, str or number] | For example `{"until_hour": 13, "minutes": 20}` |
| `windows` | `WindowsOut` | `best_play`, `best_commute`, `best_ventilation` (each: `start`, `end`, or null) |

### `ActionOut`

| Field | Type | Notes |
|---|---|---|
| `id` | str | Matches `config/actions.yaml` |
| `rank` | int | 1-based |
| `category` | `ActionCategory` | |
| `title_key` | str | i18n key |
| `cost_inr` | int | ≥ 0 |
| `within_budget` | bool | |
| `impact_value` | float | Signed |
| `impact_unit` | str | `ugm3_indoor`, `pct_commute_dose`, `kg_co2e_per_day`, `none` |
| `impact_per_inr` | float or null | null when cost is 0 |
| `formula_id` | str | Anchor on `/method` |
| `rationale_key` | str | i18n key |
| `rationale_params` | dict | Engine numbers used in the sentence |

### `ImpactOut`

| Field | Type | Notes |
|---|---|---|
| `indoor_before` / `indoor_after` | float | µg/m³ |
| `commute_dose_before` / `commute_dose_after` | float | µg inhaled per trip, relative |
| `commute_change_pct` | float | Signed |
| `co2e_before_kg_day` / `co2e_after_kg_day` | float | |
| `assumption_ids` | list[str] | Keys from `assumptions.yaml` used |
| `unverified_assumptions` | list[str] | Subset flagged `verified: false` |

### `NarrationOut` (LLM output contract and template output; identical shape)

| Field | Type | Constraints |
|---|---|---|
| `verdict_text` | str | 1–240 chars |
| `why_text` | str | 1–240 chars |
| `action_notes` | list[`{action_id: str, note: str ≤ 200}`] | ≤ 8; every `action_id` must exist in the plan |
| `lang` | `Lang` | |

The number guard runs over every string in this model.

### `PlanOut`

| Field | Type | Notes |
|---|---|---|
| `plan_fingerprint` | str | `sha256` of the canonical engine JSON (used as a cache key and by what-if/ask) |
| `generated_at` | str | UTC ISO 8601 |
| `location_name` | str | Echo |
| `data_source` | `DataSource` | |
| `data_as_of` | str | Timestamp of the latest air reading |
| `snapshot_date` | str or null | Set when `data_source == snapshot` |
| `aqi` | `AqiOut` | |
| `verdict` | `VerdictOut` | |
| `hours` | list[`HourPoint`] | exactly 24 |
| `actions` | list[`ActionOut`] | ≥ 3, ≤ 12 |
| `impact` | `ImpactOut` | |
| `narration` | `NarrationOut` | |
| `narration_mode` | `NarrationMode` | |
| `disclaimer_key` | str | Always present |

### `AnswerOut`

| Field | Type | Notes |
|---|---|---|
| `answer` | str | 1–600 chars |
| `refused` | bool | true yields the fixed safe reply |
| `used_fields` | list[str] | Engine fields referenced (for "Based on today's plan") |
| `mode` | `NarrationMode` | |

### `ErrorOut`

`{"error": {"code": str, "message": str, "request_id": str, "retry_after_s": int | None}}` (`retry_after_s` is optional, set on `429`). Codes: `validation_error`, `payload_too_large`, `rate_limited`, `upstream_unavailable`, `internal_error`.

## 4. Browser storage schema

| Store | Key | Value |
|---|---|---|
| `localStorage` | `saans.profile` | `ProfileIn` JSON (`schema_version: 1`). If the version differs or validation fails, discard it and go to `/start` |
| `localStorage` | `saans.lang` | `"en"` or `"hi"` |
| `sessionStorage` | `saans.plan` | Last `PlanOut` JSON |
| `sessionStorage` | `saans.ribbonTable` | `"1"` or absent |

On a schema bump, a migration function in `storage.js` upgrades `n → n+1` or discards. Never store anything else (no tokens, no free text, no Q&A history).

## 5. Server-side ephemeral state (in-memory only)

| Cache | Key | Value | TTL |
|---|---|---|---|
| `air_cache` | `f"{round(lat,2)}:{round(lon,2)}"` | Parsed hourly series | 15 min |
| `geo_cache` | lowercased query | Result list | 24 h |
| `narration_cache` | `sha256(engine_json + lang + prompt_version)` | `NarrationOut` | 30 min |
| `plan_cache` | `plan_fingerprint` | Engine context (for `/api/ask` and `/api/whatif`) | 30 min |

Nothing is persisted to disk. A restart empties all caches; on a cache miss, `/api/ask` and `/api/whatif` recompute the plan from the `profile` in the request. `plan_cache` holds only engine output, never the raw profile.

## 6. Static data files

### `data/snapshot_delhi.json`
```
{ "location": {"name": "Delhi", "lat": 28.61, "lon": 77.21},
  "captured_on": "YYYY-MM-DD",
  "timezone": "Asia/Kolkata",
  "hourly": [ {"time": "...", "pm2_5": 0.0, "pm10": 0.0, "temperature_2m": 0.0,
               "relative_humidity_2m": 0.0, "wind_speed_10m": 0.0}, ... 72 entries ] }
```
A representative severe-smog day. It must come from a real capture (not invented), be < 50 KB, and carry its capture date, which the UI shows.

### `config/assumptions.yaml` entry shape
```
indoor.penetration_factor:
  value: 0.0          # filled in Phase 1 from a cited source
  unit: dimensionless
  source: "<citation or URL>"
  confidence: low | medium | high
  verified: false     # becomes true only after a human checks the source
```
Required keys: `value`, `unit`, `source`, `confidence`, `verified`. A loader test fails if any key is missing. **No value may be invented without a source; unknown means `verified: false` with a placeholder source that says "to verify".**

### `config/actions.yaml` entry shape
```
- id: diy_corsi_box
  category: indoor
  title_key: action.diy_corsi_box.title
  cost_inr: 0          # actual estimate set in Phase 3 and labelled as an estimate
  effect: {type: added_cadr, cadr_m3h_assumption: indoor.diy_box_cadr}
  preconditions: {purifier: [none]}
  formula_id: indoor-model
```

## 7. RESERVED: v2 Postgres schema with RLS (do not build in v1)

Included only to lock the model for a future version with accounts. If this ever ships, use Supabase/Postgres with RLS enabled on every table.

```sql
-- NOT IMPLEMENTED IN V1
create table profiles (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null references auth.users(id) on delete cascade,
  display_name text check (char_length(display_name) <= 60),
  lang        text not null default 'en' check (lang in ('en','hi')),
  schema_version int not null default 1,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),
  unique (user_id)
);

create table households (
  id          uuid primary key default gen_random_uuid(),
  profile_id  uuid not null references profiles(id) on delete cascade,
  location_name text not null,
  lat         numeric(8,5) not null check (lat between -90 and 90),
  lon         numeric(8,5) not null check (lon between -180 and 180),
  adults      smallint not null check (adults between 1 and 10),
  children_under_12 smallint not null default 0 check (children_under_12 between 0 and 10),
  seniors_65_plus   smallint not null default 0 check (seniors_65_plus between 0 and 10),
  respiratory_condition boolean not null default false,
  home_size   text not null,
  purifier    text not null default 'none',
  cooking_fuel text not null,
  commute_mode text not null,
  commute_km  numeric(4,1) not null check (commute_km between 0 and 60),
  budget      text not null default 'zero'
);

create table saved_plans (
  id          uuid primary key default gen_random_uuid(),
  household_id uuid not null references households(id) on delete cascade,
  plan_fingerprint char(64) not null,
  created_at  timestamptz not null default now()
);

-- Row-level security
alter table profiles    enable row level security;
alter table households  enable row level security;
alter table saved_plans enable row level security;

create policy profiles_owner on profiles
  for all using (user_id = auth.uid()) with check (user_id = auth.uid());

create policy households_owner on households
  for all using (profile_id in (select id from profiles where user_id = auth.uid()))
  with check (profile_id in (select id from profiles where user_id = auth.uid()));

create policy saved_plans_owner on saved_plans
  for all using (household_id in (
    select h.id from households h join profiles p on p.id = h.profile_id
    where p.user_id = auth.uid()))
  with check (household_id in (
    select h.id from households h join profiles p on p.id = h.profile_id
    where p.user_id = auth.uid()));
```

Relationships: `auth.users 1─1 profiles 1─* households 1─* saved_plans`. No public read access; the service role key is never exposed to the browser.

## 8. Schema change rules

1. Any change to a wire model bumps `schema_version` if the browser-stored profile shape changes, and updates this file, the tests, and `tracker.md` in the same change.
2. Fields are only added as optional with defaults, or via a version bump with a migration. Never repurpose a field.
3. `extra="forbid"` stays on all request models.

# pyslpheat – Documentation

Load profile generation for district heating simulations.
Implements two German standards: **BDEW** (hourly, climate-dependent) and **VDI 4655** (15-min or hourly, day-type based).

---

## Table of Contents

1. [Installation & quick start](#installation--quick-start)
2. [BDEW module](#bdew-module)
   - [Standard call](#standard-call)
   - [Return value](#return-value)
   - [Profile types](#profile-types)
   - [Hourly factors](#hourly-factors)
   - [Weekdays and holidays](#weekdays-and-holidays)
   - [Configuration options](#configuration-options)
     - [DHW share](#dhw-share-dhw_share)
     - [Heating limit temperature](#heating-limit-temperature-heating_limit_temp)
     - [Heating exponent](#heating-exponent-heating_exponent)
     - [Flat DHW distribution](#flat-dhw-distribution-dhw_flat)
     - [Scaling modes](#scaling-modes-peak_design_kw--design_temperature)
     - [Stochastic post-processing](#stochastic-post-processing)
     - [Discrete DHW draw events](#discrete-dhw-draw-events-dhw_draw_events)
3. [VDI 4655 module](#vdi-4655-module)
   - [Standard call](#standard-call-1)
   - [Return value](#return-value-1)
     - [Hourly results](#hourly-results-resolution1h)
   - [Parameters](#parameters)
   - [Day-type classification](#day-type-classification)
4. [TRY weather data](#try-weather-data)
5. [Performance and caching](#performance-and-caching)
6. [References](#references)

---

## Installation & quick start

```bash
pip install .          # from the package root
# or editable install during development:
pip install -e .

# with GUI (PySide6 desktop application):
pip install ".[gui]"
```

```python
from pyslpheat import bdew_calculate, vdi4655_calculate
```

**GUI – no scripting required**

```bash
pyslpheat-gui          # launches the desktop application
```

The application covers the complete parameter set of both modules.
See [README.md](../README.md) for details.

---

## BDEW module

`bdew.calculate()` — also importable as `bdew_calculate` from the top-level package.

Implements the **SigLinDe** methodology from the *BDEW/VKU/GEODE guideline* for
temperature-dependent standard load profiles of residential and commercial buildings.

### Standard call

```python
from pyslpheat import bdew_calculate, TRY_BAUTZEN_2015

df = bdew_calculate(
    annual_heat_kWh = 20_000,          # annual heat demand [kWh/a]
    profile_type    = "HMF",           # building class (e.g. "HMF", "HEF", "GKO" …)
    subtype         = "03",            # subtype within class
    TRY_file_path   = TRY_BAUTZEN_2015,
    year            = 2026,
)
```

That's it for a deterministic profile at BDEW standard settings.

### Return value

A `pd.DataFrame` with an hourly `DatetimeIndex` (8 760 rows, 8 784 in leap years):

| Column | Unit | Description |
|---|---|---|
| `Q_heat_kWh` | kWh/h | Space heating demand |
| `Q_dhw_kWh` | kWh/h | Domestic hot water demand |
| `Q_total_kWh` | kWh/h | Total heat demand |
| `temperature_C` | °C | Hourly outside temperature from TRY |

```python
df["Q_total_kWh"].sum()   # → approx. annual_heat_kWh
df["Q_total_kWh"].max()   # → design peak load
```

---

### Profile types

All valid `profile_type` / `subtype` combinations, sourced directly from
`data/bdew/daily_coefficients.csv`. The descriptions follow the nomenclature of
the BDEW/VKU/GEODE guideline (Anlage 2a "Nomenklatur für Standardlastprofile"):

| `profile_type` | Available `subtype` values | Description |
|---|---|---|
| `"HEF"` | `"03"` `"04"` `"05"` `"33"` `"34"` | Single-family house (Einfamilienhaus) |
| `"HMF"` | `"03"` `"04"` `"05"` `"33"` `"34"` | Multi-family house (Mehrfamilienhaus) |
| `"GKO"` | `"01"` `"02"` `"03"` `"04"` `"05"` `"33"` `"34"` | Public authorities, banks and insurers, non-profit organisations (Gebietskörperschaften, Kreditinstitute und Versicherungen, Organisationen ohne Erwerbszweck) |
| `"GHA"` | `"01"` `"02"` `"03"` `"04"` `"05"` `"33"` `"34"` | Retail and wholesale trade (Einzel- und Großhandel) |
| `"GMK"` | `"01"` `"02"` `"03"` `"04"` `"05"` `"33"` `"34"` | Metal and motor vehicles (Metall und Kfz) |
| `"GBD"` | `"01"` `"02"` `"03"` `"04"` `"05"` `"33"` `"34"` | Other business services (sonstige betriebliche Dienstleistungen) |
| `"GBH"` | `"01"` `"02"` `"03"` `"04"` `"05"` `"33"` `"34"` | Accommodation (Beherbergung) |
| `"GWA"` | `"01"` `"02"` `"03"` `"04"` `"05"` `"33"` `"34"` | Laundries (Wäscherei) |
| `"GGA"` | `"01"` `"02"` `"03"` `"04"` `"05"` `"33"` `"34"` | Restaurants and bars (Gaststätten) |
| `"GBA"` | `"01"` `"02"` `"03"` `"04"` `"05"` `"33"` `"34"` | Bakeries and confectioneries (Bäckerei und Konditorei) |
| `"GGB"` | `"01"` `"02"` `"03"` `"04"` `"05"` `"33"` `"34"` | Horticulture (Gartenbau) |
| `"GPD"` | `"01"` `"02"` `"03"` `"04"` `"05"` `"33"` `"34"` | Paper and printing (Papier und Druck) |
| `"GMF"` | `"01"` `"02"` `"03"` `"04"` `"05"` `"33"` `"34"` | Household-like businesses (haushaltsähnliche Gewerbebetriebe) |
| `"GHD"` | `"03"` `"04"` `"33"` `"34"` | Aggregate profile for trade, commerce and services (Summenlastprofil Gewerbe/Handel/Dienstleistung) |

**Subtype numbering** (guideline Anlage 2a, "Kennzeichnung der Ausprägung"):

| Digit | Value | Meaning |
|---|---|---|
| first | `0` | Sigmoid profile of TU München (the original profiles) |
| first | `3` | SigLinDe profile of FfE (2015): sigmoid plus a linear part (non-zero `mH`, `bH`, `mW`, `bW`) |
| second | `1` / `2` | high / increased share of process gas (commercial `G*` types only) |
| second | `3` / `4` / `5` | medium / increased / high share of heating gas |

"Mit aufsteigenden Zahlen nimmt die Temperaturabhängigkeit des Verbrauchs zu
und der Anteil des Prozessgases ab": the higher the second digit, the more the
demand depends on the outside temperature. The digit describes this share of
temperature-dependent demand, not the insulation standard of the building. A
building with little space heating compared with its hot water demand, such as
a well-insulated new building, has a less temperature-dependent demand and so
fits a lower digit rather than `05`.

**Choosing a subtype:**

- `"33"` / `"34"` (SigLinDe) correct the systematic error of the pure sigmoid
  profiles at cold temperatures, which for many network operators led to
  increased "Unterspeisung" (guideline, section 2.2). The sigmoid flattens out
  in the cold: from −12.4 to −15 °C the daily factor h(ϑ) of `HMF03` rises by
  2.0 %, that of `HMF34` by 5.9 % (`HEF03` 3.0 %, `HEF34` 6.6 %). For
  households the guideline lists `HEF33`, `HEF34`, `HMF33` and `HMF34` as the
  profiles recommended for use.
- SigLinDe was developed only for the variants `03` and `04`. `"05"` exists only
  as a sigmoid profile; for households it was introduced in 2013 and has not
  been developed further.
- `"01"` / `"02"` exist only for the commercial `G*` types, whose demand can
  include process gas.
- `"GHD"` only has subtypes `"03"`, `"04"`, `"33"`, `"34"`.
- Where measured loads are available, the guideline describes checking the
  chosen variant against them (section 5.1.1 "Überprüfung der
  SLP-Ausprägung"), above all in the cold temperature range.

Sections and quotations were checked against the guideline edition of
30.06.2016 (Anlage 2a on p. 117 f., section 2.2 on p. 14 f.).

---

### Hourly factors

The daily heat demand is split into 24 hours with the BGW hourly factors
(`data/bdew/hourly_coefficients.csv`), which depend on the profile type, the
weekday and the outside temperature. They are tabulated for ten temperature
classes of 5 K, stored under their centres −17.5, −12.5, … 27.5 °C. Each hour
interpolates linearly between the factors of the two class centres around its
hourly temperature; at a class centre it takes that class's factors.

The outer classes are open-ended (BGW P 2006/8, table 10: "Temp. <= -15 °C"
and "Temp. > 25 °C"). Hours below −17.5 °C therefore get the factors of the
−17.5 °C class, hours at or above 27.5 °C those of the 27.5 °C class.

Because every hour uses its own temperature, the 24 interpolated factors of a
day add up to exactly 100 % only when the temperature is the same in every hour
of the day. They are therefore scaled to 100 % per day, so the hourly loads of
a day always add up to its daily demand from the SigLinDe function.

Up to 0.4.2 the interpolation had the wrong sign and hours outside the table
got no load; up to 0.4.3 the daily sums of the factors were not scaled (see
the changelog).

---

### Weekdays and holidays

Weekdays are numbered as in ISO 8601, 1 = Monday … 7 = Sunday, everywhere:
in `generate_year_months_days_weekdays`, in the weekday columns `1` … `7` of
`data/bdew/daily_coefficients.csv` (the weekday factors F_WT, Mo … So as in
the guideline) and in the column `Wochentag` of
`data/bdew/hourly_coefficients.csv`.

| Day | Weekday factor | Hourly factors |
|---|---|---|
| Monday … Saturday | factor of the weekday | table of the weekday |
| Sunday | Sunday factor | Sunday table |
| Nationwide public holiday | Sunday factor | Sunday table |

The public holidays are the nine nationwide ones of the guideline
(`compute_holidays`: New Year's Day, Good Friday, Easter Monday, Labour Day,
Ascension Day, Whit Monday, German Unity Day, Christmas Day and Boxing Day).
The guideline gives all of them the Sunday for the weekday factor, because
consumption on holidays is closest to that on Sundays (Leitfaden 27.03.2026,
Anlage 3, Tabelle 24). The hourly factors follow the same day.

Residential profiles (HEF, HMF) have the weekday factor 1 and the same hourly
factors on every day, so weekdays and holidays do not affect them.

The weekday factors were checked against the guideline of 27.03.2026
(Anlage 6), the hourly factors of GKO, GHA and GMK against BGW P 2006/8
(Anhang III, one table per weekday) and those of the bakeries against Hellwig
(2003, Anhang 3).

Up to 0.6.0 weekdays ran from 1 = Sunday to 7 = Saturday in the code and in
both tables. Public holidays got weekday 7 and so the Saturday factors. The
Sunday hourly factors of GKO were a copy of the Monday ones, and GBA and GGA
had each other's weekday factors (see the changelog).

---

### Configuration options

#### DHW share (`dhw_share`)

```python
df = bdew_calculate(..., dhw_share=0.25)
```

Overrides the DHW fraction of the total annual heat demand.
Without this parameter the split is taken directly from the BDEW sigmoid
coefficients, which varies by profile type (TRY Bautzen 2015: 6–12 % for the
sigmoid profiles of HEF and HMF, 16–21 % for `33` and `34`, 0–94 % for the
commercial types).

- `dhw_share=0.25` → DHW is forced to exactly 25 % of `annual_heat_kWh`.
- Space heating is scaled correspondingly so the annual total is preserved.
- With a design load (modes B and C) the design-day power is met as well.
- Profiles without any DHW demand (`D` = 0, e.g. `GBH05`) ignore it with a warning.
- Set to `None` (default) to use the BDEW-native split.

---

#### Heating limit temperature (`heating_limit_temp`)

```python
df = bdew_calculate(..., heating_limit_temp=15.0)
```

Sets a **heating limit temperature (Heizgrenztemperatur)** [°C].
On any day where the *allocation temperature* (BDEW 4-day weighted average)
exceeds this threshold, the space heating demand is set to zero.
DHW is unaffected.

| Value | Effect |
|---|---|
| `None` (default) | No limit — heating follows the sigmoid for all temperatures |
| `15.0` | Standard heating limit temperature (DIN EN 12831 reference) |
| `12.0` | More aggressive cut-off, larger summer zero-load period |

> **Note:** The annual energy target `annual_heat_kWh` is always met exactly.
> When warm days are zeroed, the normalization factor `KW` is recalculated on
> the remaining heating days so they scale up accordingly.

---

#### Heating exponent (`heating_exponent`)

```python
df = bdew_calculate(..., heating_exponent=1.5)
```

Applies a **power-law reshaping** to the daily heating distribution after all
other shaping steps.  Annual heating sum is always preserved by renormalization.
With a design load (modes B and C) the design-day power is kept instead; in mode B
the annual heating sum then depends on the exponent.

```
daily_demand_shaped = daily_demand ^ exponent
daily_demand_shaped *= original_annual_sum / shaped_annual_sum
```

| Value | Effect |
|---|---|
| `1.0` (default) | Standard BDEW shape (no change) |
| `> 1` | Sharper winter peaks, longer near-zero summer periods (useful if measured building has higher temperature sensitivity than BDEW average) |
| `< 1` | Flatter profile, smaller peak-to-base ratio |

Combine with `heating_limit_temp` to get the sharpest winter peak:

```python
df = bdew_calculate(..., heating_limit_temp=12.0, heating_exponent=1.5)
```

---

#### Flat DHW distribution (`dhw_flat`)

```python
df = bdew_calculate(..., dhw_flat=True)
```

By default DHW follows the same hourly factors as space heating (BDEW BGW table,
temperature and weekday dependent).  With `dhw_flat=True` the daily DHW energy
is distributed uniformly across 24 hours (1/24 per hour).

Useful when:
- The DHW system has a large buffer storage that decouples generation from demand.
- Only the daily DHW energy profile matters, not the intraday shape.

---

#### Scaling modes (`peak_design_kW` + `design_temperature`)

The module supports three scaling modes. `peak_design_kW` always refers to space
heating and is also met together with `dhw_share` and `heating_exponent`.

##### Mode A – Annual energy only (default)

```python
df = bdew_calculate(annual_heat_kWh=20_000, ...)
```

`KW` (BDEW normalisation constant) is solved so that
`sum(profile) = annual_heat_kWh`. Profile shape is purely BDEW-standard.

---

##### Mode B – Design load only

```python
df = bdew_calculate(
    annual_heat_kWh  = None,
    peak_design_kW   = 13.0,    # [kW] design heating power
    design_temperature = -12.4, # [°C] design outside temperature
    ...
)
```

`KW` is set so that the **daily mean heating power at `design_temperature`**
equals `peak_design_kW`. The annual energy is a **derived output** — read it
from `df["Q_heat_kWh"].sum()`. With `dhw_share` the DHW demand is added to this
heating demand.

Use this when you know the installed boiler/heat pump size but not the annual
consumption.

---

##### Mode C – Both annual energy and design load (recommended for networks)

```python
df = bdew_calculate(
    annual_heat_kWh    = 20_000,
    peak_design_kW     = 13.0,
    design_temperature = -12.4,
    ...
)
```

With `dhw_share`, space heating gets the share `1 - dhw_share` of the annual energy
and the annual condition applies to it. Both constraints are satisfied
simultaneously by finding the exponent `β` such
that the power-law shaped heating profile `h^β` meets:

```
KW · h_design^β = peak_design_kW · 24       (design-day condition)
KW · (Σ h^β · F_D + Σ h_dhw · F_D) = annual_heat_kWh   (annual condition)
```

`β > 1` means the building has higher temperature sensitivity than the BDEW
average (steeper heating curve); `β < 1` means flatter.
This mode is most useful for district heating network sizing: it honours both
the measured annual meter reading and the calculated design load.

---

#### Stochastic post-processing

```python
df = bdew_calculate(
    ...,
    stochastic              = True,
    stochastic_seed         = 42,       # None for different result each run
    stochastic_sigma_sh     = 0.12,     # log-normal σ for space heating (~12%)
    stochastic_sigma_dhw    = 0.20,     # log-normal σ for DHW (~20%)
    stochastic_max_shift_sh = 1,        # ±hours daily peak shift, space heating
    stochastic_max_shift_dhw= 2,        # ±hours daily peak shift, DHW
)
```

Two independent manipulations are applied **after** all deterministic shaping,
in this order:

**Step 1 – Peak jitter** (`max_shift_*`)
Each day's hourly profile is shifted circularly by a uniformly random integer
in `[-max_shift, +max_shift]` hours. Space heating and DHW are shifted
independently because DHW peaks are more behaviour-driven.
Daily energy sums are preserved (circular shift, no clipping).

**Step 2 – Log-normal amplitude noise** (`sigma_*`)
Each hour is multiplied by a log-normal factor with `μ=0` in log-space.
Hours that are exactly zero (summer nights without heating) are kept at zero.
The annual sum is renormalized to the original value after the noise is applied,
so **energy balance is always exact**.

Higher `sigma_dhw` than `sigma_sh` is appropriate because DHW is
behaviour-driven and has more day-to-day variability than climate-driven
space heating.

> **Why stochastic?** BDEW profiles are statistical averages — all days with
> similar temperature produce near-identical curves. Stochastic post-processing
> adds realistic day-to-day variability for network transient simulations
> without violating the annual energy constraint.

---

#### Discrete DHW draw events (`dhw_draw_events`)

```python
df = bdew_calculate(
    ...,
    dhw_draw_events  = True,
    dhw_draws_per_day= 4.0,   # expected draw events per day (Poisson rate)
    dhw_draw_seed    = 42,
)
```

Replaces the smooth BDEW DHW baseline with **stochastic clustered draw events**,
moving further away from the statistical average profile towards realistic
individual-building behaviour.

**Draw model:**

| Property | Distribution |
|---|---|
| Draws per day | Poisson(`dhw_draws_per_day`) |
| Draw start | Bimodal: 60 % morning (05–09 h), 40 % evening (17–22 h) |
| Duration | Uniform(1, 3 h) contiguous block |
| Amplitude | Log-normal(μ=0, σ=0.4), capped at 2× |

Hours outside of draw blocks are set to zero, producing realistic zero-load gaps
between events.  Annual DHW energy is preserved by renormalisation.

| Parameter | Default | Effect |
|---|---|---|
| `dhw_draws_per_day` | `4.0` | More draws → smoother; fewer → larger gaps and spikes |
| `dhw_draw_seed` | `42` | Independent of `stochastic_seed`; set to different values to compare realisations |

> **Note:** `dhw_draw_events` is applied after `stochastic` post-processing.
> Combining both is valid but activating `dhw_draw_events` already provides
> sufficient DHW variability for most use cases.

---

## VDI 4655 module

`vdi4655.calculate()` — also importable as `vdi4655_calculate` from the top-level package.

Implements the **VDI 4655** reference load profile method for residential buildings.
The type days, equations and scope follow the edition of July 2021. The data
(daily factors and profiles) are those of the edition of May 2008. Profiles are based on 10 discrete **day types**
classified by season, weekday type, and cloud cover.

### Standard call

```python
import numpy as np
from pyslpheat import vdi4655_calculate

holidays = np.array([
    "2026-01-01", "2026-04-03", "2026-04-06",
    "2026-05-01", "2026-05-14", "2026-05-25",
    "2026-10-03", "2026-12-25", "2026-12-26",
], dtype="datetime64[D]")

df = vdi4655_calculate(
    annual_heating_kWh     = 15_000,
    annual_dhw_kWh         =  5_000,
    annual_electricity_kWh =  4_000,   # required by VDI 4655
    building_type          = "MFH",
    number_people_household= 4,
    year                   = 2026,
    climate_zone           = "9",
    TRY                    = "path/to/TRY.dat",
    holidays               = holidays,
)
```

### Return value

A `pd.DataFrame` with a **15-minute** `DatetimeIndex` (35 040 rows, 35 136 in leap years):

| Column | Unit | Description |
|---|---|---|
| `Q_heat_kWh` | kWh/15min | Space heating |
| `Q_dhw_kWh` | kWh/15min | Domestic hot water |
| `Q_total_kWh` | kWh/15min | Total heat |
| `Q_electricity_kWh` | kWh/15min | Electricity |
| `temperature_C` | °C | Hourly TRY temperature (repeated ×4) |

#### Hourly results (`resolution="1h"`)

VDI 4655 defines its profiles in 15-minute steps, which is the default. With
`resolution="1h"` the four quarter-hours of each hour are added up:

```python
df = vdi4655_calculate(..., resolution="1h")
```

- 8 760 rows (8 784 in leap years) with an hourly `DatetimeIndex`, the same
  time steps as `bdew_calculate()`, so profiles of both modules can be stacked
  or added without resampling
- energy columns in kWh per hour (= mean power in kW); the annual sums are the
  same as in the 15-minute result
- `Q_total_kWh` is exactly `Q_heat_kWh + Q_dhw_kWh`, as in the 15-minute result
- `temperature_C` holds the hourly TRY temperature

### Parameters

| Parameter | Type | Description |
|---|---|---|
| `annual_heating_kWh` | float | Annual space heating demand [kWh/a] |
| `annual_dhw_kWh` | float | Annual DHW demand [kWh/a] |
| `annual_electricity_kWh` | float | Annual electricity demand [kWh/a] — required by the VDI 4655 day-type scaling, included in output |
| `building_type` | `"EFH"`, `"MFH"` | Single-family, multi-family |
| `number_people_household` | int | Number of occupants (EFH, up to 6) or dwelling units (MFH, up to 25) — scales the day-type energy factors. Higher numbers are outside the scope of VDI 4655 and log a warning; a `ValueError` is raised if a day would get a negative demand |
| `year` | int | Calculation year |
| `climate_zone` | `"1"`–`"15"` (str or int) | DWD climate zone; zone 9 = central Germany. Any other value raises a `ValueError` |
| `TRY` | str | Path to DWD TRY `.dat` file (provides temperature and cloud cover) |
| `holidays` | iterable of dates | Public holidays → treated as Sundays in day-type classification. `datetime64`, `date`, `Timestamp` or ISO strings in a list, set or array, e.g. `bdew.compute_holidays(year)`; `None` for no holidays |
| `resolution` | `"15min"` (default), `"1h"` | Time step of the result; `"1h"` adds up the quarter-hours of each hour (see [Hourly results](#hourly-results-resolution1h)) |

### Day-type classification

Each day is classified into one of 10 type codes by combining three criteria:

| Criterion | Values | Condition |
|---|---|---|
| **Season** (Jahreszeit) | `W` (winter), `Ü` (transition), `S` (summer) | Daily mean temp: `< 5 °C` / `5–15 °C` / `> 15 °C` |
| **Day type** | `W` (workday), `S` (Sunday/holiday) | `W`: Monday to Saturday unless a public holiday; `S`: Sundays and public holidays |
| **Cloud cover** | `H` (clear, < 5 oktas), `B` (cloudy, ≥ 5 oktas), `X` (summer, n/a) | Daily mean cloud cover from TRY; always `X` in summer |

Examples: `WWH` (winter workday, clear), `SWX` (summer workday), `ÜSB` (transition Sunday, cloudy).

The definitions are those of VDI 4655:2021, section 2. Up to 0.7.0 Saturdays were
`S` and Sundays `W`, and days counted as cloudy from 4 oktas.

Each day type has a **daily energy factor** (`F_heiz,TT`, `F_TWW,TT`, `F_el,TT`) from
`Faktoren.csv` that scales the annual energy onto the specific day. Where
`F_TWW,SWX` would make the DHW demand negative it is set to 0 (section 6.3).
The intraday shape comes from the 96-interval profile CSV files
(`MFH<DayType>.csv` etc.).

> **Limitation:** VDI 4655 is a step-profile method — all days of the same type
> are identical. There is no temperature-continuous interpolation like BDEW.
> For smooth climate-following profiles prefer BDEW; for standard-compliant
> residential profiles use VDI 4655.

---

## TRY weather data

Both modules require a **DWD Test Reference Year** (TRY) `.dat` file, providing
8 760 hourly rows of meteorological data for a full year.

- **Source:** [DWD / BBSR Test Reference Years](https://www.bbsr.bund.de/BBSR/DE/forschung/programme/zb/Auftragsforschung/5EnergieKlimaBauen/2013/testreferenzjahre/01-start.html)
- **Format:** fixed-width text, header block ends with a line starting `***`, then one row per hour
- Column index 5 = air temperature `t [°C]`
- Column index 9 = cloud cover `N [oktas]` (VDI 4655 only)

### Leap years

With a leap year as `year` the result covers all 366 days, including
29 February: 8 784 hourly values for BDEW, 35 136 quarter-hourly values for
VDI 4655. A TRY file with 8 760 hours is extended by repeating the weather of
28 February for 29 February; a file that already has 8 784 hours is used as it
is. Weekdays and holidays follow the real calendar of the year. Any other
number of hours raises a `ValueError` that states it.

Annual energies are met exactly in leap years as well. In VDI 4655 the share
of one day in the daily energy formula (1/365 in the standard) is 1/366 in a
leap year.

### Bundled station – Bautzen

pyslpheat ships six TRY files for DWD station **Bautzen** in `data/try/`:

| Constant | File | Description |
|---|---|---|
| `TRY_BAUTZEN_2015` | `TRY2015_…_Jahr.dat` | Present climate – average year |
| `TRY_BAUTZEN_2015_WINTER` | `TRY2015_…_Wint.dat` | Present climate – extreme cold winter |
| `TRY_BAUTZEN_2015_SUMMER` | `TRY2015_…_Somm.dat` | Present climate – extreme hot summer |
| `TRY_BAUTZEN_2045` | `TRY2045_…_Jahr.dat` | Future scenario (2045) – average year |
| `TRY_BAUTZEN_2045_WINTER` | `TRY2045_…_Wint.dat` | Future scenario (2045) – extreme cold winter |
| `TRY_BAUTZEN_2045_SUMMER` | `TRY2045_…_Somm.dat` | Future scenario (2045) – extreme hot summer |

The extreme files let you bracket design cases: the winter file drives maximum
heating peak load; the summer file drives minimum heating (and maximum cooling)
load. Comparing all three variants of the same climate epoch tests robustness
of a network design.

```python
from pyslpheat import (
    bdew_calculate,
    TRY_BAUTZEN_2015,
    TRY_BAUTZEN_2015_WINTER,
    TRY_BAUTZEN_2015_SUMMER,
)

scenarios = {
    "avg":    TRY_BAUTZEN_2015,
    "winter": TRY_BAUTZEN_2015_WINTER,
    "summer": TRY_BAUTZEN_2015_SUMMER,
}
for label, try_path in scenarios.items():
    df = bdew_calculate(annual_heat_kWh=20_000, profile_type="HMF", subtype="03",
                        TRY_file_path=try_path, year=2015)
    print(f"{label:6s}  peak={df['Q_total_kWh'].max():.1f} kWh/h")
```

### TRY filename encoding

The numeric part of a TRY filename encodes the **WGS 84 coordinates** of the
measurement station:

```
TRY2015_511676144222_Jahr.dat
         ──────────
         511676  144222
         └─lat─┘ └─lon─┘
         51.1676°N  14.4222°E   →  Bautzen, Saxony
```

Split rule: first 6 digits = latitude (2 integer + 4 decimal), last 6 digits =
longitude (2 integer + 4 decimal).

> **Climate zone:** Bautzen is in DWD climate zone **9** (central/eastern Germany).

---

## Performance and caching

`calculate()` is usually called once per building, with the same weather file
for all buildings. Everything that does not depend on the building is
therefore loaded once per process and reused by later calls. Results are
identical to those of version 0.3.0; only the runtime changed.

### Timings

Per call, wall clock, same weather file for all calls
(Windows 11, Python 3.12, numpy 2.3, pandas 2.3):

| | 0.3.0 | 0.4.0, first call in a process | 0.4.0, later calls |
|---|---|---|---|
| `bdew_calculate` | ≈ 28 ms | ≈ 27 ms | ≈ 1.6 ms |
| `vdi4655_calculate` | ≈ 115 ms | ≈ 35 ms | ≈ 2.4 ms |
| `bdew_calculate(stochastic=True)` | ≈ 185 ms | – | ≈ 4.5 ms |
| `bdew_calculate(dhw_draw_events=True)` | ≈ 45 ms | – | ≈ 9 ms |

Reproduce with `python benchmarks/bench_calculate.py`.

### What is cached

| Data | Cached per | Memory |
|---|---|---|
| TRY weather file, BDEW module (temperature) | file | ≈ 70 kB per file |
| TRY weather file, VDI 4655 module (five arrays) | file | ≈ 350 kB per file |
| BDEW daily coefficients and weekday factors | process | ≈ 20 kB |
| BDEW hourly factor tables (all 14 profile types) | process | ≈ 0.2 MB |
| VDI 4655 daily factors (`Faktoren.csv`) | process | < 0.1 MB |
| VDI 4655 load profiles (up to 20 files) | process | ≈ 50 kB |

With one weather file this adds up to roughly 1 MB. Each module keeps the
eight most recently used weather files, so the upper bound is about 4 MB.

### Invalidation

- **Weather files** are identified by their absolute path. A cached file is
  used as long as its modification time and size are unchanged; otherwise it
  is read again on the next call. A file that is rewritten with the same size
  *and* the same modification time is not noticed.
- **Bundled tables** (`data/bdew/`, `data/vdi4655/`) are read once and kept
  until the process ends. After editing these CSV files, restart the process
  or call `clear_caches()`.
- `pyslpheat.clear_caches()` drops everything; the next call loads it again.

```python
import pyslpheat

pyslpheat.clear_caches()
```

### Safe use of results

Cached arrays are read-only and never handed out. `calculate()` returns a
newly built DataFrame on every call, and `import_TRY()` returns copies, so
callers may modify whatever they receive without affecting later calls.

### Threads and processes

`calculate()` may be called from any thread, for example from a `QThread`
in a GUI application, and from several threads at once. Cache bookkeeping is
protected by a lock, and cached data is never modified after it has been
stored. If several threads make the very first call at the same moment, a
file may be parsed more than once; the results are the same.

The caches live in the process. Worker processes (`multiprocessing`) each
build their own on first use.

---

## GUI – Desktop-Anwendung

pyslpheat enthält eine grafische Oberfläche (PySide6, Qt for Python unter
LGPLv3), die den vollständigen Parametersatz beider Module ohne Scripting
zugänglich macht.

### Installation & Start

```bash
pip install ".[gui]"   # PySide6 + matplotlib werden mitinstalliert
pyslpheat-gui
```

### BDEW SigLinDe-Tab

![BDEW SigLinDe tab](img/pyslpheat_gui_BDEW.jpg)

Alle Parameter aus `bdew_calculate()` sind einstellbar: Profiltyp, Subtyp,
Skalierungsmodus (Jahresenergie / Auslegungslast / Beides), Wärmeverteilung
(TWW-Anteil, Heizgrenztemperatur, Heizexponent, flache TWW-Verteilung) und
stochastische Nachbearbeitung (Seed, σ-Werte, max. Peak-Verschiebung).

### VDI 4655-Tab

![VDI 4655 tab](img/pyslpheat_gui_VDI4655.jpg)

Alle Parameter aus `vdi4655_calculate()` sind einstellbar: Gebäudetyp,
Personenzahl (EFH) oder Wohneinheiten (MFH), Jahr, Klimazone, Auflösung (15 Minuten oder 1 Stunde),
Jahresenergien für Raumwärme, TWW und Strom.
Feiertage können manuell eingegeben oder per Knopfdruck als gesetzliche
deutsche Feiertage für das gewählte Jahr automatisch befüllt werden.

### Gemeinsame Funktionen

- TRY-Auswahl: alle sechs gebündelten Bautzen-Dateien per Dropdown, plus
  Dateibrowser für eigene TRY-Dateien
- Eingebetteter Matplotlib-Plot mit Navigationstoolbar (Zoom, Pan, Speichern)
- CSV-Export der Ergebnisse (Semikolon-getrennt, Dezimalkomma)
- Berechnung läuft im Hintergrund-Thread — kein GUI-Freeze bei langen Läufen

---

## References

### BDEW module

**BDEW/VKU/GEODE (2025)**
*Leitfaden — Abwicklung von Standardlastprofilen Gas*, Berlin, 28.10.2025.
Defines the SigLinDe sigmoid + linear daily demand formula and the coefficient
table for all residential (HEF, HMF) and commercial (G-type) profile classes.
→ Coefficient data extracted into `data/bdew/daily_coefficients.csv`.
Weekday factors (Anlage 6) and the treatment of public holidays (Anlage 3,
Tabelle 24) checked against the edition of 27.03.2026.

**FfE München (July 2015)**
*Weiterentwicklung des Standardlastprofilverfahrens Gas*
Underlying method for subtypes 33/34 with non-zero linear correction terms
(`mH`, `bH`, `mW`, `bW`).

**BGW/DVGW (August 2006)**
*Anwendung von Standardlastprofilen zur Belieferung nichtleistungsgemessener Kunden*
Hourly shape factors (Stundenfaktoren) by temperature class and weekday type.
→ Extracted into `data/bdew/hourly_coefficients.csv`. Anhang III holds one
table per weekday (Montag … Sonntag) for GKO, GHA and GMK.

**Hellwig, M. (2003)**
*Entwicklung und Anwendung parametrisierter Standard-Lastprofile*,
dissertation, TU München. Anhang 3: hourly factors of the individual
commercial categories, one table per weekday.

### VDI 4655 module

**VDI 4655 (July 2021)**
*Referenzlastprofile von Wohngebäuden für Strom, Heizung und Trinkwarmwasser sowie Referenzerzeugungsprofile für Fotovoltaikanlagen*
Defines the day-type classification (season × weekday × cloud cover), the daily
energy equations and the scope (EFH up to 6 occupants, MFH up to 25 units).

**VDI 4655 (May 2008)**
*Referenzlastprofile von Ein- und Mehrfamilienhäusern für den Einsatz von KWK-Anlagen*
Daily energy factors `F_heiz,TT`, `F_TWW,TT`, `F_el,TT` and the quarter-hourly
intraday load profiles, compared with the data in oemof-demand and lpagg.
→ Day-type profiles in `data/vdi4655/load_profiles/`;
daily factors in `data/vdi4655/Faktoren.csv`.

### TRY weather data

**DWD / BBSR (July 2017)**
*Handbuch - Ortsgenaue Testreferenzjahre von Deutschland für mittlere, extreme und zukünftige Witterungsverhältnisse*
Provides the hourly meteorological data (temperature, cloud cover, radiation)
used for day-type classification and profile temperature-scaling.
→ Bundled TRY files for Bautzen in `data/try/`; further files available from
[DWD / BBSR](https://www.bbsr.bund.de/BBSR/DE/forschung/programme/zb/Auftragsforschung/5EnergieKlimaBauen/2013/testreferenzjahre/01-start.html).

# Changelog

All notable changes to this project will be documented in this file.

## [0.8.0] — 2026-12-22

### Fixed
- BDEW: `GHA05` returned 0 kWh for the whole year. Its coefficient `B` had lost
  the minus sign; it is −39.280256 (BGW P 2006/8, Anhang II). Coefficients that
  give no valid daily factor now raise a `ValueError`
- BDEW: `peak_design_kW` (modes B and C) is also met together with `dhw_share` and
  `heating_exponent`. Both moved the power on the design day before, e.g. by
  −14 to −17 % with `dhw_share=0.25` and HMF03. In mode B the DHW demand is now
  added to the heating demand that follows from the design load
- BDEW: eleven hourly factors of `GKO` and `GHA` had lost their last digit (e.g.
  2.8 instead of 2.85). Loads change by less than 1 % of the peak
- VDI 4655: Sundays and public holidays get the type days `S`, Saturdays `W`
  (VDI 4655:2021, section 2). Saturdays were `S` and Sundays `W`
- VDI 4655: days are cloudy (`B`) from a mean cloud cover of 5/8, not 4/8
  (section 2)
- VDI 4655: seven transcription errors in `Faktoren.csv`: lost minus signs in
  `EFH1SWX`, `EFH3SWX` (DHW) and `EFH3ÜWB` (DHW and electricity), swapped or lost
  digits in `EFH2WWB`, `MFH4WSH` and `MFH3ÜSH`. They now agree with oemof-demand
  and lpagg, which use the same edition
- VDI 4655: the heating profile `EFHÜSH` had been summed up one minute late
- VDI 4655: holidays given as strings or as a set, such as the result of
  `bdew.compute_holidays()`, were ignored without a message
- VDI 4655: the DHW factor of `SWX` is 0 where it would make the demand negative
  (section 6.3)
- GUI: the modes with a design load ask for missing or invalid values instead of
  ignoring them; the field for the number of people is labelled "Wohneinheiten"
  for MFH and limited to the scope of VDI 4655 (6 occupants, 25 units)

Effect on VDI 4655, 15 MWh/a heating and 3 MWh/a DHW, 2023, TRY2015 Bautzen;
annual totals are unchanged:

| Building, climate zone | Annual hourly peak | Daily heat demand | Days changed by more than 1 % |
|---|---|---|---|
| EFH, 3 occupants, zone 9 | +0.3 % | −33 to +50 % | 286 |
| EFH, 3 occupants, zone 1 | +8.9 % | −38 to +25 % | 351 |
| EFH, 3 occupants, zone 3 | +12.1 % | −29 to +23 % | 285 |
| MFH, 10 units, zone 9 | −0.4 % | −17 to +32 % | 111 |

### Changed
- VDI 4655: an unknown climate zone raises a `ValueError` instead of continuing
  with flat default factors; the zone may also be an `int`
- VDI 4655: numbers of occupants or units outside the scope log a warning, and
  a `ValueError` is raised if a day would still get a negative demand
- BDEW: `peak_design_kW` without `design_temperature` (or the reverse) and a
  `dhw_share` for profiles without DHW demand log a warning

### Documentation
- The VDI 4655 data are those of the edition of May 2008, not of July 2021
- README: the VDI 4655 weekday issue is fixed; new known issues about the edition
  of the data and a possible 15-minute offset of the MFH profiles
- Corrected the typical DHW shares of the BDEW profiles

### Tests
- New tests of all 91 BDEW profiles, of the design load with `dhw_share` and
  `heating_exponent`, of the VDI 4655 type days and inputs, and of the GUI
- Golden master: the GKO, VDI 4655 and one HEF33 case are re-recorded; the tests
  also pass with pandas 3
- GitHub Actions run the tests with Python 3.9 to 3.13

## [0.7.0] — 2026-12-01

### Fixed
- BDEW: public holidays get the Sunday weekday factor and the Sunday hourly
  factors, as the guideline prescribes (Leitfaden 27.03.2026, Anlage 3,
  Tabelle 24). They got weekday 7, which in the old numbering
  (1 = Sunday … 7 = Saturday) was Saturday
- BDEW: the Sunday hourly factors of `GKO` are those of BGW P 2006/8,
  Anhang III. In all temperature classes they were a copy of the Monday ones
- BDEW: `GBA` (bakeries) and `GGA` (restaurants) had each other's weekday
  factors, in every subtype. They are now those of the guideline (Anlage 6);
  the sigmoid and linear coefficients were right

Effect, 100 MWh/a, 2015, TRY2015 Bautzen; annual totals are unchanged:

| Profile | Daily sums | Hourly shape | Annual peak |
|---|---|---|---|
| `GKO34` | holidays +6.35 %, other days −0.13 % | 52 Sundays and 9 holidays, up to +147 % of the daily mean in one hour | −0.13 % |
| `GHA34` | holidays −7.50 %, other days +0.16 % | 9 holidays | +0.16 % |
| `GBD34` | holidays +20.1 %, other days −0.36 % | 9 holidays | −0.36 % |
| `GBA34` | Saturdays −53.1 %, Mon–Fri +7.4 to +16.5 %, Sundays −5.3 %, holidays −7.6 % | 9 holidays | −22.1 % |
| `GGA34` | Saturdays +111 %, Mon–Fri −7.8 to −15.0 %, Sundays +4.6 %, holidays +106 % | unchanged | −11.7 % |
| `HEF`, `HMF` | unchanged | unchanged | unchanged |

The other commercial profile types change on holidays as GHA and GBD do.

### Changed
- Weekdays are numbered 1 = Monday … 7 = Sunday (ISO 8601) throughout:
  `bdew.generate_year_months_days_weekdays` and
  `vdi4655.generate_year_months_days_weekdays` return ISO weekday numbers
  (before 1 = Sunday … 7 = Saturday, although the docstrings said
  1 = Monday). Code that uses these numbers directly has to be adapted.
  The weekday columns of `data/bdew/daily_coefficients.csv` are labelled
  `1` … `7` = Mo … So, and the `Wochentag` column of
  `data/bdew/hourly_coefficients.csv` is recoded the same way; every factor
  keeps its weekday. This renumbering alone changes no result
- VDI 4655 results are unchanged: Saturdays still get the Sunday/holiday day
  type and Sundays the working-day type (known issue)

### Documentation
- Documentation: new section "Weekdays and holidays" (BDEW); sources of the
  weekday and hourly factors
- README: the BDEW part of the known issue about weekday numbers is fixed;
  the VDI 4655 part stays a known issue

### Tests
- `tests/test_weekdays.py`: weekday numbers of known dates and of every year
  from 1900 to 2100, weekday factors against the guideline, hourly rows
  against P 2006/8 and Hellwig (2003), and what `calculate()` gives Saturdays,
  Sundays and holidays
- Golden master: the GBD, GKO and GMF cases are re-recorded

## [0.6.0] — 2026-11-16

### Added
- `vdi4655.calculate(..., resolution="1h")` returns hourly instead of
  quarter-hourly values: the four quarter-hours of each hour are added up, so
  the result has the same time steps as `bdew.calculate()` (8 760 values,
  8 784 in leap years) and profiles of both modules can be combined without
  resampling. Values are kWh per hour (= mean power in kW), the annual sums are
  those of the quarter-hourly result. The default `resolution="15min"` is
  unchanged ([#2](https://github.com/JonasPfeiffer123/pyslpheat/issues/2))
- GUI: the VDI 4655 tab offers the resolution (15 minutes or 1 hour)

### Changed
- GUI: the VDI 4655 tab is titled "VDI 4655" instead of "VDI 4655 (15-Minuten)"

### Documentation
- README: the different time steps of the two modules are no longer listed as
  a known issue

## [0.5.0] — 2026-11-16

### Changed
- GUI: built on PySide6 (Qt for Python, LGPLv3) instead of PyQt6 (GPLv3 or
  commercial), whose licence did not fit the MIT licence of the package. The
  `[gui]` extra installs `PySide6-Essentials>=6.5` instead of `PyQt6>=6.5`;
  look and behaviour of the GUI are unchanged. An existing PyQt6 installation
  is no longer used and can be removed
- The funding logo is no longer installed with the package; it is only shown
  in the README and now lives in `docs/img`, as an sRGB JPEG of 54 KiB
  instead of a CMYK JPEG of 782 KiB

Calculation functions and results are unchanged.

## [0.4.5] — 2026-10-13

### Fixed
- GUI: the labels of GBD ("Bäckerei/Konditorei") and GBA ("Bäder") were
  wrong; GBA is the bakery profile, GBD other business services. The labels
  of GKO, GHA, GMF and GHD follow the guideline's nomenclature
- GUI: profile type GHD offered subtype 05, which does not exist and failed
  with `ValueError`
- GUI: subtype labels described the second digit as insulation standard
  (e.g. "05 – sehr gering gedämmt (Altbau)"); they now name the profile
  family and the process or heating gas share

### Documentation
- Subtypes in docs, README and docstrings: the second digit was described as
  insulation standard (03 old stock … 05 new build) and 33/34 as a special case
  for poorly sealed halls. According to the BDEW/VKU/GEODE guideline
  (Anlage 2a) the first digit separates the sigmoid profiles of TU München
  (0x) from the SigLinDe profiles of FfE (3x); the second digit gives the
  share of process or heating gas (1/2 high/increased process gas, 3/4/5
  medium/increased/high heating gas), i.e. how temperature-dependent the
  demand is. 33/34 are the newer standard profiles that correct the error of
  the sigmoid at cold temperatures
- docs: profile type descriptions follow the guideline; GGB is horticulture
  (was wholesale trade), GMF household-like businesses (was mixed
  commercial), GKO public authorities, banks, insurers and non-profit
  organisations, GBD other business services
- docs: guidance on choosing a subtype

Coefficients and results are unchanged.

## [0.4.4] — 2026-10-13

### Fixed
- BDEW: the hourly loads of a day add up to its daily demand. Every hour
  takes the hourly factors interpolated at its own temperature, while each
  class of the table splits a whole day's energy. When the temperature
  changed during the day, the 24 factors of the day no longer added up to
  100 %, and the final scaling to the annual energy spread the difference
  over the year: with the 2015 Bautzen year file the daily sums ranged from
  98 % to 105 % for HEF and from 70 % to 104 % for GWA. The interpolated
  factors are now scaled to 100 % per day

This changes every BDEW result; the annual energy is unchanged. Compared with
0.4.3 single days change by up to 43 % (GWA), the annual maximum of the hourly
load with the bundled files (14 profile types, subtype 03, year 2023) by
−3.6 % to +0.8 %.

### Documentation
- docs: section "Hourly factors" describes the scaling per day
- README: known issue on the daily sums removed

## [0.4.3] — 2026-10-13

### Fixed
- BDEW: the hourly factors are interpolated between the two temperature
  classes around an hour with the correct sign. The weight was
  `(T − upper) / 5` instead of `(upper − T) / 5`, so at the lower class centre
  the factor was `2·F(upper) − F(lower)` instead of `F(lower)`. It jumped at
  every class centre, left the range of the tabulated values and could become
  negative: with the 2015 Bautzen year file, 644 hours over the 14 profile
  types (subtype 03) had a negative load, 13 of them for HEF03
- BDEW: hours colder than −17.5 °C or at 27.5 °C and above no longer get zero
  load. The hourly factors are tabulated for the class centres −17.5 to
  27.5 °C; such hours found no factor, their space heating and DHW became 0
  and their energy went to the other hours of the year. At a constant −20 °C
  the whole demand was 0. The limit at 27.5 °C in the code did not take
  effect. The outer classes are open-ended (BGW P 2006/8, table 10:
  "Temp. <= -15 °C" and "Temp. > 25 °C"), so these hours now get the factors
  of the −17.5 °C or the 27.5 °C class. Hours affected in the bundled Bautzen
  files (below −17.5 °C / at or above 27.5 °C): 2015 year 0 / 26,
  2015 summer 11 / 230, 2015 winter 11 / 84, 2045 year 0 / 102,
  2045 summer 0 / 249, 2045 winter 0 / 89

Both fixes change every BDEW result, also the daily energies (daily sums
fixed in 0.4.4); the annual energy is unchanged. With the
bundled files (14 profile types, subtype 03, year 2023) the
annual maximum of the hourly load moves by −28 % to +16 % compared with
0.4.2, with the 2015 year file e.g. HEF03 −2.5 %, HMF03 −1.6 %, GKO03 −10 %,
GBD03 −24 %. No hour has a negative load any more.

### Documentation
- docs: section "Hourly factors" on the interpolation, the temperature
  classes and the hours outside them
- README: known issue that the hourly factors of a day do not add up to
  100 % when the temperature changes during the day

## [0.4.2] — 2026-09-30

### Added
- Leap years in `bdew.calculate()` and `vdi4655.calculate()`: the result covers
  all 366 days including 29 February (BDEW 8 784 hourly values, VDI 4655
  35 136 quarter-hourly values). A TRY file with 8 760 hours is extended by
  repeating 28 February for 29 February; a file with 8 784 hours is used as it
  is. Weekdays and holidays follow the real calendar. Previously any leap year
  with an 8 760-hour file failed with
  `ValueError: operands could not be broadcast together with shapes (365,) (366,)`

### Changed
- VDI 4655 in leap years: the share of one day in the daily electricity and DHW
  formula is 1/366 instead of 1/365. Leap-year results computed from 8 784-hour
  weather files change by up to 0.1 % per interval (DHW) and 0.04 %
  (electricity); annual totals are unchanged
- Weather data whose number of hours fits neither the year nor, for a leap
  year, 365 days now raises a `ValueError` that states the number of hours

Results for non-leap years are unchanged bit for bit.

### Documentation
- README: known issue about the weekday numbering (holidays get Saturday
  factors in BDEW; VDI 4655 treats Saturdays as Sundays); removed the
  leap-year known issue

## [0.4.1] — 2026-09-30

### Fixed
- BDEW profile type `GMF` no longer fails with
  `ValueError: could not convert string to float: '5,18'`. Three hourly factors
  in `data/bdew/hourly_coefficients.csv` (weekday codes 1 to 3, 22.5 °C class,
  hour 5) were written with a decimal comma and are now `5.18`, the value the
  other weekdays have in the same place and the one that makes the 24 factors
  of the day add up to 100 %. Results of all other profile types are unchanged

## [0.4.0] — 2026-09-30

### Changed
- `bdew.calculate()` and `vdi4655.calculate()` are much faster when called
  repeatedly, e.g. once per building. Per call after the first one in a
  process: BDEW ≈ 28 ms → ≈ 1.6 ms, VDI 4655 ≈ 115 ms → ≈ 2.4 ms. The first
  call takes ≈ 27 ms (BDEW) and ≈ 35 ms (VDI 4655, previously ≈ 115 ms).
  Signatures and results are unchanged
- TRY weather files are parsed once and cached per process; a file is read
  again when its modification time or size changes
- Bundled coefficient, factor and profile tables are read once per process and
  addressed through lookup tables instead of pandas merges and row filters
- Per-day and per-interval Python loops are replaced by numpy operations
- Stochastic post-processing is faster: `stochastic=True` ≈ 185 ms → ≈ 4.5 ms,
  `dhw_draw_events=True` ≈ 45 ms → ≈ 9 ms; results for a given seed are unchanged

### Added
- `pyslpheat.clear_caches()` drops all cached weather files and tables
- Test suite (`pytest`): golden-master tests for both `calculate()` functions
  recorded from 0.3.0, comparisons of the helper functions with their 0.3.0
  implementations, and tests of the cache behaviour
- `benchmarks/bench_calculate.py` for wall-clock measurements
- Documentation: new section *Performance and caching* in
  `docs/DOCUMENTATION.md` (memory use, invalidation, thread safety)
- README: section *Known issues* (leap years with 8760-hour weather files,
  profile type `GMF`, `peak_design_kW` without `design_temperature`, different
  time steps of the two modules)

### Fixed
- README: the demo scripts take the weather file as `--try-file`, not as a
  positional argument

## [0.3.0] — 2026-03-26

### Added
- Discrete DHW draw events (`dhw_draw_events=True`) in `bdew.calculate()`:
  replaces the smooth BDEW DHW baseline with stochastic clustered draw events
  (bimodal morning/evening, Poisson draw count per day, log-normal amplitude);
  annual DHW energy preserved by renormalisation
- New parameters: `dhw_draws_per_day` (float, default 4.0) and `dhw_draw_seed`
  (int, default 42), independent of the existing `stochastic_seed`
- BDEW GUI tab: new "Diskrete TWW-Zapfereignisse" group with checkbox and
  sub-parameters (same enable/disable pattern as Stochastik group)
- Documentation: new section *Discrete DHW draw events* in `docs/DOCUMENTATION.md`

## [0.2.0] — 2026-03-26

### Added
- PyQt6 desktop GUI (`pyslpheat-gui`) covering the full parameter set of both
  modules — no scripting required
- `[gui]` optional dependency group: `PyQt6>=6.5`, `matplotlib>=3.7`
- `pyslpheat-gui` console script entry point registered via `pyproject.toml`
- Automatic import of statutory German public holidays via `compute_holidays`
  in the VDI 4655 tab
- Embedded matplotlib plot with navigation toolbar; CSV export for all results

### Fixed
- `building_type = "B"` (office) was missing from the VDI 4655 parameter
  table in `docs/DOCUMENTATION.md`

## [0.1.0] — 2026-03-16

### Added
- BDEW SigLinDe heat demand module (`bdew.py`) with full coefficient table
  (residential HEF/HMF and all commercial G-types, subtypes 03–05, 33/34)
- VDI 4655 day-type demand module (`vdi4655.py`) with 15-min quarter-hourly
  profiles for EFH/MFH, climate zones 1–15
- Three scaling modes: Mode A (annual energy), Mode B (design load),
  Mode C (both via β-bisection)
- Configurable options: `heating_limit_temp`, `heating_exponent`,
  `dhw_share`, `dhw_flat`
- Stochastic post-processing: peak jitter (circular daily shift) +
  log-normal amplitude noise with energy renormalization
- Six bundled DWD TRY files for Bautzen (51.1676°N, 14.4222°E, climate
  zone 9): average year, extreme winter, extreme summer × 2015 and 2045
- Comprehensive example scripts with parameter comparison figures
  (`examples/bdew_demo.py`, `examples/vdi4655_demo.py`)

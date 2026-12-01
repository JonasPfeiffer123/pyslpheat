"""
Weekday numbers, the weekday columns of the BDEW tables and what each day of
the calendar gets from them.

Weekdays are numbered as in ISO 8601: 1 = Monday ... 7 = Sunday, in the
calendar helpers of both modules, in the weekday columns of
``data/bdew/daily_coefficients.csv`` and in the ``Wochentag`` column of
``data/bdew/hourly_coefficients.csv``. Up to 0.6.0 all three ran from
1 = Sunday to 7 = Saturday, while the docstrings said 1 = Monday.

Reference values:

- weekday factors: BDEW/VKU/GEODE, Leitfaden "Abwicklung von
  Standardlastprofilen Gas", 27.03.2026, Anlage 6 (columns Mo ... So)
- hourly factors of GKO, GHA and GMK: BGW/VKU Praxisinformation P 2006/8,
  Anhang III (one table per weekday, Montag ... Sonntag)
- hourly factors of GBA: M. Hellwig, "Entwicklung und Anwendung
  parametrisierter Standard-Lastprofile", TU München 2003, Anhang 3, p. 121 f.
"""

import os

import numpy as np
import pandas as pd
import pytest

from pyslpheat import bdew, vdi4655

DATA = os.path.join(os.path.dirname(bdew.__file__), "data", "bdew")
MONDAY_TO_SUNDAY = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


@pytest.fixture(scope="module")
def hourly_data():
    data = pd.read_csv(os.path.join(DATA, "hourly_coefficients.csv"), delimiter=";")
    data["Stundenfaktor"] = data["Stundenfaktor"].astype(float)
    return data


@pytest.fixture(scope="module")
def daily_data():
    return pd.read_csv(os.path.join(DATA, "daily_coefficients.csv"), delimiter=";")


# ── Calendar ─────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("module", [bdew, vdi4655])
@pytest.mark.parametrize("day, expected", [
    ("2015-01-01", 4),   # Thursday
    ("2015-01-02", 5),   # Friday
    ("2015-01-03", 6),   # Saturday
    ("2015-01-04", 7),   # Sunday
    ("2015-01-05", 1),   # Monday
    ("2024-02-29", 4),   # Thursday in a leap year
    ("2000-01-01", 6),   # Saturday
    ("1900-01-01", 1),   # Monday
    ("2100-12-31", 5),   # Friday
])
def test_weekday_number_of_known_dates(module, day, expected):
    year = int(day[:4])
    days, _, _, weekdays = module.generate_year_months_days_weekdays(year)
    assert weekdays[days == np.datetime64(day)].tolist() == [expected]


@pytest.mark.parametrize("module", [bdew, vdi4655])
def test_weekday_numbers_are_iso_for_every_supported_year(module):
    for year in range(1900, 2101):
        days, _, _, weekdays = module.generate_year_months_days_weekdays(year)
        np.testing.assert_array_equal(weekdays, pd.DatetimeIndex(days).dayofweek + 1)


# ── Tables ───────────────────────────────────────────────────────────────────

def test_weekday_columns_are_monday_to_sunday(daily_data):
    assert list(daily_data.columns[-7:]) == ["1", "2", "3", "4", "5", "6", "7"]


@pytest.mark.parametrize("profile, factors", [
    # Leitfaden 27.03.2026, Anlage 6: Mo, Di, Mi, Do, Fr, Sa, So
    ("GKO34", [1.0354, 1.0523, 1.0449, 1.0494, 0.9885, 0.8860, 0.9435]),
    ("GHA34", [1.0358, 1.0232, 1.0252, 1.0295, 1.0253, 0.9675, 0.8935]),
    ("GWA34", [1.2457, 1.2615, 1.2707, 1.2430, 1.1276, 0.3877, 0.4638]),
    # up to 0.6.0 the factors of bakeries and restaurants were swapped
    ("GBA34", [1.0848, 1.1211, 1.0769, 1.1353, 1.1402, 0.4852, 0.9565]),
    ("GBA03", [1.0848, 1.1211, 1.0769, 1.1353, 1.1402, 0.4852, 0.9565]),
    ("GGA34", [0.9322, 0.9894, 1.0033, 1.0109, 1.0180, 1.0356, 1.0106]),
    ("GGA03", [0.9322, 0.9894, 1.0033, 1.0109, 1.0180, 1.0356, 1.0106]),
    ("HMF34", [1.0, 1.0, 1.0, 1.0, 1.0, 1.0, 1.0]),
])
def test_weekday_factors_match_guideline(profile, factors):
    _, weekday_factors = bdew._profile_parameters(profile)
    np.testing.assert_allclose(weekday_factors, factors, rtol=0, atol=1e-9)


def test_weekday_factors_of_a_week_sum_to_seven(daily_data):
    # Leitfaden, Anlage 5: the factors Mo ... So add up to 7.0000 (Sunday takes the rest)
    sums = daily_data[[str(day) for day in range(1, 8)]].astype(float).sum(axis=1)
    assert (sums - 7.0).abs().max() < 1e-9


def _tabulated(hourly_data, profile_type, weekday, temperature):
    rows = hourly_data[(hourly_data["Typ"] == profile_type)
                       & (hourly_data["Wochentag"] == weekday)
                       & (hourly_data["Temperatur"] == temperature)]
    return rows.sort_values("Stunde")["Stundenfaktor"].values


@pytest.mark.parametrize("profile_type, weekday, temperature, hours_6_to_8", [
    # P 2006/8, Anhang III, class 0 °C < T <= 5 °C, 6-7, 7-8 and 8-9 o'clock
    ("GKO", 1, 2.5, [5.43, 5.59, 5.39]),
    ("GKO", 5, 2.5, [5.68, 5.92, 5.66]),
    ("GKO", 6, 2.5, [4.84, 4.80, 4.65]),
    # up to 0.6.0 the GKO Sunday held the Monday rows (5.43, 5.59, 5.39)
    ("GKO", 7, 2.5, [4.43, 4.29, 4.38]),
    ("GHA", 1, 2.5, [5.03, 6.24, 6.46]),
    ("GHA", 6, 2.5, [5.70, 6.23, 6.47]),
    ("GHA", 7, 2.5, [4.71, 5.07, 5.22]),
    ("GMK", 1, 2.5, [5.03, 5.62, 5.90]),
    ("GMK", 5, 2.5, [4.95, 5.55, 5.67]),
    ("GMK", 6, 2.5, [5.07, 5.10, 5.53]),
    ("GMK", 7, 2.5, [4.52, 4.84, 4.65]),
    # Hellwig (2003), Anhang 3, bakeries, class T <= -15 °C
    ("GBA", 1, -17.5, [5.94, 5.40, 4.04]),
    ("GBA", 5, -17.5, [6.09, 3.76, 2.84]),
    ("GBA", 6, -17.5, [8.01, 5.14, 4.98]),
    ("GBA", 7, -17.5, [8.29, 3.01, 2.31]),
])
def test_hourly_rows_hold_the_weekday_of_the_source(hourly_data, profile_type, weekday,
                                                    temperature, hours_6_to_8):
    factors = _tabulated(hourly_data, profile_type, weekday, temperature)
    np.testing.assert_allclose(factors[6:9], hours_6_to_8, rtol=0, atol=1e-9)


# ── What calculate() gives each day ──────────────────────────────────────────

def _constant_try(directory, temperature):
    """TRY file with the same temperature in every hour of a 365-day year."""
    path = os.path.join(str(directory), f"TRY_constant_{temperature}.dat")
    with open(path, "w", encoding="latin-1") as fh:
        fh.write("synthetic test reference year, constant temperature\n***\n")
        for hour in range(8760):
            fh.write(f"0 0 1 1 {hour % 24 + 1} {temperature:.1f} 1013 0 0.0 4\n")
    return path


@pytest.fixture(scope="module")
def constant_try(tmp_path_factory):
    return _constant_try(tmp_path_factory.mktemp("try"), 2.5)


def _days(result):
    """Daily sums and hourly shapes (share of the day) of Q_total_kWh."""
    hourly = result["Q_total_kWh"].values.reshape(-1, 24)
    daily = hourly.sum(axis=1)
    index = pd.date_range(result.index[0], periods=len(daily), freq="D")
    return pd.Series(daily, index=index), pd.DataFrame(hourly / daily[:, None], index=index)


# 2015: a week without public holidays, Monday 12 to Sunday 18 January
WEEK = pd.date_range("2015-01-12", "2015-01-18", freq="D")


@pytest.mark.parametrize("profile_type", ["GKO", "GHA", "GMK", "GBA", "GBD", "GWA"])
def test_each_day_of_a_week_gets_its_hourly_row(constant_try, hourly_data, profile_type):
    # At a constant 2.5 °C every hour takes the factor of the 2.5 °C class, so the
    # shape of each day is exactly that row of the table
    result = bdew.calculate(10_000.0, profile_type, "34", constant_try, 2015)
    _, shapes = _days(result)
    for day in WEEK:
        assert day.day_name() == MONDAY_TO_SUNDAY[day.dayofweek]
        row = _tabulated(hourly_data, profile_type, day.dayofweek + 1, 2.5)
        np.testing.assert_allclose(shapes.loc[day].values, row / row.sum(), rtol=1e-12, atol=0)


HOLIDAYS_2015 = pd.DatetimeIndex(sorted(bdew.compute_holidays(2015)))


@pytest.mark.parametrize("profile", ["GKO34", "GHA34", "GBA34", "GWA34"])
def test_holidays_are_treated_as_sundays(constant_try, profile):
    # Leitfaden, Anlage 3, Tabelle 24: all nationwide holidays take the Sunday.
    # At a constant temperature a holiday gets exactly the daily demand and the
    # hourly shape of a Sunday. Up to 0.6.0 it got those of a Saturday
    result = bdew.calculate(10_000.0, profile[:3], profile[3:], constant_try, 2015)
    daily, shapes = _days(result)
    sunday, saturday = pd.Timestamp("2015-01-18"), pd.Timestamp("2015-01-17")
    assert len(HOLIDAYS_2015) == 9
    for holiday in HOLIDAYS_2015:
        assert daily[holiday] == pytest.approx(daily[sunday], rel=1e-12)
        np.testing.assert_allclose(shapes.loc[holiday].values, shapes.loc[sunday].values,
                                   rtol=1e-12, atol=0)
        assert daily[holiday] != pytest.approx(daily[saturday], rel=1e-6)


@pytest.mark.parametrize("profile", ["GKO34", "GBD34", "HMF34"])
def test_daily_sums_follow_the_weekday_factors(constant_try, profile):
    # Constant temperature: the same h-value every day, so the daily demand is
    # proportional to the weekday factor of the day
    result = bdew.calculate(10_000.0, profile[:3], profile[3:], constant_try, 2015)
    daily, _ = _days(result)
    _, weekday_factors = bdew._profile_parameters(profile)
    ratios = daily.loc[WEEK].values / daily.loc[WEEK[0]]
    np.testing.assert_allclose(ratios, weekday_factors / weekday_factors[0], rtol=1e-12)

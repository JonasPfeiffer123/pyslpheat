"""
Type days, factors and inputs of the VDI 4655 module.

Definitions: VDI 4655:2021, section 2 (Werktag, Sonntag, heiter, bewoelkt),
section 6.3 (daily energy) and section 1 (scope).
"""

import datetime
import logging
import os

import numpy as np
import pandas as pd
import pytest

import pyslpheat
from pyslpheat import vdi4655
from pyslpheat.bdew import compute_holidays

HOLIDAYS = sorted(compute_holidays(2023))


def _constant_try(directory, temperature, cloud):
    path = os.path.join(str(directory), f"TRY_{temperature}_{cloud}.dat")
    with open(path, "w", encoding="latin-1") as fh:
        fh.write("synthetic\n***\n")
        for hour in range(8760):
            # cloud cover alternates, so that the daily mean can be a fraction
            n = int(cloud) + (hour % 2 if cloud % 1 else 0)
            fh.write(f"0 0 1 1 {hour % 24 + 1} {temperature} 1013 0 0.0 {n} 5 80 0 0 0 0 0\n")
    return path


def _calculate(**kwargs):
    params = dict(annual_heating_kWh=15_000.0, annual_dhw_kWh=3_000.0,
                  annual_electricity_kWh=3_500.0, building_type="EFH",
                  number_people_household=3, year=2023, climate_zone="9",
                  TRY=pyslpheat.TRY_BAUTZEN_2015, holidays=HOLIDAYS)
    params.update(kwargs)
    return vdi4655.calculate(**params)


def _type_day_of(result, day, building_type="EFH"):
    """Type days whose heating profile is that of the given day."""
    heat = result.loc[day, "Q_heat_kWh"].values
    names = ["WWH", "WWB", "WSH", "WSB", "ÜWH", "ÜWB", "ÜSH", "ÜSB"]
    return [n for n in names if np.allclose(
        heat / heat.sum(), vdi4655._load_profile(building_type + n)[1], atol=1e-6)]


@pytest.mark.parametrize("day, expected", [
    ("2023-01-13", "W"),   # Friday
    ("2023-01-14", "W"),   # Saturday is a working day
    ("2023-01-15", "S"),   # Sunday
    ("2023-01-16", "W"),   # Monday
    ("2023-04-07", "S"),   # Good Friday
])
def test_sundays_and_holidays_are_s(tmp_path, day, expected):
    result = _calculate(TRY=_constant_try(tmp_path, 0.0, 7))
    assert _type_day_of(result, day) == [f"W{expected}B"]


@pytest.mark.parametrize("cloud, expected", [(4, "H"), (4.5, "H"), (5, "B")])
def test_cloudy_from_five_eighths(tmp_path, cloud, expected):
    result = _calculate(TRY=_constant_try(tmp_path, 10.0, cloud))
    assert _type_day_of(result, "2023-01-16") == [f"ÜW{expected}"]


@pytest.mark.parametrize("holidays", [
    set(HOLIDAYS),
    [str(d) for d in HOLIDAYS],
    np.array([str(d) for d in HOLIDAYS]),
    [datetime.datetime(d.year, d.month, d.day, 12) for d in HOLIDAYS],
    pd.DatetimeIndex(HOLIDAYS),
    pd.Series(pd.DatetimeIndex(HOLIDAYS)),
    np.array(HOLIDAYS, dtype="datetime64[D]"),
    (d for d in HOLIDAYS),
], ids=["set", "str list", "str array", "datetime", "DatetimeIndex", "Series", "datetime64",
        "generator"])
def test_holidays_in_any_form(holidays):
    # Up to 0.7.0 sets and strings were ignored without a message
    pd.testing.assert_frame_equal(_calculate(holidays=holidays), _calculate())


def test_single_and_no_holiday():
    one = _calculate(holidays="2023-05-18")
    pd.testing.assert_frame_equal(one, _calculate(holidays=[datetime.date(2023, 5, 18)]))
    none = _calculate(holidays=None)
    pd.testing.assert_frame_equal(none, _calculate(holidays=[]))
    assert not one.equals(none)


def test_bad_holidays(caplog):
    with pytest.raises(ValueError, match="holidays must be dates"):
        _calculate(holidays=["Ostermontag"])
    with caplog.at_level(logging.WARNING, logger="pyslpheat.vdi4655"):
        _calculate(holidays=["2022-05-18"])
    assert "in the year 2023" in caplog.text


def test_climate_zone_may_be_a_number():
    pd.testing.assert_frame_equal(_calculate(climate_zone=3), _calculate(climate_zone="3"))


@pytest.mark.parametrize("tag, factors", [
    # Transcription errors up to 0.7.0: lost minus signs and swapped digits
    ("EFH1SWX", (0.0, -0.00013011, -0.00020809)),
    ("EFH3SWX", (0.0, -0.00013579, -0.00021371)),
    ("EFH3ÜWB", (0.0024087, -0.00000482, -0.00007232)),
    ("EFH2WWB", (0.0051503, 0.00006407, 0.00002671)),
    ("MFH4WSH", (0.0054377, 0.00003179, 0.0000212)),
    ("MFH3ÜSH", (0.0018072, -0.00001478, 0.00000285)),
])
def test_corrected_factors(tag, factors):
    assert vdi4655._daily_factors()[tag] == pytest.approx(factors, abs=1e-9)


def test_signs_agree_between_climate_zones():
    # The DHW factors of summer working days are negative in every zone
    factors = vdi4655._daily_factors()
    for zone in range(1, 16):
        assert factors[f"EFH{zone}SWX"][2] < 0 and factors[f"MFH{zone}SWX"][2] < 0
        assert factors[f"EFH{zone}ÜWB"][2] < 0


@pytest.mark.parametrize("building_type, units", [("EFH", 1), ("EFH", 6), ("MFH", 25)])
@pytest.mark.parametrize("zone", range(1, 16))
def test_no_negative_demand_within_the_scope(building_type, units, zone, caplog):
    with caplog.at_level(logging.WARNING, logger="pyslpheat.vdi4655"):
        result = _calculate(building_type=building_type, number_people_household=units,
                            climate_zone=zone)
    assert (result.drop(columns="temperature_C") >= 0).all().all()
    assert result["Q_dhw_kWh"].sum() == pytest.approx(3_000.0)
    assert not caplog.records


def test_number_of_units_beyond_the_scope(caplog):
    with caplog.at_level(logging.WARNING, logger="pyslpheat.vdi4655"):
        result = _calculate(number_people_household=13)
    assert "outside the scope" in caplog.text
    # VDI 4655, section 6.3: F_TWE,SWX = 0 where the DHW demand would be negative
    assert (result["Q_dhw_kWh"] >= 0).all()
    with pytest.raises(ValueError, match="negative daily"):
        _calculate(number_people_household=40)

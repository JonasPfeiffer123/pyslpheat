"""
Every profile of the BDEW table gives a valid load profile.

GHA05 had a coefficient B without its minus sign up to 0.7.0, so every daily
factor was NaN and ``calculate()`` returned 0 kWh for the whole year.
"""

import numpy as np
import pytest

import pyslpheat
from pyslpheat import bdew

PROFILES = bdew._daily_coefficients()["Standardlastprofil"].tolist()


def test_table_is_complete():
    assert len(PROFILES) == len(set(PROFILES)) == 91


@pytest.mark.parametrize("profile", PROFILES)
def test_coefficients_have_the_signs_of_the_sigmoid(profile):
    (A, B, C, D, mH, bH, mW, bW), _ = bdew._profile_parameters(profile)
    assert A > 0 and B < 0 and C > 0 and D >= 0
    assert mH <= 0 <= bH and mW <= 0 <= bW


@pytest.mark.parametrize("profile", PROFILES)
def test_annual_energy_and_valid_values(profile):
    for try_file in (pyslpheat.TRY_BAUTZEN_2015, pyslpheat.TRY_BAUTZEN_2045_SUMMER):
        result = bdew.calculate(10_000.0, profile[:3], profile[3:], try_file, 2023)
        assert result["Q_total_kWh"].sum() == pytest.approx(10_000.0, rel=1e-9)
        assert np.isfinite(result.to_numpy()).all()
        assert (result[["Q_heat_kWh", "Q_dhw_kWh"]].to_numpy() >= 0).all()


def test_gha05_matches_p2006_8():
    # P 2006/8, Anhang II, Einzelhandel/Grosshandel "++"
    (A, B, C, D, *_), _ = bdew._profile_parameters("GHA05")
    assert (A, B, C, D) == pytest.approx((4.825237566, -39.2802564, 8.624021689, 0.009994463),
                                         abs=1e-6)


def test_invalid_coefficients_raise(monkeypatch):
    wrong = ((4.8, 39.28, 8.62, 0.01, 0.0, 0.0, 0.0, 0.0), np.ones(7))
    monkeypatch.setattr(bdew, "_profile_parameters", lambda profile: wrong)
    with pytest.raises(ValueError, match="no valid daily factor"):
        bdew.calculate(10_000.0, "GHA", "05", pyslpheat.TRY_BAUTZEN_2015, 2023)


def test_hourly_factors_of_a_day_sum_to_100():
    # Rounded source values: a truncated digit (2.8 instead of 2.85) shows up here
    for profile_type, (_, _, _, table) in bdew._hourly_factor_tables().items():
        np.testing.assert_allclose(table.sum(axis=2), 100, rtol=0, atol=0.035,
                                   err_msg=profile_type)

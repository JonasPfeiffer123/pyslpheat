"""
Design-load scaling (modes B and C) together with ``dhw_share`` and
``heating_exponent``. Up to 0.7.0 both options were applied after the scaling
and moved the heating power on the design day away from ``peak_design_kW``.
"""

import logging
import os

import pytest

import pyslpheat
from pyslpheat import bdew

PEAK_kW, T_DESIGN = 13.0, -12.0


@pytest.fixture(scope="module")
def design_try(tmp_path_factory):
    """Bundled weather, but 10 to 19 January at a constant design temperature."""
    with open(pyslpheat.TRY_BAUTZEN_2015, encoding="latin-1") as fh:
        lines = fh.read().splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith("***")) + 1
    for i in range(start + 9 * 24, start + 19 * 24):
        parts = lines[i].split()
        parts[5] = str(T_DESIGN)
        lines[i] = " ".join(parts)
    path = os.path.join(str(tmp_path_factory.mktemp("try")), "design.dat")
    with open(path, "w", encoding="latin-1") as fh:
        fh.write("\n".join(lines) + "\n")
    return path


def _design_day_kW(result):
    # 18 January: the three days before have the design temperature as well, so this is
    # also the allocation temperature. HMF has the weekday factor 1
    return result.loc["2023-01-18", "Q_heat_kWh"].sum() / 24


@pytest.mark.parametrize("annual", [None, 30_000.0])
@pytest.mark.parametrize("exponent", [0.8, 1.0, 1.5])
@pytest.mark.parametrize("share", [None, 0.0, 0.25, 0.5])
@pytest.mark.parametrize("subtype", ["03", "34"])
def test_design_load_and_energy_are_met(design_try, annual, exponent, share, subtype):
    result = bdew.calculate(annual, "HMF", subtype, design_try, 2023,
                            peak_design_kW=PEAK_kW, design_temperature=T_DESIGN,
                            dhw_share=share, heating_exponent=exponent)
    total = result["Q_total_kWh"].sum()
    assert _design_day_kW(result) == pytest.approx(PEAK_kW, rel=1e-6)
    if annual is not None:
        assert total == pytest.approx(annual, rel=1e-9)
    if share is not None:
        assert result["Q_dhw_kWh"].sum() == pytest.approx(share * total, rel=1e-9, abs=1e-6)


def test_mode_b_share_only_changes_dhw(design_try):
    plain, shared = (bdew.calculate(None, "HMF", "03", design_try, 2023, peak_design_kW=PEAK_kW,
                                    design_temperature=T_DESIGN, dhw_share=s) for s in (None, 0.4))
    assert shared["Q_heat_kWh"].values == pytest.approx(plain["Q_heat_kWh"].values, rel=1e-9)


def test_only_dhw_contradicts_design_load(design_try):
    with pytest.raises(ValueError, match="leaves no space heating"):
        bdew.calculate(None, "HMF", "03", design_try, 2023, peak_design_kW=PEAK_kW,
                       design_temperature=T_DESIGN, dhw_share=1.0)


@pytest.mark.parametrize("kwargs, message", [
    ({"peak_design_kW": 13.0}, "needs both"),
    ({"design_temperature": -12.0}, "needs both"),
    ({"dhw_share": 1.5}, "Invalid DHW share"),
    ({"profile_type": "GBH", "subtype": "05", "dhw_share": 0.2}, "no DHW demand"),
])
def test_ignored_inputs_are_logged(caplog, kwargs, message):
    params = {"annual_heat_kWh": 20_000.0, "profile_type": "HMF", "subtype": "03",
              "TRY_file_path": pyslpheat.TRY_BAUTZEN_2015, "year": 2023, **kwargs}
    with caplog.at_level(logging.WARNING, logger="pyslpheat.bdew"):
        bdew.calculate(**params)
    assert [message in r.getMessage() for r in caplog.records] == [True]

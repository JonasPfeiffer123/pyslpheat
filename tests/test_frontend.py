"""Input checks of the GUI; skipped without the optional GUI dependencies."""

import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)
pytest.importorskip("matplotlib")

from PySide6.QtWidgets import QApplication, QMessageBox  # noqa: E402

from pyslpheat import bdew, frontend  # noqa: E402


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


@pytest.fixture
def messages(monkeypatch):
    shown = []
    for name in ("warning", "critical"):
        monkeypatch.setattr(QMessageBox, name, lambda *args: shown.append(args[-1]))
    return shown


def _run(app, tab):
    tab._run()
    if tab._worker:
        tab._worker.wait()
        app.processEvents()
    return tab._result


def test_subtypes_are_those_of_the_table():
    table = set(bdew._daily_coefficients()["Standardlastprofil"])
    assert table == {t + s for t, subtypes in frontend.BDEW_SUBTYPES.items() for s in subtypes}


@pytest.mark.parametrize("peak, temperature, message", [
    ("", "", "Auslegungsleistung fehlt"),
    ("10", "", "Auslegungstemperatur fehlt"),
    ("10", "abc", "keine Zahl"),
])
@pytest.mark.parametrize("mode", ["rb_design", "rb_both"])
def test_design_mode_needs_both_values(app, messages, mode, peak, temperature, message):
    tab = frontend.BDEWTab()
    getattr(tab, mode).setChecked(True)
    tab.peak_kw_edit.setText(peak)
    tab.design_temp_edit.setText(temperature)
    assert _run(app, tab) is None
    assert len(messages) == 1 and message in messages[0]


def test_calculations_run(app, messages):
    tab = frontend.BDEWTab()
    tab.rb_both.setChecked(True)
    tab.peak_kw_edit.setText("10")
    tab.design_temp_edit.setText("-12,4")
    assert _run(app, tab)["Q_total_kWh"].sum() == pytest.approx(20_000)
    vdi = frontend.VDI4655Tab()
    vdi._insert_default_holidays()
    assert _run(app, vdi)["Q_total_kWh"].sum() == pytest.approx(14_000)
    assert not messages


def test_units_follow_the_building_type(app):
    tab = frontend.VDI4655Tab()
    assert (tab.persons_lbl.text(), tab.persons_spin.maximum()) == ("Personen im Haushalt:", 6)
    tab.building_combo.setCurrentIndex(1)
    assert (tab.persons_lbl.text(), tab.persons_spin.maximum()) == ("Wohneinheiten:", 25)

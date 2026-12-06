"""Runs the Streamlit script headlessly and checks it renders without errors."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def test_app_runs_and_predicts():
    at = AppTest.from_file(APP, default_timeout=120).run()
    assert not at.exception
    labels = [m.label for m in at.metric]
    assert "Cancellation risk" in labels and "Clean bookings" in labels


def test_changing_lead_time_changes_the_risk():
    at = AppTest.from_file(APP, default_timeout=120).run()
    first = next(m for m in at.metric if m.label == "Cancellation risk").value
    at.slider[0].set_value(300).run()
    second = next(m for m in at.metric if m.label == "Cancellation risk").value
    assert not at.exception and first != second
